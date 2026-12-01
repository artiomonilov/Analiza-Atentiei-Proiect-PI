"""Explicit local CSV/ZIP ingestion and audit. Never downloads datasets."""
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np
import pandas as pd

from .schema import FEATURES, CATEGORICAL, SCHEMA_ID, labels, normalize


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def read_dataset(path):
    path = Path(path)
    raw = path.read_bytes()
    member = None
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            matches = [n for n in archive.namelist() if n.rsplit("/", 1)[-1] == "attention_detection_dataset_v3.csv"]
            if len(matches) != 1:
                raise ValueError("ZIP must contain exactly one V3 CSV; V1/V2 are never combined")
            member = matches[0]
            if archive.getinfo(member).file_size > 100_000_000:
                raise ValueError("V3 member exceeds offline size limit")
            raw = archive.read(member)
    # keep_default_na=False preserves the literal category 'None'.
    frame = pd.read_csv(io.BytesIO(raw), keep_default_na=False)
    if set(frame.columns) != {*FEATURES, "label"}:
        raise ValueError("Dataset must have exactly the documented 37 features and label")
    source = {"doi": "10.17632/smzggbnkd2.3", "version": 3,
              "url": "https://data.mendeley.com/datasets/smzggbnkd2/3", "license": "CC BY 4.0",
              "input_sha256": sha256(path), "csv_sha256": hashlib.sha256(raw).hexdigest(),
              "archive_member": member, "schema_id": SCHEMA_ID}
    return frame, source


def feature_keys(x):
    # Exact canonical values, not rounding-based near-duplicate removal.
    return x.apply(lambda row: hashlib.sha256(json.dumps(
        [None if pd.isna(v) else v for v in row], separators=(",", ":"), allow_nan=False).encode()).hexdigest(), axis=1)


def clean_dataset(frame):
    x, y = normalize(frame), labels(frame)
    keys = feature_keys(x)
    conflicting = set(y.groupby(keys).nunique().loc[lambda s: s > 1].index)
    good = ~keys.isin(conflicting) & ~keys.duplicated()
    # Preserve original zero-based data row IDs for split replay.
    return x.loc[good], y.loc[good], keys.loc[good], {
        "policy": "drop all contradictory full-feature groups; keep first of identical consistent features",
        "conflicting_feature_groups": len(conflicting), "conflicting_rows_removed": int(keys.isin(conflicting).sum()),
        "total_rows_removed": int((~good).sum()), "retained_rows": int(good.sum())}


def audit_dataset(frame, source):
    x, y = normalize(frame), labels(frame)
    keys = feature_keys(x)
    conflicts = y.groupby(keys).nunique()
    columns = {}
    for c in frame:
        col = y if c == "label" else x[c]
        entry = {"raw_dtype": str(frame[c].dtype), "normalized_dtype": str(col.dtype),
                 "missing_cells": int(col.isna().sum()), "literal_None": int((frame[c] == "None").sum()),
                 "unique": int(col.nunique(dropna=False))}
        if c in CATEGORICAL or c == "label":
            entry["counts"] = {str(k): int(v) for k, v in col.value_counts(dropna=False).items()}
        else:
            d = col.describe(percentiles=[.01, .25, .5, .75, .99]).to_dict()
            entry["summary"] = {k: None if pd.isna(v) else float(v) for k, v in d.items()}
            q1, q3 = col.quantile(.25), col.quantile(.75)
            entry["outside_3_IQR"] = int(((col < q1 - 3 * (q3-q1)) | (col > q3 + 3 * (q3-q1))).sum())
        columns[c] = entry
    _, _, _, cleaning = clean_dataset(frame)
    patterns = ["face_present", "no_of_face", "hand_count", "head_pose", "phone_present", "gaze_on_screen", "gaze_direction"]
    cues = {}
    for c in patterns:
        table = pd.crosstab(x[c], y).reindex(columns=[0, 1], fill_value=0)
        cues[c] = {str(k): {str(label): int(n) for label, n in row.items()} for k, row in table.iterrows()}
    # Association diagnostics, never used as cognitive ground truth or production fallback.
    gaze_rule = (1-x.gaze_on_screen).astype(float)
    return {"source": source, "rows": len(frame), "columns_count": len(frame.columns), "columns": columns,
            "class_counts": {str(k): int(v) for k, v in y.value_counts().sort_index().items()},
            "exact_duplicate_rows": int(frame.duplicated().sum()),
            "duplicate_feature_rows": int(keys.duplicated().sum()),
            "contradictory_feature_groups": int((conflicts > 1).sum()), "cleaning": cleaning,
            "participant_session_video_identifiers": [],
            "participant_independence": "unverifiable; random row split is exploratory; temporal neighbors may leak",
            "label_crosstabs": cues, "gaze_off_screen_rule_agreement": float((gaze_rule == y).mean()),
            "units": "V3 poses/axes/normalization undocumented; coordinates pixel-like; no conversion assumed",
            "outlier_policy": "report only; preserve all non-conflicting observations; no full-data scaling or clipping",
            "missing_policy": "blank cells are missing; literal None is a structural category; zeros are retained"}


def audit_measurements(path):
    """Numeric inspection of an actual export, separate from V3 training data."""
    raw = pd.read_csv(path, keep_default_na=False)
    report = {"sha256": sha256(path), "rows": len(raw), "columns": list(raw.columns), "ranges": {},
              "independent_attention_labels": False, "use": "compatibility audit only, never training/test"}
    for c in ["yaw", "pitch", "roll", "left_iris_x", "left_iris_y", "right_iris_x", "right_iris_y"]:
        if c in raw:
            n = pd.to_numeric(raw[c].replace("", np.nan), errors="coerce")
            report["ranges"][c] = {"available": int(n.notna().sum()), "min": None if n.dropna().empty else float(n.min()),
                                   "max": None if n.dropna().empty else float(n.max())}
    return report
