"""Flux UI/P2/export cu landmarks sintetice, fără ponderi P1 de angajament."""
from dataclasses import replace
import csv
import json
from pathlib import Path
import runpy
from types import SimpleNamespace as NS

import numpy as np
import pytest
from PySide6.QtCore import Qt

from audience_analysis.ai.visual_orientation import OrientationConfig, OrientationObservation, VisualOrientationEstimator
from audience_analysis.config import SequenceConfig
from audience_analysis.contracts import FramePacket, SourceConfig, Status
from audience_analysis.dashboard_data import DashboardSession
from audience_analysis.engine.controller import EngineController
from audience_analysis.engine.facial import FacialAnalysisSession, GeometryConfig
from audience_analysis.ui.main_window import MainWindow


def settings():
    return OrientationConfig(window_seconds=2, min_valid_seconds=.5, min_coverage=.5, min_samples=4,
                             max_gap_ms=300, calibration_seconds=.5, calibration_min_samples=6,
                             calibration_timeout_seconds=3)


@pytest.fixture
def helpers():
    root = Path(__file__).parents[1]
    return NS(**runpy.run_path(str(root / "engine/test_facial_integration.py")),
              face_fixture=runpy.run_path(str(root / "terminal/test_eye_features.py"))["face_fixture"])


def test_desktop_calibrate_score_export_dashboard_replay_and_restart(qtbot, tmp_path, helpers, monkeypatch):
    import cv2
    path = helpers.video_file(tmp_path / "synthetic-orientation.avi", frames=40)
    model = tmp_path / "mock.task"; model.touch()
    state = NS(initialized=0, closed=0, calls=[])
    faces = [helpers.face_fixture()] * 16 + [helpers.face_fixture(dx=10)] * 24
    marker = helpers.fake_landmarker(state, faces)
    output = tmp_path / "runs"
    config = GeometryConfig(model, "D01", output_dir=output, orientation_config=settings(), data_kind="synthetic")
    original_capture, opened = cv2.VideoCapture, []
    monkeypatch.setattr(cv2, "VideoCapture", lambda *a, **kw: (opened.append(a), original_capture(*a, **kw))[1])
    engine = EngineController(SequenceConfig(), helpers.unavailable, demo=False, realtime=True,
                              detector_factory=helpers.FullFrameDetector,
                              geometry_factory=lambda s, r: FacialAnalysisSession(s, r, config, landmarker_factory=marker))
    ui = MainWindow(engine, mode="real", output_root=output)
    qtbot.addWidget(ui); ui.show(); ui.input_source.setText(str(path))
    completed = []; engine.run_finished.connect(completed.append)
    try:
        ui.start_source(); run = ui.current_run
        assert run and ui.orientation_calibrate_button.isEnabled()
        qtbot.mouseClick(ui.orientation_calibrate_button, Qt.MouseButton.LeftButton)
        assert "Cerere trimisă" in ui.message_label.text()
        qtbot.waitUntil(lambda: ui.cards["S01"].latest is not None and
                        ui.cards["S01"].latest.visual_orientation.visual_orientation_score is not None, timeout=7000)
        card = ui.cards["S01"]
        qtbot.waitUntil(lambda: " / 100" in card.orientation_label.text(), timeout=2000)
        assert "Orientare vizuală" in card.orientation_label.text()
        assert "poziția de referință" in card.orientation_explanation.text()
        assert "Atenția la curs rămâne necunoscută" in card.orientation_explanation.text()
        qtbot.waitUntil(lambda: card.current_run is None and len(completed) == 1, timeout=7000)
        directory = ui.completed_directory()
        result = card.latest.visual_orientation
        assert result.visual_orientation_score == pytest.approx(80)
        assert "—" in card.orientation_label.text()  # EOF nu afișează un scor live.
        assert result.head_alignment == 1 and result.eye_alignment == pytest.approx(.5)
        assert result.coverage == 1 and not result.validated_for_attention
        card.begin_orientation_calibration()
        card.show_orientation(result)
        assert "—" in card.orientation_label.text()  # rezultat vechi încă în tranzit
        card.orientation_pending = False; card.show_orientation(result)
        assert card.orientation_trend.points and card.orientation_trend.points[-1][1] == pytest.approx(80)
        assert "MODEL_UNAVAILABLE" in ui.model_label.text()
        assert len(opened) == 1 and state.initialized == state.closed == 1 and len(state.calls) == 40
        rows = list(csv.DictReader((directory / "visual_orientation.csv").open(encoding="utf-8")))
        jsonl = [json.loads(line) for line in (directory / "visual_orientation.jsonl").read_text(encoding="utf-8").splitlines()]
        meta = json.loads((directory / "visual_orientation.json").read_text(encoding="utf-8"))
        assert len(rows) == len(jsonl) == meta["frames"] == 40
        assert all(r["validated_for_attention"] == "False" for r in rows)
        assert rows[0]["visual_orientation_score"] == "" and rows[-1]["visual_orientation_score"] != ""
        assert meta["validated_for_attention"] is False and meta["latest"]["reference_id"]
        geometry = list(csv.DictReader((directory / "measurements.csv").open(encoding="utf-8")))
        assert len(DashboardSession.from_csv(directory / "measurements.csv", "D01").rows) == 40
        assert "visual_orientation_score" not in geometry[0]  # compatibilitate cu exportul existent
        # Replay exact al streamului înregistrat, inclusiv momentul calibrării.
        replay = VisualOrientationEstimator(settings()); replay.request_calibration()
        for row, expected in zip(geometry, jsonl):
            def value(key): return float(row[key]) if row[key] else None
            observation = OrientationObservation(row["source_id"], row["run_id"], int(row["frame_index"]), int(row["timestamp_ms"]),
                int(row["track_id"]) if row["track_id"] else None, int(row["capture_epoch"]), value("yaw"), value("pitch"),
                (value("left_iris_x"), value("left_iris_y")), (value("right_iris_x"), value("right_iris_y")),
                row["association_status"] == "matched" and row["head_pose_available"] == "True"
                and row["left_iris_available"] == row["right_iris_available"] == "True")
            assert json.loads(json.dumps(replay.update(observation).to_dict())) == expected
        copied = ui.export_geometry_to(tmp_path / "copy")
        assert (copied / "visual_orientation.jsonl").read_bytes() == (directory / "visual_orientation.jsonl").read_bytes()
        assert ui.open_dashboard() is not None and len(opened) == 1
        ui.start_source(); new_run = ui.current_run
        assert new_run != run and not engine.calibrate_visual_orientation("S01", run)
        qtbot.waitUntil(lambda: card.latest is not None and card.latest.run_id == new_run, timeout=7000)
        assert card.latest.visual_orientation.visual_orientation_score is None
        assert card.latest.visual_orientation.calibration_status == "UNCALIBRATED"
        ui.stop_source()
        assert "—" in card.orientation_label.text()
        assert not engine.calibrate_visual_orientation("S01", new_run)
        qtbot.waitUntil(lambda: len(completed) == 2, timeout=7000)
        ui.close(); qtbot.waitUntil(lambda: engine.is_shutdown and not ui.isVisible(), timeout=7000)
    finally:
        engine.shutdown(); qtbot.waitUntil(lambda: engine.is_shutdown, timeout=7000)


