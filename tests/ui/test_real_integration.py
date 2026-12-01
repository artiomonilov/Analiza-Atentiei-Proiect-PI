"""Qt offscreen; geometrie sintetică declarată, fără ponderi sau rețea."""
from dataclasses import replace
import csv
from pathlib import Path
import runpy
from types import SimpleNamespace as NS

import numpy as np
import pytest
from PySide6.QtCore import QObject, Signal

from audience_analysis.contracts import FramePacket, PredictionResult, SourceConfig, SourceStatusEvent, Status
from audience_analysis.facial_features import AnalyzedPreview, FaceOverlay, FacialFeatureResult
from audience_analysis.head_pose import HeadPoseEstimator
from audience_analysis.eye_features import EyeFeaturesEstimator
from audience_analysis.temporal_analysis import BlinkEvent, BlinkThresholds, TemporalAnalyzer, TemporalConfig
from audience_analysis.ui.main_window import MainWindow
from audience_analysis.video_processor import measurement


class StubEngine(QObject):
    result_ready, status_changed, geometry_ready = Signal(object), Signal(object), Signal(object)
    model_status_changed, run_finished, shutdown_finished = Signal(object), Signal(object), Signal()

    def __init__(self):
        super().__init__()
        self.sources, self.runs, self.bundles = {}, {}, {}
        self.is_shutdown = False
        self.starts = 0

    def add_source(self, source):
        if self.sources.get(source.source_id) == source: raise ValueError("duplicate")
        self.sources[source.source_id] = source

    def start_source(self, source_id):
        self.starts += 1
        run = f"run{self.starts}"
        self.runs[source_id] = run
        self.status_changed.emit(SourceStatusEvent(f"event{self.starts}", source_id, run, Status.STARTED, "Pornit"))
        return run

    def stop_source(self, source_id):
        run = self.runs.pop(source_id, None)
        self.bundles.pop(source_id, None)
        if run: self.status_changed.emit(SourceStatusEvent("stop", source_id, run, Status.STOPPED, "Oprit"))

    def remove_source(self, source_id):
        self.stop_source(source_id); self.sources.pop(source_id)

    def take_latest_analysis_preview(self, source_id): return self.bundles.pop(source_id, None)
    def take_latest_features(self, source_id): return None
    def take_latest_preview(self, source_id): return None

    def shutdown(self):
        for source_id in list(self.runs): self.stop_source(source_id)
        self.is_shutdown = True; self.shutdown_finished.emit()


@pytest.fixture
def window(qtbot, tmp_path):
    engine = StubEngine()
    ui = MainWindow(engine, mode="real", output_root=tmp_path / "runs")
    qtbot.addWidget(ui); ui.show()
    source_path = tmp_path / "synthetic-placeholder.avi"; source_path.touch()
    ui.input_source.setText(str(source_path))
    yield ui
    ui.close()
    qtbot.waitUntil(lambda: engine.is_shutdown)


def start(ui, source="S01"):
    ui.input_participant_id.setText(source); ui.start_source()
    assert ui.cards[source].current_run
    return ui.cards[source]


def geometry(card, *, frame=0, face=True):
    fixture = runpy.run_path(str(Path(__file__).parents[1] / "terminal/test_eye_features.py"))["face_fixture"]
    pose = HeadPoseEstimator().estimate(np.eye(4) if face else None)
    eyes = EyeFeaturesEstimator().estimate(fixture() if face else None, (800, 400))
    record = measurement(frame * 100, frame, face, pose, eyes, "synthetic", 12.5)
    if face: record = replace(record, yaw=10.0, pitch=-20.0, roll=3.0)
    analyzer = TemporalAnalyzer(TemporalConfig(left_blink=BlinkThresholds(.2, .25), right_blink=BlinkThresholds(.2, .25)))
    temporal = analyzer.update(record)
    if face:
        windows = tuple({**w, "head": {**w["head"], "variance": [.1, .2, .3]},
                         "left_blink": {**w["left_blink"], "last_duration_ms": 100}} for w in temporal.windows)
        temporal = replace(temporal, windows=windows, new_blinks=(BlinkEvent("left", 0, 100, 100),), blink_totals={"left": 1, "right": 0})
    overlay = FaceOverlay(((.1, .1), (.9, .1), (.5, .9)), ((.3, .4), (.7, .4)), ((.3, .4), (.7, .4))) if face else None
    features = FacialFeatureResult(card.source.source_id, card.current_run, frame, frame * 100, 1 if face else None, 0,
                                   record, temporal, {"profile_applied": False, "valid_for_target": True}, "matched" if face else "no_face", overlay)
    packet = FramePacket(card.source.source_id, card.current_run, frame, frame / 10,
                         np.full((400, 800, 3), (255, 0, 0), np.uint8))
    return packet, features


