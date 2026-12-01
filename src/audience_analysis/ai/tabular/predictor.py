"""Trusted local offline inference and a blocked P2 adapter. No video, queue or UI."""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from .dataset import sha256
from .schema import CLASSES, SCHEMA_ID, VARIANTS, feature_schema, normalize


def inspect_package(directory):
    """Read/verify JSON and checksums WITHOUT deserializing executable joblib data."""
    directory = Path(directory)
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if (directory / "manifest.sha256").read_text().strip() != sha256(directory / "manifest.json"):
        raise ValueError("Manifest checksum mismatch")
    if (manifest.get("format") != "audience-tabular-package" or manifest.get("format_version") != 1
            or manifest.get("schema_id") != SCHEMA_ID or manifest.get("classes") != CLASSES
            or manifest.get("class_order") != [0, 1]
            or manifest.get("features") not in [list(v) for v in VARIANTS.values()]
            or manifest.get("feature_schema") != feature_schema(manifest.get("features", []))
            or manifest.get("selected_payload") != "selected.joblib"
            or "selected.joblib" not in manifest.get("hashes_sha256", {})
            or manifest.get("p2_compatible") is not False or manifest.get("validated_for_attention") is not False):
        raise ValueError("Incompatible tabular manifest")
    for name, expected in manifest["hashes_sha256"].items():
        path = (directory / name).resolve()
        if not path.is_relative_to(directory.resolve()) or sha256(path) != expected:
            raise ValueError(f"Package file integrity failure: {name}")
    return manifest


class TabularPredictor:
    """Not a Predictor[PreparedSequence]: outputs two dataset classes, never levels 0–3.

    trusted_local is an explicit operator assertion about provenance. Hashes detect
    corruption; they do not make an unknown pickle safe or authenticate its author.
    """
    def __init__(self, directory, *, trusted_local=False):
        self.manifest, self.pipeline, self.reason = None, None, None
        try:
            self.manifest = inspect_package(directory)
            if not trusted_local:
                raise ValueError("Explicit trusted_local=True required for locally generated joblib; never trust unknown packages")
            from importlib.metadata import version
            for library in ["scikit-learn", "numpy", "pandas", "scipy", "joblib"]:
                if version(library) != self.manifest["libraries"][library]:
                    raise ValueError(f"Library version mismatch: {library}")
            self.pipeline = joblib.load(Path(directory) / "selected.joblib")
            if list(self.pipeline.classes_) != [0, 1] or list(self.pipeline.feature_names_in_) != self.manifest["features"]:
                self.pipeline = None
                raise ValueError("Serialized estimator schema/class mismatch")
        except (OSError, ValueError, KeyError, TypeError, ImportError, RuntimeError, EOFError) as error:
            self.reason = str(error)
            self.pipeline = None

    def _output(self, status, reason=None, context=None):
        return {"status": status, "reason": reason, "label": None,
                "p_dataset_attentive": None, "p_dataset_inattentive": None,
                "model_version": self.manifest.get("model_version") if self.manifest else None,
                "schema_id": SCHEMA_ID, "input_schema": self.manifest.get("feature_schema") if self.manifest else None,
                "calibration": self.manifest.get("calibration") if self.manifest else None,
                "validated_for_attention": False, "context": context}

    def predict(self, rows, *, schema_id=None):
        frame = rows if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows)
        if self.pipeline is None:
            return [self._output("MODEL_UNAVAILABLE", self.reason) for _ in range(len(frame))]
        if schema_id != SCHEMA_ID:
            return [self._output("INCOMPATIBLE_INPUT", "Explicit Mendeley V3 raw schema provenance required") for _ in range(len(frame))]
        try:
            x = normalize(frame, self.manifest["features"], exact=True)
            if x.empty:
                return []
            with threadpool_limits(limits=1):
                p = self.pipeline.predict_proba(x)
            if p.shape != (len(x), 2) or not np.isfinite(p).all() or (p < 0).any() or (p > 1).any() or not np.allclose(p.sum(axis=1), 1):
                raise ValueError("Invalid estimator probabilities")
        except (ValueError, TypeError) as error:
            return [self._output("INCOMPATIBLE_INPUT", str(error)) for _ in range(len(frame))]
        return [{**self._output("OK"), "label": int(row.argmax()), "p_dataset_attentive": float(row[0]),
                 "p_dataset_inattentive": float(row[1])} for row in p]

    def predict_p2(self, observation):
        """Preserve same-frame context; never rename degrees/iris values into V3 units.

        Accept a FacialFeatureResult.to_dict() payload or exported measurements row.
        The gate remains closed even for D: paired detector agreement is unverified.
        """
        payload = observation.to_dict() if hasattr(observation, "to_dict") else dict(observation)
        measurement = payload.get("measurement", payload)
        context = {k: payload.get(k) for k in ("source_id", "run_id", "frame_index", "timestamp_ms", "track_id", "capture_epoch")}
        if any(context[k] is None for k in ("source_id", "run_id", "frame_index", "timestamp_ms", "capture_epoch")):
            return self._output("INCOMPATIBLE_INPUT", "Missing source/run/frame/time/epoch association", context)
        if any(measurement.get(k) != context[k] for k in ("frame_index", "timestamp_ms")):
            return self._output("INCOMPATIBLE_INPUT", "Measurement and observation refer to different frames", context)
        detected = measurement.get("face_detected")
        if detected is False or (isinstance(detected, str) and detected.strip().lower() in {"false", "0"}):
            return self._output("NO_FACE", "No tabular attention-label probability inferred from missing face", context)
        if payload.get("association_status") != "matched" or context["track_id"] is None:
            return self._output("INCOMPATIBLE_INPUT", "Missing unique matched facial track", context)
        return self._output("INCOMPATIBLE_INPUT",
                            "P2 geometry is not V3: pose units/axes unverified, eye-local iris differs from pupil pixels, features absent; adapter not validated", context)