def test_session_isolation_track_loss_and_blinks_are_not_zero_penalties(tmp_path, helpers):
    model = tmp_path / "mock.task"; model.touch()
    state = NS(initialized=0, closed=0, calls=[])
    marker = helpers.fake_landmarker(state, [helpers.face_fixture()] * 40)
    from audience_analysis.temporal_analysis import BlinkThresholds, TemporalConfig
    temporal = TemporalConfig(left_blink=BlinkThresholds(.15, .2), right_blink=BlinkThresholds(.15, .2))
    config = GeometryConfig(model, "D01", temporal=temporal, orientation_config=settings(), orientation_auto_calibrate=True)
    # Două sesiuni independente pe aceiași timpi/cadru, fără partajarea referinței.
    a = FacialAnalysisSession(SourceConfig("S01", "Anonim", "camera", "0"), "runA", config, landmarker_factory=marker)
    b = FacialAnalysisSession(SourceConfig("S02", "Anonim", "camera", "1"), "runB", replace(config, orientation_auto_calibrate=False), landmarker_factory=marker)
    try:
        image = np.zeros((400, 800, 3), np.uint8)
        for index in range(32):
            packet_a = FramePacket("S01", "runA", index, index / 10, image, ((0, 0, 800, 400),), (1,))
            first = a.process(packet_a)
            second = b.process(replace(packet_a, source_id="S02", run_id="runB"))
        assert first.visual_orientation.visual_orientation_score == 100
        assert second.visual_orientation.visual_orientation_score is None
        # Geometrie nouă după track schimbat nu primește vechea referință.
        changed = a.process(FramePacket("S01", "runA", 32, 3.2, image, ((0, 0, 800, 400),), (2,)))
        assert changed.visual_orientation.visual_orientation_score is None
        assert changed.visual_orientation.calibration_status == "INVALIDATED"
    finally:
        a.close(); b.close()
    assert state.initialized == state.closed == 2