def prediction(card, *, demo=False, status=Status.OK):
    return PredictionResult(card.source.source_id, card.current_run, 0, 0, .5, status,
                            {"engagement": 2} if status == Status.OK else None,
                            "test-only-synthetic-model" if status == Status.OK else None, demo, 0, 0)


def test_real_startup_has_no_sources_or_capture(window):
    assert not window.engine.sources and window.engine.starts == 0
    assert "REAL" in window.banner.text() and "SIMULARE" not in window.banner.text()
    assert window.input_source.text()  # fixture field only; never started automatically


def test_form_uses_explicit_source_fields_and_browse(window, monkeypatch):
    path = window.input_source.text()
    monkeypatch.setattr("audience_analysis.ui.main_window.QFileDialog.getOpenFileName", lambda *_args: (path, ""))
    window.browse_media()
    config = window.build_source()
    assert config == SourceConfig(source_id="S01", display_name="Sursa 1", kind="file", location=str(Path(path).resolve()))
    card = start(window)
    assert window.engine.sources["S01"] == config and card.source == config


@pytest.mark.parametrize("field,value", [("input_participant_id", "../bad"), ("input_participant_id", ""),
                                         ("input_display_name", " "), ("input_source", "missing.avi")])
def test_invalid_form_stays_responsive(window, field, value):
    getattr(window, field).setText(value); window.start_source()
    assert window.engine.starts == 0 and window.message_label.text()


def test_camera_index_validation_without_probing_devices(window):
    window.source_kind.setCurrentIndex(window.source_kind.findData("camera"))
    window.input_source.setText("0")
    assert window.build_source().kind == "camera"
    assert not window.engine.sources
    window.input_source.setText("-1"); window.start_source()
    assert window.engine.starts == 0


def test_real_predictions_and_model_unavailable_remain_separate(window):
    card = start(window)
    window.on_result(prediction(card))
    assert "REAL" in card.result_label.text() and "nivel 2" in card.result_label.text()
    assert len(window.history.records) == 1
    missing = replace(prediction(card, status=Status.MODEL_UNAVAILABLE), request_id=1)
    window.on_result(missing)
    window.engine.model_status_changed.emit({"status": "MODEL_UNAVAILABLE", "is_demo": False})
    assert "N/A" in card.result_label.text() and "MODEL_UNAVAILABLE" in window.model_label.text()
    packet, features = geometry(card)
    window.engine.bundles["S01"] = AnalyzedPreview(packet, features, 12)
    window.engine.geometry_ready.emit(features)
    assert "10.000" in card.head_label.text() and "0.300" in card.eye_label.text()
    assert "100 / N/A ms" in card.temporal_label.text() and "0.100" in card.temporal_label.text()
    assert card.current_run and "Angajament P1" in card.result_label.text()


def test_demo_never_enters_real_history(window):
    card = start(window); window.on_result(prediction(card, demo=True))
    assert not window.history.records and "incompatibil" in window.message_label.text()
    assert "REAL" in window.banner.text()


def test_no_face_clears_available_values_without_fake_zero(window):
    card = start(window)
    for frame, face in ((0, True), (1, False)):
        packet, features = geometry(card, frame=frame, face=face)
        window.engine.bundles["S01"] = AnalyzedPreview(packet, features, 12)
        window.on_geometry(features)
    assert "absentă" in card.quality_label.text()
    assert "N/A / N/A / N/A" in card.head_label.text()
    assert "EAR stâng: N/A" in card.eye_label.text() and "stâng: N/A" in card.temporal_label.text()
    assert card.features.overlay is None and not card.preview.pixmap().isNull()
    details = window.history_list.item(window.history_list.count() - 1)
    dialog = window.show_history_details(details)
    from PySide6.QtWidgets import QPlainTextEdit
    text = dialog.findChild(QPlainTextEdit).toPlainText()
    assert '"yaw": null' in text and '"source_id": "S01"' in text
    dialog.close()


def test_preview_bgr_aspect_and_strict_overlay_frame_pair(window):
    card = start(window); packet, features = geometry(card)
    assert card.set_preview(packet, features, 12)
    assert card.image.pixelColor(0, 0).blue() == 255 and card.image.pixelColor(0, 0).red() == 0
    pixmap = card.preview.pixmap()
    assert pixmap.width() / pixmap.height() == pytest.approx(2, abs=.02)
    wrong_packet = replace(packet, frame_id=1, media_time_s=.1)
    assert not card.set_preview(wrong_packet, features)
    with pytest.raises(ValueError): AnalyzedPreview(wrong_packet, features)
    before = card.image.copy()
    card.show_contour.setChecked(False); card.show_eyes.setChecked(False)
    assert card.image == before  # overlays never mutate capture image
    assert card.rendered_key == ("S01", card.current_run, 0)


