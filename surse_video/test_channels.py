"""Teste cu imagini sintetice, codecul MJPG și motorul existent, fără acces la cameră."""
from threading import Event
from time import monotonic
from types import SimpleNamespace

import cv2
import numpy as np
import pytest
from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QFileDialog

from audience_analysis.config import SequenceConfig
from audience_analysis.contracts import SourceConfig, Status
from audience_analysis.engine.controller import EngineController
from .capture import Capture, to_bgr
from .meet import Canvas
from .readers import Readers, Region, WindowFeed, WindowReader, stream_url
from .window import HubWindow

LEFT = Region(0, 0, 80, 96, 160, 96)
RIGHT = Region(80, 0, 80, 96, 160, 96)


@pytest.fixture
def clip(tmp_path):
    path = tmp_path / "test.avi"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 10, (160, 96))
    assert writer.isOpened()
    for n in range(10):
        bgr = np.zeros((96, 160, 3), dtype=np.uint8)
        bgr[:, :80, 0] = 230
        bgr[:, 80:, 2] = 225
        writer.write(bgr)
    writer.release()
    return str(path)


def test_regions_and_file(clip):
    r = Readers()
    for i, region in enumerate((LEFT, RIGHT)):
        src = SourceConfig(f"C{i}", "file", "file", clip)
        r.register(src, region)
        reader = r(src)
        try:
            frames = list(iter(reader.read, None))
            assert len(frames) == 10
            assert frames[-1][1] > frames[0][1]
            assert all(bgr.shape == (96, 80, 3) and bgr[10, 10, i*2] > 210 for _, _, bgr in frames)
        finally:
            reader.close()
    assert not LEFT.overlaps(RIGHT)
    with pytest.raises(ValueError):
        LEFT.extract(np.zeros((98, 160, 3)))


def test_window_readers():
    feed = WindowFeed()
    a, b = [WindowReader(feed, r) for r in (LEFT, RIGHT)]
    frame = np.zeros((96, 160, 3), dtype=np.uint8)
    frame[:, 80:] = 81
    feed.put(frame)
    assert a.read(Event())[2].max() == 0
    assert b.read(Event())[2].min() == 81
    a.close()
    assert a.read(Event()) is None
    feed.put(frame)
    assert b.read(Event())[0] == 1
    feed.stop()
    with pytest.raises(OSError):
        b.read(Event())


def test_qt_stride_and_color():
    img = QImage(103, 55, QImage.Format.Format_RGB888)
    img.fill(Qt.GlobalColor.red)
    data = to_bgr(img)
    assert data.shape == (55, 103, 3)
    assert data[-1, -1].tolist() == [0, 0, 255]


@pytest.mark.parametrize("valid, listed, failed", [(True, True, False), (False, True, True), (True, False, True)])
def test_capture_target_check_with_fresh_qt_wrappers(monkeypatch, valid, listed, failed):
    from PySide6.QtMultimedia import QWindowCapture

    title = "Fereastră de test"
    window = SimpleNamespace(description=lambda: title, isValid=lambda: valid)
    fresh_wrapper = SimpleNamespace(description=lambda: title)
    monkeypatch.setattr(QWindowCapture, "capturableWindows", lambda: [fresh_wrapper] if listed else [])
    messages = []
    capture = SimpleNamespace(feed=WindowFeed(), last=monotonic(), last_check=0,
                              window=window, title=title, dirty=Event(), fail=messages.append)

    Capture.poll(capture)

    assert bool(messages) is failed


@pytest.mark.parametrize("url", ["https://meet.google.com/abc-defg-hij", "http://foo:pwd@host/a", "file:///tmp/z", "rtsp://host/a?t=1"])
def test_no_meet_url_or_password(url):
    with pytest.raises(ValueError):
        stream_url(url)


def test_drag(qtbot):
    canvas = Canvas(2)
    qtbot.addWidget(canvas)
    canvas.resize(640, 480)
    canvas.set_image(QImage(640, 480, QImage.Format.Format_RGB888))
    canvas.show()
    for start, end in [(QPoint(0, 0), QPoint(150, 150)), (QPoint(80, 0), QPoint(190, 110)),
                       (QPoint(260, 180), QPoint(510, 370))]:
        qtbot.mousePress(canvas, Qt.MouseButton.LeftButton, pos=start if start.x() else QPoint(1,1))
        qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=end)
    assert len(canvas.regions) == 2
    canvas.reset()
    assert not canvas.regions


class NoFace:
    def detect(self, image):
        assert image.ndim == 3
        return SimpleNamespace(boxes=(), crops=(), status=Status.NO_FACE)


