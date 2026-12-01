"""CPU predictor for learned P2 features; never reinterprets Mendeley/P1 video input."""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from ..tabular.dataset import sha256
from ...engine.engagement_features import FeatureWindow, SCHEMA_VERSION, VARIANTS, HEAD_FEATURES, EYE_FEATURES


def inspect_package(directory):
    directory = Path(directory)
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if (sha256(directory / "manifest.json") != (directory / "manifest.sha256").read_text().strip()
            or manifest.get("format") != "p2-feature-engagement-v1"
            or manifest.get("feature_schema_version") != SCHEMA_VERSION
            or manifest.get("features") not in [list(v) for v in VARIANTS.values()]
            or manifest.get("class_order") != [0,1,2,3]
            or manifest.get("live_enabled") is not False or manifest.get("validated_for_attention") is not False
            or "model.joblib" not in manifest.get("hashes_sha256", {})):
        raise ValueError("Invalid/incompatible feature-engagement package")
    for name, digest in manifest["hashes_sha256"].items():
        path = (directory / name).resolve()
        if not path.is_relative_to(directory.resolve()) or sha256(path) != digest:
            raise ValueError("Package integrity failure")
    for a,b in [("train", "validation"), ("train", "test"), ("validation", "test")]:
        if set(manifest[a+"_participants"]) & set(manifest[b+"_participants"]):
            raise ValueError("Package participant leakage")
    return manifest


class FeatureEngagementPredictor:
    def __init__(self, directory, *, trusted_local=False, allow_software_test=False):
        self.manifest, self.pipeline, self.reason = None, None, None
        try:
            self.manifest = inspect_package(directory)
            if not trusted_local: raise ValueError("Explicit trusted local provenance required for joblib")
            if not allow_software_test and (not self.manifest["real_training"] or not self.manifest["independent_participant_evaluation"]):
                raise ValueError("No real participant-disjoint evaluation")
            from importlib.metadata import version
            for library in ["numpy", "pandas", "scikit-learn", "joblib", "scipy"]:
                if version(library) != self.manifest["libraries"][library]: raise ValueError("Library version mismatch: "+library)
            self.pipeline = joblib.load(Path(directory) / "model.joblib")
            if list(self.pipeline.classes_) != [0,1,2,3] or list(self.pipeline.feature_names_in_) != self.manifest["features"]:
                raise ValueError("Estimator input or class order mismatch")
        except (OSError, ValueError, KeyError, TypeError, ImportError, RuntimeError, EOFError) as error:
            self.pipeline, self.reason = None, str(error)

    def predict(self, window, *, live=False):
        context = {k: getattr(window, k, None) for k in ("source_id", "run_id", "track_id", "capture_epoch", "window_id", "start_ms", "end_ms")}
        result = {**context, "status": "MODEL_UNAVAILABLE", "reason": self.reason, "levels": None, "class_probabilities_daisee": None,
                  "model_version": self.manifest.get("model_version") if self.manifest else None,
                  "training_data_kind": "real_daisee" if self.manifest and self.manifest.get("real_training") else "software_fixture_or_unavailable",
                  "is_software_test": bool(self.manifest and not self.manifest.get("real_training")),
                  "feature_schema_version": SCHEMA_VERSION, "preprocessing_version": getattr(window, "preprocessing_version", None),
                  "face_coverage": getattr(window, "features", {}).get("face_coverage"), "validated_for_attention": False,
                  "interpretation": "visual_behavior_classification_according_to_daisee_engagement_labels",
                  "calibration": self.manifest.get("calibration") if self.manifest else None}
        if self.pipeline is None: return result
        if not isinstance(window, FeatureWindow) or window.preprocessing_version != self.manifest["preprocessing_version"]:
            return {**result, "status": "INCOMPATIBLE_INPUT", "reason": "P2 feature schema/preprocessing mismatch"}
        # Revalidate values in case a mutable caller has changed the dict after construction.
        try: FeatureWindow(**window.to_dict())
        except (ValueError, TypeError): return {**result, "status": "INCOMPATIBLE_INPUT", "reason": "Invalid window values"}
        available = sum(window.features[c] is not None for c in HEAD_FEATURES+EYE_FEATURES)
        if window.status != "OK" or window.track_id is None or window.sample_count < 5 or window.features["face_coverage"] < .5 or available < 6:
            return {**result, "status": window.status if window.status != "OK" else "INSUFFICIENT_DATA", "reason": "Insufficient matched same-track observations"}
        measured = [c for c in self.manifest["features"] if not c.endswith("coverage")]
        if not any(window.features[c] is not None for c in measured):
            return {**result, "status": "INSUFFICIENT_DATA", "reason": "All measurements used by the selected model are unavailable"}
        if live:
            return {**result, "status": "LIVE_DISABLED", "reason": "Offline evaluation package; live/P3 activation requires separate acceptance"}
        x = pd.DataFrame([{c: window.features[c] for c in self.manifest["features"]}], dtype=float)
        with threadpool_limits(limits=1): p = self.pipeline.predict_proba(x)[0]
        if not np.isfinite(p).all() or (p < 0).any() or not np.isclose(p.sum(),1):
            return {**result, "status": "ERROR", "reason": "Invalid model probabilities"}
        return {**result, "status": "OK", "reason": None, "levels": {"engagement": int(p.argmax())},
                "class_probabilities_daisee": {str(i): float(v) for i,v in enumerate(p)}}


class EngagementResultGate:
    """Lifecycle validation only; no worker, scheduler, Qt or UI side effects."""
    def __init__(self): self.active, self.last_end = {}, {}
    def activate(self, source_id, run_id, track_id, capture_epoch=0):
        self.active[source_id] = (run_id, track_id, capture_epoch)
        self.last_end.pop(source_id, None)
    def invalidate(self, source_id):
        self.active.pop(source_id, None); self.last_end.pop(source_id, None)
    def accept(self, result):
        source = result.get("source_id")
        if source not in self.active or self.active[source] != (result.get("run_id"), result.get("track_id"), result.get("capture_epoch")):
            return False
        end = result.get("end_ms")
        if not isinstance(end, int) or end <= self.last_end.get(source, -1): return False
        self.last_end[source] = end
        return True