def test_stop_restart_and_late_results_are_isolated(window):
    card = start(window); old_packet, old_features = geometry(card); old_result = prediction(card)
    old_run = card.current_run
    window.stop_source(); assert card.current_run is None
    window.on_geometry(old_features); window.on_result(old_result)
    assert not window.history.records and card.latest is None
    start(window); assert card.current_run != old_run
    window.on_geometry(old_features); window.on_result(old_result)
    assert card.latest is None and not card.set_preview(old_packet, old_features)


def test_four_sources_and_source_run_separation(window):
    cards = [start(window, f"S{i:02d}") for i in range(1, 5)]
    for card in cards:
        packet, features = geometry(card)
        window.engine.bundles[card.source.source_id] = AnalyzedPreview(packet, features)
        window.on_geometry(features)
    assert len(window.cards) == 4
    assert all(c.rendered_key[0] == c.source.source_id for c in cards)
    assert not cards[0].set_preview(*geometry(cards[1]))
    window.input_participant_id.setText("S05"); window.start_source()
    assert window.engine.starts == 4 and "Maximum 4" in window.message_label.text()
    window.tabs.setCurrentWidget(cards[1]); window.remove_source()
    assert "S02" not in window.cards and "S02" not in window.engine.sources


def test_history_csv_missing_and_bounded_memory(window, tmp_path):
    card = start(window); window.on_result(prediction(card))
    window.on_result(replace(prediction(card, status=Status.ERROR), request_id=1))
    output = tmp_path / "p1.csv"; window.history.export_csv(output)
    rows = list(csv.DictReader(output.open(encoding="utf-8-sig")))
    assert rows[0]["is_demo"] == "False" and rows[1]["engagement"] == ""
    assert rows[1]["track_id"] == ""
    for _ in range(510): window.log("synthetic")
    assert window.history_list.count() == 500
    from audience_analysis.ui.history import ResultHistory
    history = ResultHistory(max_records=2)
    for index in range(3): history.add(replace(prediction(card), request_id=index))
    assert len(history.records) == len(history.keys) == 2


def test_profiles_stay_with_the_selected_source(window):
    configured = []
    window.configure_source = lambda source, model, profile: configured.append((source.source_id, str(model), str(profile)))
    window.model_input.setText("model-A.task"); window.calibration_input.setText("profile-A.json")
    first = start(window, "S01"); window.stop_source()
    window.model_input.setText("model-B.task"); window.calibration_input.setText("profile-B.json")
    second = start(window, "S02"); window.stop_source()
    window.tabs.setCurrentWidget(first)
    assert window.calibration_input.text() == "profile-A.json"
    start(window, "S01")
    assert configured[-1] == ("S01", "model-A.task", "profile-A.json")
    window.tabs.setCurrentWidget(second)
    assert window.calibration_input.text() == "profile-B.json"


def test_real_runtime_validates_local_model_profile_without_capture(qtbot, tmp_path):
    import json
    from audience_analysis.desktop import create_real_engine
    from audience_analysis.calibration import CalibrationManager
    engine, configure = create_real_engine(tmp_path / "runs", tmp_path / "missing-p1")
    source = SourceConfig(source_id="S01", display_name="Anonim", kind="camera", location="0")
    try:
        with pytest.raises(ValueError, match="MediaPipe"): configure(source, tmp_path / "missing.task")
        model = tmp_path / "test-only-mock.task"; model.touch()
        invalid = tmp_path / "invalid.json"; invalid.write_text('{}')
        with pytest.raises(ValueError, match="calibrare"): configure(source, model, invalid)
        manager = CalibrationManager(["C01"]); manager.pose.calibrate(np.eye(4))
        profile = tmp_path / "profile.json"; profile.write_text(json.dumps(manager.to_dict()))
        configure(source, model, profile)
        assert not engine.sources and not engine.active and not engine.source_threads
        configure.forget("S01")
    finally:
        engine.shutdown(); qtbot.waitUntil(lambda: engine.is_shutdown)