@pytest.fixture
def hub(qtbot, tmp_path, monkeypatch):
    from audience_analysis.engine import facial
    from audience_analysis.face_landmarker import LandmarkerResult
    model = tmp_path / "stub.task"
    model.write_bytes(b"stub for transport tests")
    monkeypatch.setattr(facial, "DEFAULT_DETECTOR_PATH", model)

    class NoLandmarks:
        def __init__(self, *args, **kwargs):
            self.calls = 0

        def process_video(self, frame, timestamp):
            self.calls += 1
            return LandmarkerResult(())

        def close(self):
            self.calls = 0

    def geometry(src, run):
        return facial.FacialAnalysisSession(src, run, facial.GeometryConfig(model, "D01"),
                                             landmarker_factory=NoLandmarks)
    readers = Readers()
    engine = EngineController(SequenceConfig(), lambda: None, demo=False,
                              detector_factory=NoFace, geometry_factory=geometry, reader_factory=readers, realtime=True)
    view = HubWindow(engine, readers)
    qtbot.addWidget(view)
    view.show()
    yield view
    view.close()
    qtbot.waitUntil(lambda: engine.is_shutdown, timeout=5000)


def test_four_channels_through_workers(qtbot, hub, clip):
    seen = []
    hub.engine.status_changed.connect(lambda ev: seen.append((ev.source_id, ev.status)))
    assert len(hub.connect_batch([("file", clip, r) for r in (LEFT, RIGHT, None, None)])) == 4
    assert len(hub.engine.active) == 4
    assert len({v.current_run for v in hub.cards.values()}) == 4
    assert hub.connect_batch([("file", clip, None)]) == []
    qtbot.waitUntil(lambda: all(not card.image.isNull() for card in hub.cards.values()), timeout=4000)
    assert hub.cards["S01"].image.width() == 80
    assert hub.cards["S02"].image.pixelColor(10, 10).red() > 210
    assert hub.cards["S03"].image.width() == 160
    hub.tiles["S01"].stop.click()
    assert not hub.cards["S01"].current_run and hub.cards["S02"].current_run
    hub.tiles["S01"].detail.click()
    assert hub.card is hub.cards["S01"]
    hub.remove_button.click()
    assert "S01" not in hub.cards and "S01" not in hub.readers.entries
    qtbot.waitUntil(lambda: all(not c.current_run for c in hub.cards.values()), timeout=5000)
    assert sum(status == Status.END_OF_SOURCE for _, status in seen) == 3


def test_files_from_picker_and_stop(monkeypatch, hub, clip):
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *args: ([clip, clip], ""))
    hub.files()
    assert len(hub.engine.active) == 2
    hub.stop_everything()
    assert not hub.engine.active
    assert all(not card.current_run for card in hub.cards.values())


def test_failure_isolated(hub, clip):
    assert hub.connect_batch([("file", clip, None)]) == ["S01"]
    assert not hub.connect_batch([("network", "https://meet.google.com/abc", None)])
    assert "Meet" in hub.message_label.text()
    assert len(hub.engine.active) == 1


def test_shared_capture_lifetime(qtbot, hub):
    from PySide6.QtCore import QObject, QTimer, Signal

    class SimulatedWindow(QObject):
        failed = Signal(str)

        def __init__(self):
            super().__init__()
            self.feed = WindowFeed()
            self.delivering = False

        def stop(self):
            self.feed.stop()

    cap = SimulatedWindow()
    frame = np.zeros((96, 160, 3), dtype=np.uint8)
    frame[:, 80:, 2] = 222
    assert hub.connect_batch([("network", "window:test", r) for r in (LEFT, RIGHT)],
                             capture=cap) == ["S01", "S02"]
    assert cap.delivering
    timer = QTimer(hub)
    timer.timeout.connect(lambda: cap.feed.put(frame))
    timer.start(45)
    try:
        qtbot.waitUntil(lambda: all(not card.image.isNull() for card in hub.cards.values()), timeout=3000)
        assert hub.cards["S01"].image.pixelColor(10, 5).red() == 0
        hub.tiles["S01"].stop.click()
        assert not cap.feed.closed
        assert hub.live == {"S02": cap}
        frame = frame.copy()
        frame[:, 80:, 2] = 125
        qtbot.waitUntil(lambda: hub.cards["S02"].image.pixelColor(10, 5).red() == 125, timeout=3000)
        hub.tiles["S02"].stop.click()
        assert cap.feed.closed
        assert not hub.live
    finally:
        timer.stop()


def test_recording_from_meet_dialog(monkeypatch, hub, clip, qtbot):
    from . import meet
    monkeypatch.setattr(meet, "list_windows", lambda: [])
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args: (clip, ""))
    def selection(dialog):
        dialog.choose_file()
        assert dialog.canvas.image.width() == 160
        dialog.canvas.regions = [LEFT, RIGHT]
        dialog.update_count()
        assert not dialog.go.isEnabled()
        dialog.confirm.setChecked(True)
        assert dialog.go.isEnabled()
        dialog.go.click()
        return dialog.result()
    monkeypatch.setattr(meet.MeetDialog, "exec", selection)
    hub.meet()
    assert len(hub.cards) == 2
    qtbot.waitUntil(lambda: all(not card.image.isNull() for card in hub.cards.values()), timeout=4000)
    assert hub.cards["S01"].image.pixelColor(5, 5).blue() > 210
    assert hub.cards["S02"].image.pixelColor(5, 5).red() > 210
    hub.stop_everything()
