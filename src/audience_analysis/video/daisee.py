"""Explicit authorized local DAiSEE ZIP import and resumable real P2 extraction.

No archive scripts are executed. No video or dataset is downloaded.
"""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import tempfile
import time
import zipfile

SPLITS = {"Train": "train", "Validation": "validation", "Test": "test"}
LABELS = ("Boredom", "Engagement", "Confusion", "Frustration")


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False)+"\n", encoding="utf-8")


def parse_labels(raw):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    reader.fieldnames = [n.strip() for n in reader.fieldnames or []]
    if set(reader.fieldnames) != {"ClipID", *LABELS}:
        raise ValueError("Unexpected DAiSEE label columns")
    result = {}
    for row in reader:
        clip = PurePosixPath(row["ClipID"]).stem
        if not clip.isdigit() or clip in result:
            raise ValueError("Duplicate/invalid clip label ID")
        if any(row[k].strip() not in {"0", "1", "2", "3"} for k in LABELS):
            raise ValueError("DAiSEE labels must be levels 0..3")
        result[clip] = {k.lower(): int(row[k]) for k in LABELS}
    return result


def build_manifest(archive_path, *, authorized=False):
    if not authorized:
        raise ValueError("Explicit research authorization acknowledgment required")
    rows, seen, participants = [], set(), defaultdict(set)
    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)): raise ValueError("Duplicate archive member")
        labels = {s: parse_labels(archive.read(f"DAiSEE/Labels/{s}Labels.csv")) for s in SPLITS}
        all_labels = parse_labels(archive.read("DAiSEE/Labels/AllLabels.csv"))
        label_hashes = {s: hashlib.sha256(archive.read(f"DAiSEE/Labels/{s}Labels.csv")).hexdigest() for s in [*SPLITS, "All"]}
        disagreements, missing_all = [], []
        for info in archive.infolist():
            p = PurePosixPath(info.filename)
            if p.suffix.lower() not in {".avi", ".mp4"}: continue
            parts = p.parts
            if (len(parts) != 6 or parts[:2] != ("DAiSEE", "DataSet") or parts[2] not in SPLITS
                    or not parts[3].isdigit() or parts[4] != p.stem or ".." in parts):
                raise ValueError(f"Unexpected video member layout: {p}")
            split, person, clip = SPLITS[parts[2]], parts[3], p.stem
            if clip in seen: raise ValueError("Duplicate video stem (including avi/mp4)")
            seen.add(clip); participants[person].add(split)
            target = labels[parts[2]].get(clip)
            if target and clip in all_labels and target != all_labels[clip]: disagreements.append(clip)
            if target and clip not in all_labels: missing_all.append(clip)
            rows.append({"clip_id": clip, "participant_id": person, "session_id": None,
                         "split": split, "archive_member": str(p), "video_bytes": info.file_size,
                         "archive_crc32": f"{info.CRC:08x}", "labels": target,
                         "label_origin": f"{parts[2]}Labels.csv" if target else None,
                         "status": "LABELED" if target else "NO_OFFICIAL_SPLIT_LABEL"})
        overlap = {p: sorted(ss) for p, ss in participants.items() if len(ss) > 1}
        if overlap: raise ValueError(f"Participant leakage across official splits: {overlap}")
        for s in SPLITS:
            available = {r["clip_id"] for r in rows if r["split"] == SPLITS[s]}
            if set(labels[s])-available: raise ValueError("Labels reference absent video stems")
            listed = {PurePosixPath(n.strip()).stem for n in archive.read(f"DAiSEE/DataSet/{s}.txt").decode().splitlines() if n.strip()}
            if listed != available: raise ValueError("Official clip list disagrees with archive videos")
    rows.sort(key=lambda r: (r["split"], r["participant_id"], r["clip_id"]))
    audit = {"video_count": len(rows), "labeled_count": sum(r["labels"] is not None for r in rows),
             "participant_count": len(participants), "participant_overlap": overlap,
             "split_counts": dict(Counter(r["split"] for r in rows)),
             "labeled_split_counts": dict(Counter(r["split"] for r in rows if r["labels"])),
             "engagement_class_counts": {s: dict(sorted(Counter(str(r["labels"]["engagement"]) for r in rows if r["split"] == s and r["labels"]).items())) for s in SPLITS.values()},
             "all_labels_count": len(all_labels), "split_labels_missing_in_AllLabels": missing_all,
             "split_vs_AllLabels_disagreement_clip_ids": disagreements,
             "label_policy": "official per-split CSV only; AllLabels is audited, never silently merged",
             "extension_policy": "match exact unique clip stem; .avi labels may refer to .mp4 video",
             "session_ids": "not inferred from undocumented filename digits"}
    return {"format": "daisee-p2-manifest-v1", "source": {"url": "https://people.iith.ac.in/vineethnb/resources/daisee/index.html",
            "archive_sha256": sha256(archive_path), "label_hashes": label_hashes,
            "research_authorized": True, "terms": "research only, no redistribution of images/video"},
            "audit": audit, "clips": rows}