def test_p2_from_ui_capture_export_eof_restart_dashboard_and_close(qtbot, tmp_path, monkeypatch):
    helper = runpy.run_path(str(Path(__file__).parents[1] / "engine/test_facial_integration.py"))
    face = runpy.run_path(str(Path(__file__).parents[1] / "terminal/test_eye_features.py"))["face_fixture"]
    from audience_analysis.config import SequenceConfig
    from audience_analysis.engine.controller import EngineController
    from audience_analysis.engine.facial import FacialAnalysisSession, GeometryConfig
    import cv2
    source = helper["video_file"](tmp_path / "synthetic.avi", frames=6)
    model = tmp_path / "mock.task"; model.touch()
    state = NS(initialized=0, closed=0, calls=[])
    marker = helper["fake_landmarker"](state, [face(), None])
    output = tmp_path / "runs"
    settings = GeometryConfig(model, "D01", output_dir=output, data_kind="synthetic")
    original_capture, opened = cv2.VideoCapture, []
    monkeypatch.setattr(cv2, "VideoCapture", lambda *args, **kwargs: (opened.append(args), original_capture(*args, **kwargs))[1])
    engine = EngineController(SequenceConfig(), helper["unavailable"], demo=False, realtime=True,
                              detector_factory=helper["FullFrameDetector"],
                              geometry_factory=lambda s, r: FacialAnalysisSession(s, r, settings, landmarker_factory=marker))
    ui = MainWindow(engine, mode="real", output_root=output)
    qtbot.addWidget(ui); ui.show(); ui.input_source.setText(str(source))
    outcomes = []; engine.run_finished.connect(outcomes.append)
    try:
        card = start(ui)
        qtbot.waitUntil(lambda: card.rendered_key is not None, timeout=7000)
        assert not card.preview.pixmap().isNull()
        qtbot.waitUntil(lambda: card.current_run is None and len(outcomes) == 1, timeout=7000)
        assert "EOF" in card.status_label.text() or "END_OF_SOURCE" in card.status_label.text()
        assert card.progress.value() == 100 and card.last_frame == 5
        directory = ui.completed_directory()
        assert len(list(csv.DictReader((directory / "measurements.csv").open()))) == 6
        exported = ui.export_geometry_to(tmp_path / "copied")
        assert (exported / "measurements.csv").read_bytes() == (directory / "measurements.csv").read_bytes()
        assert (exported / "blinks.csv").exists()
        dashboard = ui.open_dashboard()
        assert dashboard is not None and dashboard.sessions
        assert len(opened) == 1  # dashboard has not opened a second video capture
        first_run = card.last_run
        start(ui)
        qtbot.waitUntil(lambda: len(outcomes) == 2 and card.current_run is None, timeout=7000)
        assert card.last_run != first_run and len(opened) == 2
        assert state.initialized == state.closed == 2 and len(state.calls) == 12
        assert not any(result.levels for result in ui.history.records)
        ui.close(); qtbot.waitUntil(lambda: engine.is_shutdown and not ui.isVisible(), timeout=7000)
        from shiboken6 import isValid
        assert not isValid(dashboard) or not dashboard.isVisible()
    finally:
        engine.shutdown(); qtbot.waitUntil(lambda: engine.is_shutdown, timeout=7000)


def test_real_entrypoint_opens_without_source_or_optional_models(tmp_path, qtbot):
    import os, subprocess, sys
    script = r'''
import importlib.abc, sys
class NoModels(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'cv2', 'mediapipe', 'torch', 'torchvision'}:
            raise AssertionError('Model/capture import before Start: '+fullname)
sys.meta_path.insert(0, NoModels())
from PySide6.QtCore import QTimer
import audience_analysis.ui.main_window as ui
Original = ui.MainWindow
destroyed = []
class AutoClose(Original):
    def __init__(self, engine, **kwargs):
        super().__init__(engine, **kwargs)
        assert not engine.sources and not engine.active and not engine.source_threads
        engine.destroyed.connect(lambda: destroyed.append('engine'))
        self.destroyed.connect(lambda: destroyed.append('window'))
        QTimer.singleShot(200, self.close)
ui.MainWindow = AutoClose
from audience_analysis.__main__ import main
assert main() == 0
assert set(destroyed) == {'engine', 'window'}
print('REAL UI no automatic sources: OK')
'''
    process = subprocess.Popen([sys.executable, "-c", script, "--ui", "--output-dir", str(tmp_path / "runs")],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                               env=dict(os.environ, QT_QPA_PLATFORM="offscreen"))
    try:
        qtbot.waitUntil(lambda: process.poll() is not None, timeout=20000)
        stdout, stderr = process.communicate(timeout=2)
        assert process.returncode == 0, stderr
        assert "REAL UI no automatic sources: OK" in stdout
        assert "QThread: Destroyed" not in stderr
    finally:
        if process.poll() is None: process.kill(); process.communicate()
