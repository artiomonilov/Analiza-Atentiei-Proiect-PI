"""Rezultat geometric per cadru, distinct de ModelOutput și de identitatea unei persoane."""
from dataclasses import asdict, dataclass
import json

from .contracts import counter, identifier
from .temporal_analysis import TemporalUpdate
from .video_processor import VideoMeasurement
from .ai.visual_orientation import OrientationResult


@dataclass(frozen=True)
class FaceOverlay:
    """Coordonate normalizate ale imaginii, numai pentru asocierea verificată."""
    outline: tuple[tuple[float, float], ...] = ()
    eyes: tuple[tuple[float, float], ...] = ()
    iris_centers: tuple[tuple[float, float], ...] = ()

    def __post_init__(self):
        import math
        for points in (self.outline, self.eyes, self.iris_centers):
            if len(points) > 500 or any(len(p) != 2 or any(not math.isfinite(v) for v in p) for p in points):
                raise ValueError("Overlay invalid")


@dataclass(frozen=True)
class FacialFeatureResult:
    source_id: str
    run_id: str
    frame_index: int
    timestamp_ms: int
    track_id: int | None
    capture_epoch: int
    measurement: VideoMeasurement
    temporal_features: TemporalUpdate
    calibration_status: dict
    association_status: str
    overlay: FaceOverlay | None = None
    visual_orientation: OrientationResult | None = None

    def __post_init__(self):
        object.__setattr__(self, "calibration_status", json.loads(json.dumps(self.calibration_status, allow_nan=False)))
        identifier(self.source_id)
        identifier(self.run_id)
        for value in (self.frame_index, self.timestamp_ms, self.capture_epoch):
            counter(value)
        if self.track_id is not None:
            counter(self.track_id)
        if (self.measurement.timestamp_ms != self.timestamp_ms or self.measurement.frame_index != self.frame_index
                or self.temporal_features.timestamp_ms != self.timestamp_ms):
            raise ValueError("Caracteristicile trebuie să aparțină aceluiași cadru și timestamp")
        if self.association_status not in {"matched", "no_face", "unmatched", "ambiguous", "processing_error", "calibration_target_lost"}:
            raise ValueError("Asociere facială invalidă")
        if self.overlay is not None and (self.association_status != "matched" or self.track_id is None):
            raise ValueError("Overlay-ul necesită o asociere verificată")
        if self.visual_orientation is not None:
            o = self.visual_orientation
            if (o.source_id, o.run_id, o.frame_index, o.timestamp_ms, o.track_id, o.capture_epoch) != (
                    self.source_id, self.run_id, self.frame_index, self.timestamp_ms, self.track_id, self.capture_epoch):
                raise ValueError("Indicele vizual trebuie să aparțină aceluiași cadru/context")
        json.dumps(asdict(self), allow_nan=False)

    @property
    def availability(self):
        return {key: value for key, value in asdict(self.measurement).items() if key.endswith("_available")}

    def to_dict(self):
        return {"schema_version": 1, "kind": "p2_facial_geometry", **asdict(self), "availability": self.availability,
                "units": {"timestamp_ms": "milliseconds", "angles": "degrees_xyz_rzryrx",
                          "ear": "dimensionless", "iris": "eye_local_normalized"},
                "interpretation": "geometry_only_not_attention_or_engagement"}


@dataclass(frozen=True)
class AnalyzedPreview:
    """Imagine și geometrie din exact același cadru; stocare latest-only în P2."""
    packet: object
    features: FacialFeatureResult
    total_frames: int | None = None

    def __post_init__(self):
        p, f = self.packet, self.features
        if (p.source_id, p.run_id, p.frame_id, p.capture_epoch, round(p.media_time_s * 1000)) != (
                f.source_id, f.run_id, f.frame_index, f.capture_epoch, f.timestamp_ms):
            raise ValueError("Preview și caracteristici din cadre diferite")
        if self.total_frames is not None and (type(self.total_frames) is not int or self.total_frames <= 0):
            raise ValueError("Număr total de cadre invalid")

    @property
    def source_id(self):
        return self.packet.source_id

    @property
    def run_id(self):
        return self.packet.run_id