def _extract_job(job):
    archive_path, row, model_path, pp, output = job
    # Native thread pools are bounded per process; no model download.
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"
    import cv2
    cv2.setNumThreads(1)
    from ..contracts import FramePacket, SourceConfig
    from ..engine.engagement_extraction import P2FeatureStream
    from .sources import FileSource
    from ..engine.engagement_features import FEATURES, SCHEMA_VERSION
    started = time.perf_counter()
    result = {k: row[k] for k in ("clip_id", "participant_id", "split")}
    result.update({"engagement": row["labels"]["engagement"], "feature_schema_version": SCHEMA_VERSION,
                   "preprocessing_version": pp, "data_kind": "real_daisee", "label_origin": row["label_origin"]})
    with tempfile.TemporaryDirectory(prefix="clip-", dir=Path(output) / "tmp") as temporary:
        path = Path(temporary) / (row["clip_id"] + PurePosixPath(row["archive_member"]).suffix)
        try:
            with zipfile.ZipFile(archive_path) as archive:
                raw = archive.read(row["archive_member"])
            video_hash = hashlib.sha256(raw).hexdigest()
            path.write_bytes(raw); del raw
            source = SourceConfig("C"+row["clip_id"], row["clip_id"], "file", str(path.resolve()))
            reader = FileSource(path)
            stream = None
            try:
                if not reader.duration_s or not 9.5 <= reader.duration_s <= 10.5 or not reader.fps > 0:
                    raise ValueError("Clip duration/FPS outside fixed 10s protocol")
                stream = P2FeatureStream(source, "R"+row["clip_id"], model_path, pp)
                decoded = 0
                for second in range(10):
                    item = reader.read_at_frame(round(second*reader.fps))
                    if item is None: raise ValueError("Video ended before its declared duration")
                    frame, timestamp, bgr = item; decoded += 1
                    if abs(timestamp-second) > .1:
                        raise ValueError("Sparse decoder timestamp differs from requested sample")
                    stream.add(FramePacket(source.source_id, stream.run_id, frame, timestamp, bgr,
                                           timestamp_source=reader.timestamp_source))
                window = stream.finish()
                result.update(window.features)
                result.update({"status": window.status, "sample_count": window.sample_count,
                               "track_id": window.track_id, "video_sha256": video_hash,
                               "duration_s": reader.duration_s, "decoded_frames": decoded,
                               "blink_status": "unavailable_no_individual_calibration_and_1Hz_sampling"})
            finally:
                reader.close()
                if stream: stream.close()
        except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as error:
            result.update({c: None for c in FEATURES})
            result.update({"status": "EXTRACTION_ERROR", "error": f"{type(error).__name__}: {error}", "sample_count": 0})
    result["extraction_seconds"] = time.perf_counter()-started
    write_json(Path(output) / "clips" / (row["clip_id"]+".json"), result)
    return row["clip_id"], result["status"]


def extract(manifest_path, archive_path, model_path, output, *, workers=2, limit=None):
    from ..engine.engagement_features import runtime_preprocessing
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    if manifest.get("format") != "daisee-p2-manifest-v1" or not manifest["source"]["research_authorized"]:
        raise ValueError("Unrecognized or unauthorized manifest")
    if sha256(archive_path) != manifest["source"]["archive_sha256"]:
        raise ValueError("Source archive changed")
    pp, config, native = runtime_preprocessing(model_path)
    output = Path(output)
    (output / "clips").mkdir(parents=True, exist_ok=True)
    (output / "tmp").mkdir(exist_ok=True)
    params = {"preprocessing_version": pp, "parameters": config, "manifest_sha256": sha256(manifest_path),
              "native_versions": native}
    config_file = output / "extraction.json"
    if config_file.exists() and json.loads(config_file.read_text()) != params:
        raise ValueError("Resume would mix preprocessing/native versions or dataset provenance")
    write_json(config_file, params)
    candidates = [r for r in manifest["clips"] if r["labels"] is not None]
    if limit is not None: candidates = candidates[:limit]
    jobs = []
    for row in candidates:
        path = output / "clips" / (row["clip_id"]+".json")
        if path.exists():
            old = json.loads(path.read_text())
            if old["preprocessing_version"] != pp or old["engagement"] != row["labels"]["engagement"]:
                raise ValueError("Incompatible cached clip")
        else:
            jobs.append((str(Path(archive_path).resolve()), row, str(Path(model_path).resolve()), pp, str(output.resolve())))
    print(f"Extract {len(jobs)} clips; cached {len(candidates)-len(jobs)}; workers={workers}", flush=True)
    counts = Counter()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i, (_, status) in enumerate(pool.map(_extract_job, jobs, chunksize=1), 1):
            counts[status] += 1
            if i % 25 == 0 or i == len(jobs):
                progress = {"new_completed": i, "new_total": len(jobs), "statuses": dict(counts)}
                write_json(output / "progress.json", progress)
                print(json.dumps(progress), flush=True)
    import pandas as pd
    data = [json.loads((output / "clips" / (r["clip_id"]+".json")).read_text()) for r in candidates]
    pd.DataFrame(data).to_csv(output / "features.csv", index=False)
    write_json(output / "dataset-summary.json", {"rows": len(data), "status_counts": dict(Counter(r["status"] for r in data)),
               "complete_labeled_manifest": limit is None, "preprocessing_version": pp,
               "features_csv_sha256": sha256(output / "features.csv"), "manifest_sha256": sha256(manifest_path)})


def main(argv=None):
    parser = argparse.ArgumentParser(description="Authorized local DAiSEE preparation via P2")
    sub = parser.add_subparsers(dest="command", required=True)
    audit = sub.add_parser("manifest")
    audit.add_argument("archive"); audit.add_argument("--research-authorized", action="store_true"); audit.add_argument("--out", required=True)
    extraction = sub.add_parser("extract")
    for arg in ["manifest", "archive", "model"]: extraction.add_argument(arg)
    extraction.add_argument("--out", required=True); extraction.add_argument("--workers", type=int, default=2)
    extraction.add_argument("--limit", type=int)
    args = parser.parse_args(argv)
    if args.command == "manifest":
        result = build_manifest(args.archive, authorized=args.research_authorized)
        write_json(args.out, result); print(json.dumps(result["audit"], indent=2))
    else:
        if args.workers not in range(1, 9): parser.error("workers must be 1..8")
        extract(args.manifest, args.archive, args.model, args.out, workers=args.workers, limit=args.limit)


if __name__ == "__main__": main()
