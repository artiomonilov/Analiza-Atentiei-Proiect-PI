"""P2 clip/window aggregation of existing facial measurements, without ML or UI.

One clip label belongs to one window, never to individual frames. Sampling is
causal at 1 Hz. The same builder is usable with captured FacialFeatureResults.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import math
from pathlib import Path

import numpy as np

SCHEMA_VERSION = "p2-engagement-window-v1"
SAMPLE_MS = 1000
WINDOW_MS = 10000
MAX_GAP_MS = 1500
CHANNELS = ("yaw", "pitch", "roll", "left_ear", "right_ear", "left_iris_x", "left_iris_y", "right_iris_x", "right_iris_y")
HEAD_FEATURES = tuple(f"{c}_{s}" for c in CHANNELS[:3] for s in ("mean", "std"))
EYE_FEATURES = tuple(f"{c}_{s}" for c in CHANNELS[3:] for s in ("mean", "std"))
TEMPORAL_FEATURES = tuple(f"{c}_speed" for c in CHANNELS)
QUALITY_FEATURES = ("face_coverage", "head_coverage", "left_ear_coverage", "right_ear_coverage", "left_iris_coverage", "right_iris_coverage")
FEATURES = (*HEAD_FEATURES, *EYE_FEATURES, *TEMPORAL_FEATURES, *QUALITY_FEATURES)
VARIANTS = {"head": (*HEAD_FEATURES, "head_coverage"),
            "eyes": (*EYE_FEATURES, *QUALITY_FEATURES[2:]),
            "temporal": (*TEMPORAL_FEATURES, *QUALITY_FEATURES), "combined": FEATURES}


def preprocessing_id(landmarker_sha256, detector_sha256):
    """Hash actual P2 implementations, sampling policy and both model assets."""
    root = Path(__file__).resolve().parents[1]
    names = ["engine/engagement_features.py", "engine/engagement_extraction.py", "engine/facial.py", "video/preprocessing.py", "video/tracking.py",
             "video/sources.py", "video_processor.py", "head_pose.py", "eye_features.py", "face_landmarker.py", "temporal_analysis.py"]
    hashes = {n: hashlib.sha256((root / n).read_bytes()).hexdigest() for n in names}
    config = {"schema": SCHEMA_VERSION, "sample_ms": SAMPLE_MS, "window_ms": WINDOW_MS,
              "max_gap_ms": MAX_GAP_MS, "tracker_max_missed_s": 1.5, "calibration": "none",
              "source": hashes, "landmarker_sha256": landmarker_sha256, "detector_sha256": detector_sha256}
    return "p2eng-" + hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest(), config


def runtime_preprocessing(model_path):
    from importlib.metadata import version, PackageNotFoundError
    from ..video.preprocessing import DEFAULT_DETECTOR_PATH
    def file_hash(path):
        with Path(path).open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()
    base, parameters = preprocessing_id(file_hash(model_path), file_hash(DEFAULT_DETECTOR_PATH))
    native = {}
    for name in ["numpy", "mediapipe", "opencv-contrib-python", "opencv-python"]:
        try: native[name] = version(name)
        except PackageNotFoundError: pass
    return base+"-"+hashlib.sha256(json.dumps(native, sort_keys=True).encode()).hexdigest()[:12], parameters, native


def valid_number(v):
    return isinstance(v, (float, int)) and not isinstance(v, bool) and math.isfinite(v)


@dataclass(frozen=True)
class FeatureWindow:
    source_id: str
    run_id: str
    track_id: int | None
    capture_epoch: int
    window_id: str
    start_ms: int
    end_ms: int
    preprocessing_version: str
    features: dict
    status: str
    sample_count: int
    feature_schema_version: str = SCHEMA_VERSION

    def __post_init__(self):
        from ..contracts import counter, identifier
        identifier(self.source_id); identifier(self.run_id); identifier(self.window_id)
        for v in (self.capture_epoch, self.start_ms, self.end_ms, self.sample_count): counter(v)
        if self.track_id is not None: counter(self.track_id)
        if self.end_ms - self.start_ms != WINDOW_MS or not self.preprocessing_version:
            raise ValueError("Fixed 10s window and preprocessing provenance required")
        if self.feature_schema_version != SCHEMA_VERSION or set(self.features) != set(FEATURES):
            raise ValueError("Incompatible P2 engagement feature schema")
        if any(v is not None and not valid_number(v) for v in self.features.values()):
            raise ValueError("Features must be finite numbers or explicit None")
        for c in QUALITY_FEATURES:
            if not valid_number(self.features[c]) or not 0 <= self.features[c] <= 1:
                raise ValueError("Coverage must be within [0,1]")
        if self.status not in {"OK", "NO_FACE", "INSUFFICIENT_DATA", "TRACK_CHANGED"}:
            raise ValueError("Unknown window quality status")
        object.__setattr__(self, "features", dict(self.features))

    def to_dict(self): return asdict(self)


class FeatureWindowBuilder:
    """A single fixed window. Context changes are rejected; explicit new builder on restart."""
    def __init__(self, source_id, run_id, preprocessing_version, *, start_ms=0, capture_epoch=0, window_id="W0"):
        self.source_id, self.run_id = source_id, run_id
        self.preprocessing_version = preprocessing_version
        self.start, self.end, self.epoch, self.window_id = start_ms, start_ms + WINDOW_MS, capture_epoch, window_id
        self.rows, self.tracks = [], set()
        self.last_received = -1

    def add(self, observation):
        if (observation.source_id, observation.run_id, observation.capture_epoch) != (self.source_id, self.run_id, self.epoch):
            raise ValueError("Source/run/epoch changed; discard old window and restart")
        t = observation.timestamp_ms
        if t <= self.last_received:
            raise ValueError("Non-monotonic or duplicate frame time")
        self.last_received = t
        if not self.start <= t < self.end:
            return False
        if self.rows and t < self.rows[-1]["timestamp_ms"] + SAMPLE_MS:
            return False
        record = observation.measurement
        if (record.timestamp_ms, record.frame_index) != (t, observation.frame_index):
            raise ValueError("Measurement/observation frame mismatch")
        if record.head_pose_calibrated or observation.calibration_status.get("profile_applied") or observation.calibration_status.get("eye_baselines"):
            raise ValueError("Schema v1 requires camera-frame angles and uncalibrated eyes; no cross-person profile")
        row = asdict(record)
        row["matched"] = observation.association_status == "matched" and observation.track_id is not None and not record.error
        if row["matched"]: self.tracks.add(observation.track_id)
        self.rows.append(row)
        return True

    def finish(self):
        rows = self.rows
        features = {name: None for name in FEATURES}
        coverage = {name: 0. for name in QUALITY_FEATURES}
        samples = {c: [] for c in CHANNELS}
        for i, row in enumerate(rows):
            t = row["timestamp_ms"]
            # Support is bounded by next observed sample, nominal period, and window end.
            stop = min(t + SAMPLE_MS, self.end, rows[i+1]["timestamp_ms"] if i+1 < len(rows) else self.end)
            duration = max(0, stop-t) / WINDOW_MS
            good = row["matched"] and row["face_detected"]
            flags = {"face": good, "head": good and row["head_pose_available"] and not row["head_pose_gimbal_lock"]}
            for side in ("left", "right"):
                for kind in ("ear", "iris"):
                    flags[f"{side}_{kind}"] = good and row[f"{side}_{kind}_available"]
            for flag in flags:
                if flags[flag]: coverage[flag+"_coverage"] += duration
            for c in CHANNELS:
                flag = "head" if c in CHANNELS[:3] else c if c.endswith("ear") else c.rsplit("_", 1)[0]
                if flags[flag] and valid_number(row[c]): samples[c].append((t, float(row[c])))
        for c, values in samples.items():
            if not values: continue
            v = np.array([v for _, v in values])
            if c in CHANNELS[:3]:
                mean = math.degrees(math.atan2(float(np.sin(np.deg2rad(v)).mean()), float(np.cos(np.deg2rad(v)).mean())))
                residual = (v-mean+180) % 360-180
                features[c+"_mean"], features[c+"_std"] = mean, float(np.sqrt(np.mean(residual**2)))
            else:
                features[c+"_mean"], features[c+"_std"] = float(v.mean()), float(v.std())
            speeds = []
            for (t0, v0), (t1, v1) in zip(values, values[1:]):
                if 0 < t1-t0 <= MAX_GAP_MS:
                    delta = (v1-v0+180) % 360-180 if c in CHANNELS[:3] else v1-v0
                    speeds.append(abs(delta) * 1000 / (t1-t0))
            features[c+"_speed"] = float(np.mean(speeds)) if speeds else None
        features.update({k: min(1., v) for k, v in coverage.items()})
        status = ("TRACK_CHANGED" if len(self.tracks) > 1 else "NO_FACE" if not coverage["face_coverage"] else
                  "OK" if coverage["face_coverage"] >= .5 and len(rows) >= 5 and sum(v is not None for k,v in features.items() if k in HEAD_FEATURES+EYE_FEATURES) >= 6
                  else "INSUFFICIENT_DATA")
        return FeatureWindow(self.source_id, self.run_id, next(iter(self.tracks)) if len(self.tracks) == 1 else None,
                             self.epoch, self.window_id, self.start, self.end, self.preprocessing_version,
                             features, status, len(rows))
