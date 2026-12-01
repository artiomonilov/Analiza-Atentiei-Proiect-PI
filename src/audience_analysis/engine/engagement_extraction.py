"""P2 extraction from already captured frames; identical offline/future live path."""
from pathlib import Path

from .engagement_features import FeatureWindowBuilder, SAMPLE_MS, runtime_preprocessing
from .facial import FacialAnalysisSession, GeometryConfig
from ..contracts import FramePacket
from ..temporal_analysis import TemporalConfig
from ..video.preprocessing import FaceDetector
from ..video.tracking import FaceTracker


class P2FeatureStream:
    """A 10s, uncalibrated stream. Does not open sources or run an ML predictor.

    A new stream is required per source/run/epoch/window. MediaPipe is reset for
    every window, so tracking state never crosses people or training clips.
    """
    def __init__(self, source, run_id, model_path, preprocessing_version, *, start_ms=0,
                 capture_epoch=0, window_id="W0", detector_factory=FaceDetector,
                 session_factory=FacialAnalysisSession):
        self.source, self.run_id, self.epoch = source, run_id, capture_epoch
        if preprocessing_version != runtime_preprocessing(model_path)[0]:
            raise ValueError("Runtime P2 code, model assets or native libraries differ from preprocessing version")
        self.builder = FeatureWindowBuilder(source.source_id, run_id, preprocessing_version,
                                            start_ms=start_ms, capture_epoch=capture_epoch, window_id=window_id)
        self.detector = detector_factory()
        self.tracker = FaceTracker(max_missed_s=1.5)
        self.geometry = session_factory(source, run_id, GeometryConfig(
            Path(model_path), "Dengagement", data_kind="authorized",
            temporal=TemporalConfig(windows_s=(10,), max_gap_ms=1500)))
        self.last = None
        self.closed = False

    def add(self, packet):
        if self.closed or (packet.source_id, packet.run_id, packet.capture_epoch) != (self.source.source_id, self.run_id, self.epoch):
            raise ValueError("Closed/stale source/run/epoch")
        timestamp = round(packet.media_time_s * 1000)
        if self.last is not None and timestamp <= self.last:
            raise ValueError("Frame timestamps must increase")
        if not self.builder.start <= timestamp < self.builder.end or (self.last is not None and timestamp < self.last+SAMPLE_MS):
            return False
        self.last = timestamp
        detection = self.detector.detect(packet.image)
        boxes = detection.boxes
        if len(boxes) > 8:
            boxes = tuple(sorted(boxes, key=lambda b: b[2]*b[3], reverse=True)[:8])
        tracks, _ = self.tracker.update(boxes, packet.media_time_s)
        if not boxes: self.tracker.reset()
        prepared = FramePacket(packet.source_id, packet.run_id, packet.frame_id, packet.media_time_s,
                               packet.image, boxes, tracks, packet.timestamp_source, packet.capture_epoch)
        return self.builder.add(self.geometry.process(prepared))

    def close(self):
        if not self.closed:
            self.geometry.close()
            self.closed = True

    def finish(self):
        return self.builder.finish()
