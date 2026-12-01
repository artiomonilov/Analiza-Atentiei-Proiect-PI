"""Deterministic exploratory experiment. Selection is frozen before test scoring."""
from importlib import metadata
import platform
from pathlib import Path
import shutil
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, brier_score_loss, confusion_matrix,
                             f1_score, log_loss, precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits

from .dataset import audit_dataset, clean_dataset, feature_keys, sha256, write_json
from .schema import CATEGORICAL, CLASSES, FEATURES, SCHEMA_ID, VARIANTS, VERSION, feature_schema


def split_dataset(x, y, seed=42):
    """Exact full-feature duplicates must already be removed, including conflicts."""
    if feature_keys(x).duplicated().any() or not x.index.is_unique or not x.index.equals(y.index):
        raise ValueError("Split requires unique full-feature rows with aligned labels/IDs")
    trainval, test = train_test_split(x.index.to_numpy(), test_size=.2, stratify=y, random_state=seed)
    train, val = train_test_split(trainval, test_size=.25, stratify=y.loc[trainval], random_state=seed)
    return {"train": sorted(map(int, train)), "validation": sorted(map(int, val)), "test": sorted(map(int, test))}


def make_pipeline(columns, model, seed=42):
    if "label" in columns or set(columns) - set(FEATURES):
        raise ValueError("Invalid features or target leakage")
    cats = [c for c in columns if c in CATEGORICAL]
    nums = [c for c in columns if c not in CATEGORICAL]
    transforms = []
    if nums:
        transforms.append(("numeric", Pipeline([
            ("impute", SimpleImputer(strategy="median", keep_empty_features=True, add_indicator=True)),
            ("scale", StandardScaler())]), nums))
    if cats:
        transforms.append(("categorical", Pipeline([
            ("impute", SimpleImputer(strategy="constant", fill_value="__MISSING__", keep_empty_features=True)),
            ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), cats))
    estimators = {
        "dummy": DummyClassifier(strategy="prior", random_state=seed),
        "logistic": LogisticRegression(C=1., max_iter=3000, random_state=seed),
        "random_forest": RandomForestClassifier(n_estimators=200, min_samples_leaf=2, max_features="sqrt",
                                                n_jobs=1, random_state=seed),
        "hist_gradient_boosting": HistGradientBoostingClassifier(max_iter=150, max_leaf_nodes=15,
                                  learning_rate=.08, l2_regularization=1., early_stopping=False, random_state=seed),
    }
    return Pipeline([("preprocess", ColumnTransformer(transforms, remainder="drop", sparse_threshold=0)),
                     ("classifier", estimators[model])])


def metrics(y, probability):
    y = np.asarray(y)
    probability = np.asarray(probability, dtype=float)
    if probability.shape != (len(y), 2) or not np.isfinite(probability).all():
        raise ValueError("Expected finite probabilities for classes [0,1]")
    pred = probability.argmax(axis=1)
    p = probability[:, 1]
    bins = []
    for lo, hi in zip(np.linspace(0, 1, 11)[:-1], np.linspace(0, 1, 11)[1:]):
        mask = (p >= lo) & ((p < hi) if hi < 1 else (p <= hi))
        if mask.any():
            bins.append({"lower": float(lo), "upper": float(hi), "count": int(mask.sum()),
                         "mean_p_inattentive": float(p[mask].mean()), "fraction_inattentive": float(y[mask].mean())})
    two_classes = len(np.unique(y)) == 2
    return {"n": len(y), "accuracy": float(accuracy_score(y, pred)),
            "balanced_accuracy": float(balanced_accuracy_score(y, pred)) if two_classes else None,
            "precision_class_1": float(precision_score(y, pred, zero_division=0)),
            "recall_class_1": float(recall_score(y, pred, zero_division=0)),
            "f1_class_1": float(f1_score(y, pred, zero_division=0)),
            "macro_f1": float(f1_score(y, pred, labels=[0, 1], average="macro", zero_division=0)),
            "per_class": {str(c): {"precision": float(precision_score(y, pred, labels=[c], average=None, zero_division=0)[0]),
                                    "recall": float(recall_score(y, pred, labels=[c], average=None, zero_division=0)[0]),
                                    "f1": float(f1_score(y, pred, labels=[c], average=None, zero_division=0)[0])} for c in [0, 1]},
            "confusion_matrix_true_rows_pred_columns_0_1": confusion_matrix(y, pred, labels=[0, 1]).tolist(),
            "roc_auc": float(roc_auc_score(y, p)) if two_classes else None,
            "brier_score_class_1": float(brier_score_loss(y, p)), "log_loss": float(log_loss(y, probability, labels=[0, 1])),
            "calibration_bins": bins,
            "ece_10_equal_width": float(sum(b["count"] * abs(b["mean_p_inattentive"] - b["fraction_inattentive"]) for b in bins) / len(y))}


def scenario_metrics(x, y, probability):
    result = {}
    for c in ("face_present", "no_of_face", "head_pose", "phone_present", "hand_count", "gaze_direction", "gaze_on_screen"):
        result[c] = {}
        for value in sorted(x[c].dropna().unique(), key=str):
            mask = (x[c] == value).to_numpy()
            result[c][str(value)] = metrics(np.asarray(y)[mask], probability[mask])
    return result


def versions():
    names = ["numpy", "pandas", "scipy", "scikit-learn", "joblib", "threadpoolctl", "narwhals", "cloudpickle",
             "python-dateutil", "pytz", "tzdata", "six"]
    result = {"python": platform.python_version(), "platform": platform.platform()}
    for name in names:
        try:
            result[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            pass
    return result


def run_experiment(frame, source, output, *, seed=42):
    """Output must be new: avoid overwriting an experiment or silently reusing its test."""
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    # Persist a quality report BEFORE fitting any estimator.
    write_json(output / "audit.json", audit_dataset(frame, source))
    x, y, keys, cleaning = clean_dataset(frame)
    parts = split_dataset(x, y, seed)
    split_report = {"method": "exploratory_stratified_unique_full_feature_rows_60_20_20", "seed": seed,
                    "independent_participants": False, "cleaning": cleaning, "row_ids_zero_based": parts,
                    "class_counts": {k: {str(c): int(n) for c, n in y.loc[ids].value_counts().sort_index().items()} for k, ids in parts.items()},
                    "feature_hashes": {k: keys.loc[ids].tolist() for k, ids in parts.items()}}
    write_json(output / "split.json", split_report)
    train, val, test = (parts[k] for k in ("train", "validation", "test"))
    fitted, comparison, model_features = {}, {}, {}
    models = ("dummy", "logistic", "random_forest", "hist_gradient_boosting")
    with threadpool_limits(limits=1):
        for variant, columns in VARIANTS.items():
            for model in models:
                name = f"{variant}__{model}"
                print(f"Fitting {name}", flush=True)
                pipeline = make_pipeline(columns, model, seed)
                started = time.perf_counter()
                pipeline.fit(x.loc[train, list(columns)], y.loc[train])
                fitted[name] = pipeline
                model_features[name] = list(columns)
                comparison[name] = {"variant": variant, "model": model, "features": list(columns),
                                    "fit_seconds": time.perf_counter() - started,
                                    "validation": metrics(y.loc[val], pipeline.predict_proba(x.loc[val, list(columns)]))}
        eligible = [k for k, v in comparison.items() if v["model"] != "dummy" and not v["variant"].startswith("D_")]
        # Predeclared tie-break: macro-F1, balanced accuracy, lower Brier, stable name.
        ranked = sorted(eligible, key=lambda k: (-comparison[k]["validation"]["macro_f1"],
                         -comparison[k]["validation"]["balanced_accuracy"], comparison[k]["validation"]["brier_score_class_1"], k))
        selected = ranked[0]
        columns = model_features[selected]
        # Sigmoid calibration uses OOF predictions on TRAIN only; no test or validation labels.
        calibrated = CalibratedClassifierCV(clone(fitted[selected]), method="sigmoid", cv=3, ensemble=False, n_jobs=1)
        calibrated.fit(x.loc[train, columns], y.loc[train])
        raw_val = comparison[selected]["validation"]
        calibrated_val = metrics(y.loc[val], calibrated.predict_proba(x.loc[val, columns]))
        use_calibrated = (calibrated_val["brier_score_class_1"] < raw_val["brier_score_class_1"]
                          and calibrated_val["macro_f1"] >= raw_val["macro_f1"] - .01)
        selected_pipeline = calibrated if use_calibrated else fitted[selected]
        selection = {"selected_candidate": selected, "ranking": ranked, "criterion": "validation macro-F1, balanced accuracy, lower Brier",
                     "test_used_for_selection": False, "threshold": "argmax probabilities, fixed at 0.5",
                     "calibration": {"method": "sigmoid_train_only_3fold_OOF" if use_calibrated else "uncalibrated",
                                     "candidate_validation": calibrated_val, "raw_validation": raw_val,
                                     "decision_rule": "lower validation Brier and macro-F1 loss <=0.01", "selected": use_calibrated}}
        write_json(output / "selection.json", selection)  # Freeze before any test scoring.
        for name, pipeline in fitted.items():
            cols = model_features[name]
            comparison[name]["test_exploratory"] = metrics(y.loc[test], pipeline.predict_proba(x.loc[test, cols]))
        probabilities = selected_pipeline.predict_proba(x.loc[test, columns])
        final_metrics = metrics(y.loc[test], probabilities)
        scenarios = scenario_metrics(x.loc[test], y.loc[test], probabilities)
        selected_pipeline.predict_proba(x.loc[[test[0]], columns])  # warmup
        latencies = []
        for row_id in test[:50]:
            row = x.loc[[row_id], columns]
            t = time.perf_counter()
            selected_pipeline.predict_proba(row)
            latencies.append((time.perf_counter()-t)*1000)
    payloads = {}
    for name, pipeline in {**fitted, "selected": selected_pipeline}.items():
        filename = f"{name}.joblib"
        joblib.dump(pipeline, output / filename, compress=3)
        payloads[filename] = sha256(output / filename)
    # Snapshot precisely the source that implements the experiment, independent of Git dirtiness.
    code_dir = output / "source" / "audience_analysis" / "ai" / "tabular"
    code_dir.mkdir(parents=True)
    for path in Path(__file__).parent.glob("*.py"):
        shutil.copyfile(path, code_dir / path.name)
    for package_dir in [code_dir.parent, code_dir.parent.parent]:
        (package_dir / "__init__.py").write_text("", encoding="utf-8")
    env = versions()
    lock = "\n".join(f"{name}=={value}" for name, value in env.items() if name not in {"python", "platform"}) + "\n"
    (output / "requirements-lock.txt").write_text(lock, encoding="utf-8")
    report = {"scope": "exploratory_only_not_independent_person_generalization", "comparison": comparison,
              "selected": selection, "selected_test_exploratory": final_metrics, "selected_scenarios": scenarios,
              "cpu_latency_ms": {"n": len(latencies), "median": float(np.median(latencies)), "p95": float(np.percentile(latencies, 95)),
                                 "threads": 1, "scope": "warm one-row pipeline predict_proba, excludes I/O and video"},
              "independent_evaluation": {"status": "not_performed", "metrics": None}}
    write_json(output / "metrics-exploratory.json", report)
    write_json(output / "metrics-independent.json", report["independent_evaluation"])
    for path in sorted((output / "source").rglob("*.py")):
        payloads[path.relative_to(output).as_posix()] = sha256(path)
    for filename in ["audit.json", "split.json", "selection.json", "requirements-lock.txt", "metrics-exploratory.json", "metrics-independent.json"]:
        payloads[filename] = sha256(output / filename)
    manifest = {"format": "audience-tabular-package", "format_version": 1, "model_version": VERSION,
                "schema_id": SCHEMA_ID, "source": source, "classes": CLASSES, "class_order": [0, 1],
                "features": columns, "feature_schema": feature_schema(columns), "all_variants": {k: list(v) for k, v in VARIANTS.items()},
                "selected_payload": "selected.joblib", "selected_candidate": selected,
                "hashes_sha256": payloads, "libraries": env, "seed": seed,
                "parameters": {k: p.get_params()["classifier"].get_params() for k, p in fitted.items()},
                "preprocessing": {"numeric": "train median + missing indicators + StandardScaler", "categorical": "explicit blank imputation + dense one-hot; literal None retained", "structural_zero": "retained, never generated"},
                "calibration": selection["calibration"], "split": split_report["method"],
                "validated_for_attention": False, "p2_compatible": False, "ui_activation": "disabled",
                "limitations": ["V3 axes/units and annotation extension unverified", "no participant/session IDs",
                                "adjacent frames and recording setup may leak across row splits",
                                "labels partly derived from input behavioral cues; not cognitive ground truth",
                                "D is a presence proxy only; no proven equivalent application subset",
                                "No production, grading, sanctions or hidden monitoring use"]}
    write_json(output / "manifest.json", manifest)
    (output / "manifest.sha256").write_text(sha256(output / "manifest.json") + "\n", encoding="ascii")
    return report
