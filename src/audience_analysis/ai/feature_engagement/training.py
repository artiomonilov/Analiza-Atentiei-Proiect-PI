"""Train-only preprocessing; official participant-disjoint validation/test protocol."""
import json
from pathlib import Path
import shutil
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, mean_absolute_error, precision_recall_fscore_support, log_loss
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from ..tabular.dataset import sha256, write_json
from ..tabular.training import versions
from ...engine.engagement_features import FEATURES, VARIANTS, SCHEMA_VERSION


def load_features(path):
    data = pd.read_csv(path, dtype={"clip_id": str, "participant_id": str, "video_sha256": str})
    required = {"clip_id", "participant_id", "split", "engagement", "feature_schema_version", "preprocessing_version", "status", "data_kind", "video_sha256", *FEATURES}
    if not required <= set(data): raise ValueError("Incomplete feature dataset")
    if data.clip_id.isna().any() or data.participant_id.isna().any() or data.clip_id.duplicated().any():
        raise ValueError("Clip/participant IDs missing or duplicate")
    if not data.split.isin(["train", "validation", "test"]).all(): raise ValueError("Unknown split")
    if (data.groupby("participant_id").split.nunique() > 1).any(): raise ValueError("Participant leakage")
    hashes = data.video_sha256.dropna()
    if hashes.duplicated().any(): raise ValueError("Duplicate video content (possible leakage)")
    if not (data.feature_schema_version == SCHEMA_VERSION).all() or data.preprocessing_version.nunique() != 1:
        raise ValueError("Mixed feature/preprocessing versions")
    if not data.engagement.isin([0, 1, 2, 3]).all(): raise ValueError("Engagement must be 0..3")
    x = data.loc[:, list(FEATURES)].apply(pd.to_numeric, errors="raise")
    if np.isinf(x.to_numpy()).any(): raise ValueError("Infinite features")
    for c in [c for c in FEATURES if c.endswith("coverage")]:
        if not x[c].dropna().between(0, 1).all(): raise ValueError("Invalid coverage")
    data.loc[:, list(FEATURES)] = x
    return data


def make_pipeline(model, seed=42):
    classifiers = {
        "dummy": DummyClassifier(strategy="prior", random_state=seed),
        "logistic": LogisticRegression(C=1., max_iter=3000, class_weight="balanced", random_state=seed),
        "random_forest": RandomForestClassifier(n_estimators=200, min_samples_leaf=2, class_weight="balanced_subsample", n_jobs=1, random_state=seed),
        "hist_gradient_boosting": HistGradientBoostingClassifier(max_iter=150, max_leaf_nodes=15, learning_rate=.08,
                                    l2_regularization=1., early_stopping=False, class_weight="balanced", random_state=seed)}
    return Pipeline([("impute", SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True)),
                     ("scale", StandardScaler()), ("classifier", classifiers[model])])


def metrics(y, p):
    y, p = np.asarray(y, int), np.asarray(p, float)
    if p.shape != (len(y), 4) or not np.isfinite(p).all() or (p < 0).any() or not np.allclose(p.sum(axis=1), 1):
        raise ValueError("Four finite class probabilities required")
    pred = p.argmax(axis=1)
    precision, recall, f1, support = precision_recall_fscore_support(y, pred, labels=[0, 1, 2, 3], zero_division=0)
    bins = []
    confidence = p.max(axis=1)
    for lo in np.arange(0, 1, .1):
        mask = (confidence >= lo) & (confidence < lo+.1 if lo < .9 else confidence <= 1.)
        if mask.any(): bins.append({"lower": float(lo), "n": int(mask.sum()), "confidence": float(confidence[mask].mean()), "accuracy": float((pred[mask] == y[mask]).mean())})
    return {"n": len(y), "accuracy": float(accuracy_score(y, pred)),
            "balanced_accuracy": float(recall[support > 0].mean()),
            "macro_f1": float(f1_score(y, pred, labels=[0,1,2,3], average="macro", zero_division=0)),
            "ordinal_mae": float(mean_absolute_error(y, pred)),
            "per_class": {str(c): {"precision": float(precision[c]), "recall": float(recall[c]), "f1": float(f1[c]), "support": int(support[c])} for c in range(4)},
            "confusion_matrix": confusion_matrix(y, pred, labels=[0,1,2,3]).tolist(),
            "multiclass_brier_sum": float(np.mean(np.sum((p-np.eye(4)[y])**2, axis=1))),
            "log_loss": float(log_loss(y, p, labels=[0,1,2,3])), "calibration_bins_top_class": bins,
            "ece_10": float(sum(b["n"]*abs(b["confidence"]-b["accuracy"]) for b in bins)/len(y))}


