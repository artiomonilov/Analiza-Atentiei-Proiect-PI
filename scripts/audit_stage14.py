"""Read existing DAiSEE labels/caches/predictions; never fit or infer a model.

Run from the repository with its ML extra available and PYTHONPATH=src.
Only --out is written; raw ZIP videos and historical test prediction arrays are not read.
Participant CSVs/embeddings remain local research artifacts, excluded from Git.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
import zipfile

import numpy as np

from audience_analysis.video.daisee import parse_labels


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False,
                                    allow_nan=False) + "\n", encoding="utf-8")


def save_csv(path, rows):
    if not rows:
        return
    with Path(path).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def distribution(rows, label):
    counts = Counter(label(r) for r in rows)
    return [counts[c] for c in range(4)]


def participant_summary(rows, label):
    result = []
    for c in range(4):
        people = Counter(r["participant_id"] for r in rows if label(r) == c)
        result.append({"class": c, "clips": sum(people.values()),
                       "people": len(people), "maximum_one_person": max(people.values(), default=0),
                       "maximum_person_fraction": max(people.values(), default=0) / max(1, sum(people.values()))})
    return result


def roi_coverage(records):
    groups = defaultdict(list)
    for r in records:
        groups[(r["split"], r["participant_id"], r["engagement"])].append(r)
    result = []
    for (split, person, c), rows in sorted(groups.items()):
        good = sum(r["status"] == "OK" for r in rows)
        result.append({"split": split, "participant_id": person, "class": c,
                       "attempted": len(rows), "eligible": good,
                       "excluded": len(rows)-good, "coverage": good/len(rows)})
    return result


def probability_summary(labels, probabilities):
    labels = np.asarray(labels)
    p = np.asarray(probabilities)
    if p.shape != (len(labels), 4) or not np.isfinite(p).all():
        raise ValueError("Invalid saved probabilities")
    if not np.allclose(p.sum(axis=1), 1, atol=1e-6) or (p < 0).any():
        raise ValueError("Invalid probability simplex")
    pred = p.argmax(axis=1)
    result = []
    for c in range(4):
        pc = p[labels == c]
        result.append({"class": c, "support": len(pc),
                       "predicted_count": int((pred == c).sum()),
                       "mean_true_class_probability": float(pc[:, c].mean()) if len(pc) else None,
                       "mean_argmax_minus_true_probability": float((pc.max(axis=1)-pc[:, c]).mean()) if len(pc) else None,
                       "true_class_top2": int((np.argsort(-pc, axis=1)[:, :2] == c).any(axis=1).sum())})
    return result


def feature_description(directory, records):
    """Fixed descriptive scatter/centroid statistics; no estimator/scaler fitting."""
    vectors, labels = [], []
    for r in records:
        path = directory / r["file"]
        if digest(path) != r["sha256"]:
            raise ValueError(f"Cache SHA mismatch: {path}")
        with np.load(path, allow_pickle=False) as a:
            x = a["features"]
            if x.shape != (10, 576) or x.dtype != np.float32 or not np.isfinite(x).all():
                raise ValueError(f"Invalid embedding: {path}")
            times = a["sample_times_s"]
            if times.shape != (10,) or not np.allclose(times, np.arange(10), atol=.1, rtol=0):
                raise ValueError(f"Invalid cached sample times: {path}")
            vectors.append(x.mean(axis=0, dtype=np.float64))
        labels.append(r["engagement"])
    x, y = np.array(vectors), np.array(labels)
    center = x.mean(axis=0)
    means = np.array([x[y == c].mean(axis=0) for c in range(4)])
    within = sum(float(((x[y == c]-means[c])**2).sum()) for c in range(4))
    between = sum(int((y == c).sum())*float(((means[c]-center)**2).sum()) for c in range(4))
    distances = []
    for a in range(4):
        for b in range(a+1, 4):
            within_a = np.mean(np.sum((x[y == a]-means[a])**2, axis=1))
            within_b = np.mean(np.sum((x[y == b]-means[b])**2, axis=1))
            distance = np.linalg.norm(means[a]-means[b])
            distances.append({"classes": [a, b], "centroid_distance": float(distance),
                              "distance_over_pooled_within_rms": float(distance/np.sqrt((within_a+within_b)/2))})
    return {"n": len(x), "dimensions": x.shape[1], "finite": True,
            "between_over_within_scatter": between/within,
            "pairs": distances, "interpretation": "descriptive overlap; not a separability test or a new classifier"}


def git_inventory(root):
    def git(*args):
        if args[0] == "ls-files":
            raw = subprocess.check_output(["git", *args, "-z"], cwd=root)
            return [p for p in raw.decode("utf-8").split("\0") if p]
        return subprocess.check_output(["git", *args], cwd=root, text=True).splitlines()
    tracked = git("ls-files")
    pending = git("ls-files", "--others", "--exclude-standard")
    modules = {}
    for name in set(tracked+pending):
        if name.startswith("src/") and name.endswith(".py"):
            parts = list(Path(name).with_suffix("").parts[1:])
            if parts[-1] == "__init__":
                parts.pop()
            modules[".".join(parts)] = name
    missing, edges, external = [], [], set()
    for module, name in sorted(modules.items()):
        tree = ast.parse((root/name).read_text(encoding="utf-8-sig"))
        package = module if name.endswith("__init__.py") else module.rpartition(".")[0]
        for node in ast.walk(tree):
            targets = []
            if isinstance(node, ast.Import):
                targets = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    bits = package.split(".")
                    prefix = bits[:len(bits)-node.level+1]
                    base = ".".join(prefix+([node.module] if node.module else []))
                else:
                    base = node.module or ""
                targets = [base]
                targets += [base+"."+a.name for a in node.names if base+"."+a.name in modules]
            for target in targets:
                if target.startswith("audience_analysis"):
                    if target not in modules:
                        missing.append({"source": name, "import": target, "line": node.lineno})
                    else:
                        edges.append({"source": name, "target": modules[target], "line": node.lineno,
                                      "target_tracked_at_head": modules[target] in tracked})
                elif target and target.split(".")[0] not in sys.stdlib_module_names:
                    external.add(target.split(".")[0])
    binary_ext = {".onnx", ".pt", ".pth", ".npz", ".zip", ".png", ".jpg", ".mp4", ".avi", ".joblib", ".pkl", ".csv"}
    ignored = git("ls-files", "--others", "--ignored", "--exclude-standard")
    ignored_roots = defaultdict(lambda: {"files": 0, "bytes": 0})
    for name in ignored:
        group = name.split("/")[0]
        ignored_roots[group]["files"] += 1
        ignored_roots[group]["bytes"] += (root/name).stat().st_size
    return {"head": git("rev-parse", "HEAD")[0], "branch": git("branch", "--show-current")[0],
            "tracked_count": len(tracked), "untracked_nonignored": pending,
            "status": git("status", "--porcelain=v1"),
            "package_modules": len(modules), "missing_static_internal_imports": missing,
            "internal_imports": edges, "external_import_roots": sorted(external),
            "ignored_roots": dict(ignored_roots),
            "tracked_data_or_binary_candidates": [{"path": p, "bytes": (root/p).stat().st_size}
                                                   for p in tracked if Path(p).suffix.lower() in binary_ext],
            "scope": "AST local package imports; does not prove optional native/runtime compatibility or dynamic imports"}


def audit(root, archive, out, include_features=True):
    out = out.resolve()
    # Refuse overwriting an old stage, source directory or dataset directory.
    if not out.is_relative_to((root/"artifacts/stage14").resolve()):
        raise ValueError("Output must be inside artifacts/stage14")
    out.mkdir(parents=True, exist_ok=True)
    manifest_path = root/"artifacts/daisee/manifest.json"
    manifest = read_json(manifest_path)
    clips = manifest["clips"]
    by_id = {r["clip_id"]: r for r in clips}
    if len(by_id) != len(clips):
        raise ValueError("Duplicate clip ID")
    hashes = {str(manifest_path.relative_to(root)): digest(manifest_path)}
    def js(name):
        hashes[name] = digest(root/name)
        return read_json(root/name)
    with zipfile.ZipFile(archive) as z:
        labels = {}
        extension_aliases = Counter()
        for split in ["Train", "Validation", "Test", "All"]:
            raw = z.read(f"DAiSEE/Labels/{split}Labels.csv")
            assert hashlib.sha256(raw).hexdigest() == manifest["source"]["label_hashes"][split]
            labels[split.lower()] = parse_labels(raw)
            if split != "All":
                listed = {PurePosixPath(s.strip()).stem for s in z.read(f"DAiSEE/DataSet/{split}.txt").decode().splitlines() if s.strip()}
                assert listed == {r["clip_id"] for r in clips if r["split"] == split.lower()}
                for row in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
                    clip = by_id[PurePosixPath(row["ClipID"]).stem]
                    extension_aliases[PurePosixPath(row["ClipID"]).suffix+"->"+PurePosixPath(clip["archive_member"]).suffix] += 1
        infos = {i.filename: i for i in z.infolist()}
        assert len(infos) == len(z.infolist())
        for r in clips:
            p = PurePosixPath(r["archive_member"])
            info = infos[str(p)]
            assert p.stem == r["clip_id"] == p.parts[4] and p.parts[3] == r["participant_id"]
            assert p.parts[2].lower() == r["split"]
            assert info.file_size == r["video_bytes"] and f"{info.CRC:08x}" == r["archive_crc32"]
            assert labels[r["split"]].get(r["clip_id"]) == r["labels"]
        nonvideo = [n for n, i in infos.items() if not i.is_dir() and PurePosixPath(n).suffix.lower() not in {".avi", ".mp4"}]
    official = [r for r in clips if r["labels"] is not None]
    split_labels = {r["clip_id"]: r["labels"] for r in official}
    missing_all = sorted(set(split_labels)-set(labels["all"]))
    conflicts = sorted(k for k in set(split_labels)&set(labels["all"]) if split_labels[k] != labels["all"][k])
    assert not conflicts
    csv_path = root/"artifacts/daisee/p2-features-final-v1/features.csv"
    hashes[str(csv_path.relative_to(root))] = digest(csv_path)
    with csv_path.open(encoding="utf-8-sig", newline="") as stream:
        p2 = list(csv.DictReader(stream))
    assert len(p2) == len(official) and len({r["clip_id"] for r in p2}) == len(p2)
    for r in p2:
        m = by_id[r["clip_id"]]
        r["engagement"] = int(r["engagement"])
        assert r["engagement"] == m["labels"]["engagement"] and r["split"] == m["split"] and r["participant_id"] == m["participant_id"]
    good = [r for r in p2 if r["status"] == "OK"]
    p2_good = {r["clip_id"]: r for r in good}
    video_hashes = defaultdict(list)
    for r in p2:
        if r["video_sha256"]:
            video_hashes[r["video_sha256"]].append(r["clip_id"])
    duplicates = [ids for ids in video_hashes.values() if len(ids) > 1]
    participants = {s: {r["participant_id"] for r in clips if r["split"] == s} for s in ["train", "validation", "test"]}
    overlap = {a+":"+b: sorted(participants[a]&participants[b]) for a, b in [("train", "validation"), ("train", "test"), ("validation", "test")]}
    assert not any(overlap.values()) and not duplicates
    roi, roi_manifests = [], {}
    for split in ["train", "validation"]:
        directory = root/f"artifacts/stage13/roi-{split}-v1"
        d = js(str((directory/"manifest.json").relative_to(root)))
        assert d["complete"] and not d["test_extracted"]
        assert d["dataset_manifest_sha256"] == digest(manifest_path) and d["cohort_csv_sha256"] == digest(csv_path)
        for name, expected in d["source_sha256"].items():
            assert digest(root/"src/audience_analysis"/name) == expected
        assert {r["clip_id"] for r in d["records"]} == {r["clip_id"] for r in good if r["split"] == split}
        for r in d["records"]:
            source = p2_good[r["clip_id"]]
            assert all(r[k] == source[k] for k in ["split", "participant_id", "engagement", "video_sha256"])
            assert len(r["observations"]) == 10
            if r["status"] == "OK":
                assert all(o["status"] == "OK" for o in r["observations"])
        roi.extend(d["records"])
        roi_manifests[split] = d
    roi_good = [r for r in roi if r["status"] == "OK"]
    class_rows, person_rows = [], []
    for cohort, rows, label in [("official", official, lambda r: r["labels"]["engagement"]), ("p2", good, lambda r: r["engagement"]), ("roi", roi_good, lambda r: r["engagement"])]:
        for split in ["train", "validation", "test"]:
            selected = [r for r in rows if r["split"] == split]
            if cohort == "roi" and split == "test":
                continue  # unknown is not zero coverage
            class_rows.append({"cohort": cohort, "split": split, "n": len(selected),
                               "people": len({r["participant_id"] for r in selected}),
                               **{f"class_{c}": n for c, n in enumerate(distribution(selected, label))}})
            person_rows.extend({"cohort": cohort, "split": split, **r} for r in participant_summary(selected, label))
    coverage = roi_coverage(roi)
    save_csv(out/"class-distribution.csv", class_rows)
    save_csv(out/"class-participant-support.csv", person_rows)
    save_csv(out/"roi-by-participant-class.csv", coverage)
    person_totals = []
    for split, person in sorted({(r["split"], r["participant_id"]) for r in roi}):
        rs = [r for r in coverage if r["split"] == split and r["participant_id"] == person]
        total, eligible = sum(r["attempted"] for r in rs), sum(r["eligible"] for r in rs)
        person_totals.append({"split": split, "participant_id": person, "attempted": total,
                              "eligible": eligible, "excluded": total-eligible, "coverage": eligible/total})
    save_csv(out/"roi-by-participant.csv", person_totals)
    exclusions = [{"clip_id": r["clip_id"], "participant_id": r["participant_id"], "split": r["split"],
                   "class": r["engagement"], "reasons": "|".join(sorted({o["status"] for o in r["observations"] if o["status"] != "OK"}))}
                  for r in roi if r["status"] != "OK"]
    save_csv(out/"roi-unavailable.csv", exclusions)
    save_csv(out/"p2-excluded.csv", [{k: r[k] for k in ["clip_id", "participant_id", "split", "engagement", "status", "error"]} for r in p2 if r["status"] != "OK"])
    s13 = js("artifacts/stage13/models-v1/comparison.json")
    metrics = {k: s13[k] for k in ["baseline_majority_common", "baseline_ordinal_common", "matched_fullframe_reference"]}
    metrics.update({k: v["validation"] for k, v in s13["variants"].items()})
    metrics.update({"stage12_common_"+k: v for k, v in s13["original_stage12_on_common_validation"].items()})
    saved_probabilities = {}
    val_roi = {r["clip_id"]: r for r in roi_good if r["split"] == "validation"}
    for variant in ["A_frozen", "B_partial"]:
        path = root/f"artifacts/stage13/models-v1/{variant}/validation-predictions.npz"
        hashes[str(path.relative_to(root))] = digest(path)
        with np.load(path, allow_pickle=False) as a:
            ids, y, p = a["clip_id"].astype(str), a["labels"], a["probabilities"]
            assert len(ids) == len(set(ids)) and set(ids) == set(val_roi)
            assert all(int(c) == val_roi[i]["engagement"] for i, c in zip(ids, y))
            confusion = np.zeros((4, 4), dtype=int)
            np.add.at(confusion, (y, p.argmax(axis=1)), 1)
            assert confusion.tolist() == metrics[variant]["confusion_matrix"]
            saved_probabilities[variant] = probability_summary(y, p)
    feature_stats = {}
    if include_features:
        for split in ["train", "validation"]:
            eligible = [r for r in roi_good if r["split"] == split]
            feature_stats["roi_"+split] = feature_description(root/f"artifacts/stage13/roi-{split}-v1", eligible)
            fullpath = f"artifacts/stage12/visual-{split}-v1/manifest.json"
            full = js(fullpath)
            subset = {r["clip_id"] for r in eligible}
            fullrecords = [r for r in full["records"] if r["clip_id"] in subset]
            assert len(fullrecords) == len(eligible)
            eligible_map = {r["clip_id"]: r for r in eligible}
            assert all(all(r[k] == eligible_map[r["clip_id"]][k] for k in ["engagement", "participant_id", "split", "video_sha256"]) for r in fullrecords)
            feature_stats["fullframe_common_"+split] = feature_description(root/f"artifacts/stage12/visual-{split}-v1", fullrecords)
    old = js("artifacts/daisee/engagement-model-v1/evaluation.json")
    # Historical JSON is read, never recompute old test predictions or change the test.
    old_summary = {k: {s: v[s] for s in ["validation", "test"]} for k, v in old["comparison"].items()}
    s11 = js("artifacts/stage11/geometry-train-validation-v2/validation-comparison.json")
    s12 = js("artifacts/stage12/mean-models-v1/comparison.json")
    tab = js("artifacts/tabular-v3-1.0.0/metrics-exploratory.json")
    save_json(out/"historical-metrics.json", {"daisee_stage10": old_summary, "stage11": s11,
                                           "stage12": s12, "stage13_common": metrics,
                                           "mendeley_selection": js("artifacts/tabular-v3-1.0.0/selection.json"),
                                           "mendeley_candidate_names": list(tab["comparison"])})
    result = {"format": "stage14-read-only-audit-v1", "training_executed": False, "inference_executed": False,
              "test_rescored": False, "archive": str(archive.resolve()),
              "archive_sha256_previously_verified_not_rehashed": manifest["source"]["archive_sha256"],
              "zip_central_directory_and_label_hashes_checked": True,
              "full_archive_crc_not_rechecked": True,
              "nonvideo_archive_members": nonvideo, "local_raw_rater_votes_available": False,
              "extension_aliases": dict(extension_aliases), "split_missing_in_all": missing_all,
              "all_only_count": len(set(labels["all"])-set(split_labels)), "label_conflicts": conflicts,
              "class_distribution": class_rows, "class_participant_support": person_rows,
              "raw_people_by_split": {k: len(v) for k, v in participants.items()}, "participant_overlap": overlap,
              "exact_video_hash_duplicates_observed": duplicates,
              "video_hash_coverage": sum(len(v) for v in video_hashes.values()),
              "session_metadata_available": False, "roi_test": "NOT_ATTEMPTED",
              "p2_exclusions": dict(Counter(r["status"] for r in p2 if r["status"] != "OK")),
              "roi_reasons_overlapping": dict(Counter(reason for r in exclusions for reason in r["reasons"].split("|"))),
              "roi_people_minimum_coverage": {s: min(r["coverage"] for r in person_totals if r["split"] == s) for s in ["train", "validation"]},
              "common_validation_metrics": metrics, "saved_validation_probabilities": saved_probabilities,
              "feature_descriptions": feature_stats,
              "historical_stage13_verification_not_rerun": js("artifacts/stage13/model-verification.json"),
              "input_hashes": hashes, "audit_script_sha256": digest(Path(__file__))}
    save_json(out/"audit.json", result)
    save_json(out/"git-inventory.json", git_inventory(root))
    print(json.dumps({"output": str(out), "cohorts": class_rows,
                      "roi_people_minimum_coverage": result["roi_people_minimum_coverage"],
                      "video_hash_coverage": result["video_hash_coverage"], "training_executed": False}, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path, required=True)
    p.add_argument("--out", type=Path, default=Path("artifacts/stage14/audit-v1"))
    p.add_argument("--skip-features", action="store_true", help="metadata-only audit; omit existing embedding statistics")
    args = p.parse_args()
    audit(Path.cwd().resolve(), args.archive, args.out, not args.skip_features)


if __name__ == "__main__":
    main()
