"""Teste locale cu observații artificiale. Nicio cameră, rețea sau inferență."""
import json
from types import SimpleNamespace

import pytest
from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QFileDialog, QMessageBox

from audience_analysis.ai.visual_orientation import (
    OrientationConfig, OrientationObservation, VisualOrientationEstimator,
)
from audience_analysis.contracts import SourceStatusEvent, Status
from audience_analysis.ui.main_window import MainWindow
from audience_analysis.ui.studio import read_sources


def sample(i, *, valid=True, yaw=0, track=8, epoch=0, target=True):
    return OrientationObservation("S01", "run1", i, 100*i, track, epoch,
                                  yaw, 0, (.5, .5), (.5, .5), valid, target)


def make_estimator(**params):
    engine = VisualOrientationEstimator(OrientationConfig(guided_calibration=True, **params))
    engine.request_calibration()
    return engine


def test_recovery_without_click_after_motion():
    estimator = make_estimator()
    results = [estimator.update(sample(i, yaw=16 if i == 10 else 0)) for i in range(32)]
    assert results[20].calibration_status == "COLLECTING"
    assert results[-1].calibration_status == "READY"
    assert results[-1].reference.start_ms == 1100
    assert results[-1].visual_orientation_score is None
    assert not estimator.history


def test_blink_and_missing_frame():
    estimator = make_estimator()
    for i in range(23):
        r = estimator.update(sample(i, valid=i != 10))
    assert r.calibration_status == "READY"
    r2 = estimator.update(sample(23, valid=False, track=None))
    assert r.reference == r2.reference
    assert estimator.update(sample(24)).reference == r.reference


def test_score_needs_fresh_data():
    estimator = make_estimator()
    data = [estimator.update(sample(i)) for i in range(82)]
    assert data[20].calibration_status == "READY"
    assert data[80].visual_orientation_score is None
    assert data[81].visual_orientation_score == pytest.approx(100)
    assert data[81].valid_seconds == 6


@pytest.mark.parametrize("change", [{"track": 9}, {"epoch": 1}, {"target": False}])
def test_new_target_or_capture_never_inherits_reference(change):
    estimator = make_estimator()
    for i in range(21):
        estimator.update(sample(i))
    assert estimator.reference
    result = estimator.update(sample(21, **change))
    assert result.reference is None and result.calibration_status == "INVALIDATED"


def test_timeout():
    estimator = make_estimator(calibration_timeout_seconds=3)
    for i in range(31):
        result = estimator.update(sample(i, yaw=20 * (i % 2)))
    assert result.calibration_status == "REJECTED"
    assert result.reference is None


def test_old_protocol_is_strict():
    estimator = VisualOrientationEstimator()
    estimator.request_calibration()
    for i in range(21):
        result = estimator.update(sample(i, yaw=25 if i == 5 else 0))
    assert result.calibration_status == "REJECTED"


def test_batch_validation(tmp_path):
    path = tmp_path / "batch.json"
    row = {"id": "S01", "kind": "camera", "location": "0"}
    path.write_text(json.dumps([row]))
    assert read_sources(path, {})[0].location == "0"
    with pytest.raises(ValueError):
        read_sources(path, {"s01": None})
    for rows in ([row]*5, [row, row], [dict(row, kind="network", location="rtsp://abc:xyz@example.com/video")]):
        path.write_text(json.dumps(rows))
        with pytest.raises(ValueError):
            read_sources(path, {})


class Stub(QObject):
    result_ready = Signal(object)
    status_changed = Signal(object)
    shutdown_finished = Signal()
    is_shutdown = True

    def __init__(self):
        super().__init__()
        self.sources = {}

    def add_source(self, source):
        self.sources[source.source_id] = source

    def start_source(self, key):
        self.status_changed.emit(SourceStatusEvent("event", key, "run1", Status.STARTED, "ok"))

    def take_latest_preview(self, key):
        return None


def test_batch_and_compact(qtbot, tmp_path, monkeypatch):
    path = tmp_path / "batch.json"
    rows = [dict(id="S01", kind="camera", location="0"),
            dict(id="S02", kind="network", location="rtsp://example.invalid/video")]
    path.write_text(json.dumps(rows))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a: (str(path), ""))
    monkeypatch.setattr(QMessageBox, "exec", lambda *a: QMessageBox.StandardButton.Yes)
    calls = []

    def configure(source, model, profile, *, auto_start):
        calls.append((source.source_id, profile, auto_start))

    configure.supports_guided = True
    view = MainWindow(Stub(), mode="real", configure_source=configure)
    qtbot.addWidget(view)
    view.show()
    view.import_list()
    assert calls == [("S01", None, True), ("S02", None, False)]
    assert len(view.cards) == len(view.engine.sources) == 2
    card = view.cards["S01"]
    engine = make_estimator()
    for i in range(82):
        r = engine.update(sample(i))
    card.latest = SimpleNamespace(visual_orientation=r, association_status="matched", run_id="run1")
    card.last_frame = 81
    view.pin.setChecked(True)
    view.showMinimized()
    qtbot.waitUntil(view.compact.isVisible, timeout=2000)
    assert view.compact.rows[0][2].text() == "100 / 100"
    assert view.compact.rows[1][2].text() == "—"
    view.engine.status_changed.emit(SourceStatusEvent("evt", "S01", "run1", Status.STOPPED, "stop"))
    view.update_guides()
    assert view.compact.rows[0][2].text() == "—"
    view.compact.restore.click()
    assert not view.compact.isVisible()
    view.close()


@pytest.mark.parametrize("delay,boxes,enabled,same", [
    (.30, [(1, 2, 80, 80)], True, True),
    (.30, [(1, 2, 80, 80)], False, False),
    (.60, [(1, 2, 80, 80)], True, False),
    (.30, [(25, 1, 80, 80)], True, False),
    (.30, [(1, 2, 80, 80), (160, 2, 80, 80)], True, False),
])
def test_tracking_across_a_missed_frame(delay, boxes, enabled, same):
    from audience_analysis.video.tracking import FaceTracker
    tracker = FaceTracker()
    first, _ = tracker.update_detection([(0, 0, 80, 80)], 0, no_face=False, allow_brief_gap=enabled)
    ids, cancel = tracker.update_detection([], .1, no_face=True, allow_brief_gap=enabled)
    assert not ids and first[0] in cancel
    ids, _ = tracker.update_detection(boxes, delay, no_face=False, allow_brief_gap=enabled)
    assert (first[0] in ids) == same


def test_quick_preset():
    from pathlib import Path
    path = Path(__file__).resolve().parents[2] / "configs" / "orientation_quick.json"
    estimator = VisualOrientationEstimator(OrientationConfig(**json.loads(path.read_text())))
    estimator.request_calibration()
    data = [estimator.update(sample(i)) for i in range(45)]
    assert data[13].calibration_status == "READY"
    assert data[43].visual_orientation_score is None
    assert data[44].visual_orientation_score == 100