def test_closed_iris_and_loaded_geometry_neutral_do_not_invalidate_score_reference(tmp_path, helpers):
    from audience_analysis.calibration import CalibrationManager
    model = tmp_path / "mock.task"; model.touch()
    manager = CalibrationManager(["C01"]); manager.pose.calibrate(np.eye(4))
    state = NS(initialized=0, closed=0, calls=[])
    faces = [helpers.face_fixture()] * 31 + [None, helpers.face_fixture(lid_height=0), helpers.face_fixture()]
    marker = helpers.fake_landmarker(state, faces)
    cfg = GeometryConfig(model, "D01", calibration=manager.to_dict(), orientation_config=settings(), orientation_auto_calibrate=True)
    session = FacialAnalysisSession(SourceConfig("S01", "Anonim", "camera", "0"), "runA", cfg, landmarker_factory=marker)
    try:
        image = np.zeros((400, 800, 3), np.uint8)
        outputs = []
        for index in range(34):
            outputs.append(session.process(FramePacket("S01", "runA", index, index / 10, image, ((0, 0, 800, 400),), (1,))))
        for item in outputs[30:]:
            assert item.visual_orientation.visual_orientation_score == pytest.approx(100)
            assert item.visual_orientation.calibration_status == "READY"
        assert outputs[31].visual_orientation.coverage < 1 and outputs[32].visual_orientation.coverage < 1
    finally: session.close()


def test_validation_cannot_calibrate_and_dto_refuses_other_frame(tmp_path, helpers):
    model = tmp_path / "mock.task"; model.touch()
    with pytest.raises(ValueError, match="validare"):
        GeometryConfig(model, "V01", role="validation", frozen_plan={"placeholder": 1}, orientation_auto_calibrate=True)
    from audience_analysis.facial_features import FacialFeatureResult
    from audience_analysis.eye_features import EyeFeaturesEstimator
    from audience_analysis.head_pose import HeadPoseEstimator
    from audience_analysis.video_processor import measurement
    from audience_analysis.temporal_analysis import TemporalAnalyzer
    record = measurement(0, 0, False, HeadPoseEstimator().estimate(None), EyeFeaturesEstimator().estimate(None, (1, 1)), "synthetic", 1)
    result = VisualOrientationEstimator().update(OrientationObservation("S02", "runA", 0, 0, None, 0, None, None, None, None, False))
    with pytest.raises(ValueError, match="aceluiași"):
        FacialFeatureResult("S01", "runA", 0, 0, None, 0, record, TemporalAnalyzer().update(record), {}, "no_face", visual_orientation=result)


def test_ui_eof_during_calibration_keeps_na_components_and_coverage(qtbot, tmp_path):
    from audience_analysis.contracts import SourceStatusEvent
    from audience_analysis.facial_features import AnalyzedPreview
    helper = runpy.run_path(str(Path(__file__).parents[1] / "ui/test_real_integration.py"))
    engine = helper["StubEngine"]()
    ui = MainWindow(engine, mode="real")
    qtbot.addWidget(ui)
    path = tmp_path / "synthetic-placeholder.avi"; path.touch(); ui.input_source.setText(str(path))
    ui.start_source(); card = ui.card
    packet, feature = helper["geometry"](card)
    estimator = VisualOrientationEstimator(); estimator.request_calibration()
    orientation = estimator.update(OrientationObservation("S01", card.current_run, 0, 0, 1, 0, 0., 0., (.5, .5), (.5, .5), True))
    feature = replace(feature, visual_orientation=orientation)
    engine.bundles["S01"] = AnalyzedPreview(packet, feature)
    ui.on_geometry(feature)
    ui.message_label.setText("Menține poziția")
    ui.on_status(SourceStatusEvent("end", "S01", card.current_run, Status.END_OF_SOURCE, "EOF"))
    assert "—" in card.orientation_label.text()
    assert "Acoperire: 0.0%" in card.orientation_details.text() and "Rulare încheiată" in card.orientation_details.text()
    assert not ui.message_label.text() and not ui.orientation_calibrate_button.isEnabled()
    ui.close(); qtbot.waitUntil(lambda: engine.is_shutdown)