def bootstrap_participants(data, p, *, seed=42, repeats=300):
    rng = np.random.default_rng(seed)
    people = sorted(data.participant_id.unique())
    groups = {who: np.flatnonzero(data.participant_id.to_numpy() == who) for who in people}
    draws = {k: [] for k in ["accuracy", "macro_f1", "ordinal_mae"]}
    y = data.engagement.to_numpy()
    for _ in range(repeats):
        indices = np.concatenate([groups[who] for who in rng.choice(people, size=len(people), replace=True)])
        pred = p[indices].argmax(axis=1)
        draws["accuracy"].append(float(np.mean(pred == y[indices])))
        draws["macro_f1"].append(float(f1_score(y[indices], pred, labels=[0,1,2,3], average="macro", zero_division=0)))
        draws["ordinal_mae"].append(float(np.mean(abs(pred-y[indices]))))
    return {"method": "participant_cluster_percentile_bootstrap", "repeats": repeats, "seed": seed,
            "participants": len(people), "interval_95": {k: np.quantile(v, [.025,.975]).tolist() for k,v in draws.items()},
            "limitation": "few independent people and rare levels; some bootstrap draws omit rare classes"}


def train(feature_csv, extraction_json, manifest_path, output, *, seed=42, software_test=False):
    data = load_features(feature_csv)
    extraction = json.loads(Path(extraction_json).read_text())
    manifest = json.loads(Path(manifest_path).read_text())
    if sha256(manifest_path) != extraction["manifest_sha256"]:
        raise ValueError("Manifest/extraction provenance mismatch")
    if set(data.preprocessing_version) != {extraction["preprocessing_version"]}:
        raise ValueError("Extraction preprocessing mismatch")
    real = bool(data.data_kind.eq("real_daisee").all() and not software_test)
    if not real and not software_test: raise ValueError("Synthetic data only allowed for explicit software tests")
    if real and (manifest.get("format") != "daisee-p2-manifest-v1"
                 or manifest.get("source", {}).get("research_authorized") is not True
                 or len(manifest.get("source", {}).get("archive_sha256", "")) != 64
                 or extraction.get("parameters", {}).get("schema") != SCHEMA_VERSION
                 or "mediapipe" not in extraction.get("native_versions", {})):
        raise ValueError("Verified DAiSEE research/extraction provenance required; a data_kind flag alone is insufficient")
    indexed = {r["clip_id"]: r for r in manifest["clips"] if r["labels"] is not None}
    if set(data.clip_id) != set(indexed): raise ValueError("Feature CSV must cover every labeled manifest clip, including failed/insufficient clips")
    for row in data.itertuples():
        original = indexed[row.clip_id]
        if (row.participant_id, row.split, row.engagement) != (original["participant_id"], original["split"], original["labels"]["engagement"]):
            raise ValueError("Clip/label/participant/split association altered")
    eligible = data[data.status == "OK"].copy()
    if not eligible.face_coverage.ge(.5).all(): raise ValueError("OK rows must have >=50% facial support")
    parts = {s: eligible[eligible.split == s] for s in ["train", "validation", "test"]}
    if any(parts[s].empty for s in parts) or set(parts["train"].engagement) != {0,1,2,3}:
        raise ValueError("Nonempty official partitions and all four training levels required")
    output = Path(output); output.mkdir(parents=True, exist_ok=False)
    audit = {"real_training": real, "all_rows": len(data), "eligible_rows": len(eligible),
             "abstained_rows": len(data)-len(eligible), "participant_overlap": False,
             "extraction_error_counts": {str(k): int(v) for k,v in data.get("error", pd.Series(dtype=str)).dropna().value_counts().items()},
             "status_counts_by_split": data.groupby(["split", "status"]).size().to_dict(),
             "class_counts_before_quality_filter": {s: data[data.split == s].engagement.value_counts().sort_index().to_dict() for s in parts},
             "class_counts_after_quality_filter": {s: parts[s].engagement.value_counts().sort_index().to_dict() for s in parts}}
    audit["status_counts_by_split"] = {f"{s}/{q}": int(n) for (s,q),n in audit["status_counts_by_split"].items()}
    # Native pandas counts must be converted to ordinary JSON integers.
    for key in ["class_counts_before_quality_filter", "class_counts_after_quality_filter"]:
        audit[key] = {s: {str(c): int(n) for c,n in counts.items()} for s,counts in audit[key].items()}
    write_json(output / "audit.json", audit)
    fitted, comparison = {}, {}
    with threadpool_limits(limits=1):
        for variant, columns in VARIANTS.items():
            for model in ["dummy", "logistic", "random_forest", "hist_gradient_boosting"]:
                name = f"{variant}__{model}"; print("Fitting", name, flush=True)
                pipeline = make_pipeline(model, seed)
                pipeline.fit(parts["train"].loc[:,list(columns)], parts["train"].engagement)
                fitted[name] = pipeline
                comparison[name] = {"features": list(columns), "validation": metrics(parts["validation"].engagement, pipeline.predict_proba(parts["validation"].loc[:,list(columns)]))}
        ranking = sorted([n for n in fitted if not n.endswith("__dummy")], key=lambda n: (
            -comparison[n]["validation"]["macro_f1"], -comparison[n]["validation"]["balanced_accuracy"], comparison[n]["validation"]["ordinal_mae"], n))
        selected = ranking[0]
        selection = {"candidate": selected, "criterion": "validation macro-F1, balanced accuracy, lower ordinal MAE", "ranking": ranking, "test_used": False,
                     "calibration": "uncalibrated; raw reliability reported, rare levels insufficient for a separate calibration study"}
        write_json(output / "selection.json", selection)
        for name, pipeline in fitted.items():
            columns = comparison[name]["features"]
            comparison[name]["test"] = metrics(parts["test"].engagement, pipeline.predict_proba(parts["test"].loc[:,columns]))
        chosen, columns = fitted[selected], comparison[selected]["features"]
        p = chosen.predict_proba(parts["test"].loc[:,columns])
        uncertainty = bootstrap_participants(parts["test"], p, seed=seed)
        scenarios = {}
        masks = {"face_coverage_0.5_to_0.8": parts["test"].face_coverage < .8,
                 "face_coverage_at_least_0.8": parts["test"].face_coverage >= .8,
                 "some_eye_channels_missing": parts["test"].loc[:,list(VARIANTS["eyes"])].isna().any(axis=1)}
        for name, mask in masks.items():
            scenarios[name] = metrics(parts["test"].engagement.loc[mask], p[mask.to_numpy()]) if mask.any() else {"n": 0}
        probe = parts["test"].loc[:,columns].iloc[[0]]; chosen.predict_proba(probe)
        latency = []
        for _ in range(30):
            t = time.perf_counter(); chosen.predict_proba(probe); latency.append((time.perf_counter()-t)*1000)
    report = {"scope": "official_split_participant_disjoint_daisee" if real else "synthetic_software_test_only",
              "comparison": comparison, "selection": selection, "selected_test": comparison[selected]["test"],
              "confidence_intervals": uncertainty, "missing_data_scenarios": scenarios,
              "all_test_clip_count": int((data.split == "test").sum()), "abstention_count_test": int(((data.split == "test") & (data.status != "OK")).sum()),
              "cpu_latency_ms": {"median": float(np.median(latency)), "p95": float(np.quantile(latency,.95)), "n": 30},
              "attention_validation": False}
    write_json(output / "evaluation.json", report)
    hashes = {}
    for name, pipeline in fitted.items():
        joblib.dump(pipeline, output / (name+".joblib"), compress=3)
        hashes[name+".joblib"] = sha256(output / (name+".joblib"))
    joblib.dump(chosen, output / "model.joblib", compress=3); hashes["model.joblib"] = sha256(output / "model.joblib")
    for filename in ["audit.json", "selection.json", "evaluation.json"]: hashes[filename] = sha256(output / filename)
    env = versions()
    for name in ["numpy", "mediapipe", "opencv-contrib-python", "opencv-python"]:
        if name in extraction.get("native_versions", {}): env[name] = extraction["native_versions"][name]
    # Inference on a FeatureWindow does not require native video libraries.
    # Never prescribe installing both overlapping OpenCV distributions in a new venv.
    (output / "requirements-lock.txt").write_text("\n".join(f"{k}=={v}" for k,v in env.items()
                    if k not in {"python","platform","mediapipe","opencv-python","opencv-contrib-python"})+"\n")
    hashes["requirements-lock.txt"] = sha256(output / "requirements-lock.txt")
    package = {"format": "p2-feature-engagement-v1", "model_version": ("daisee-p2-1.0.0-" if real else "software-test-p2-")+hashes["model.joblib"][:12],
               "feature_schema_version": SCHEMA_VERSION, "features": columns, "class_order": [0,1,2,3],
               "feature_schema": [{"name": c, "dtype": "float64", "nullable": True,
                                   "unit": "fraction_0_1" if c.endswith("coverage") else
                                   "degrees_per_second" if c.startswith(("yaw_", "pitch_", "roll_")) and c.endswith("speed") else
                                   "degrees" if c.startswith(("yaw_", "pitch_", "roll_")) else
                                   "eye_local_normalized_per_second" if "iris" in c and c.endswith("speed") else
                                   "eye_local_normalized" if "iris" in c else
                                   "ear_per_second" if c.endswith("speed") else "ear_dimensionless"} for c in columns],
               "classes": {"0":"very low engagement", "1":"low engagement", "2":"high engagement", "3":"very high engagement"},
               "preprocessing_version": extraction["preprocessing_version"], "preprocessing": extraction,
               "source": manifest["source"], "feature_csv_sha256": sha256(feature_csv),
               "source_integrity": {"crc_error_count": int(sum(n for message,n in audit["extraction_error_counts"].items() if "BadZipFile" in message)),
                                    "errors": audit["extraction_error_counts"], "policy": "failed/invalid clips excluded; errors and coverage reported"},
               "participant_independence_basis": "official anonymous folder IDs, no biometric verification",
               "train_clip_ids": parts["train"].clip_id.tolist(), "validation_clip_ids": parts["validation"].clip_id.tolist(), "test_clip_ids": parts["test"].clip_id.tolist(),
               "train_participants": sorted(parts["train"].participant_id.unique()), "validation_participants": sorted(parts["validation"].participant_id.unique()), "test_participants": sorted(parts["test"].participant_id.unique()),
               "seed": seed, "parameters": {n: p.named_steps["classifier"].get_params() for n,p in fitted.items()},
               "selected": selected, "real_training": real, "independent_participant_evaluation": real,
               "calibration": selection["calibration"], "live_enabled": False, "validated_for_attention": False,
               "libraries": env, "hashes_sha256": hashes,
               "training_code_sha256": {p.name: sha256(p) for p in Path(__file__).parent.glob("*.py")},
               "limitations": ["DAiSEE visual engagement labels are not objective cognitive attention", "1Hz geometry misses fast eye/blink dynamics",
                               "quality filter may induce selection bias; report abstention separately", "no automatic live/UI activation",
                               "native extraction environment recorded separately; fresh extraction environments use a single OpenCV distribution and a new preprocessing version"]}
    write_json(output / "manifest.json", package)
    (output / "manifest.sha256").write_text(sha256(output / "manifest.json")+"\n")
    # Reproduction sources include the actual shared P2 geometry pipeline.
    source_root = Path(__file__).resolve().parents[2]
    dest = output / "source" / "audience_analysis"
    shutil.copytree(source_root, dest, ignore=shutil.ignore_patterns("__pycache__", "*.onnx"))
    return report
