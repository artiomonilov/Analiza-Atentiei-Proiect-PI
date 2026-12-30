"""Captură locală a unei ferestre alese explicit, fără sunet sau captură de monitor."""
from threading import Event
from time import monotonic

import numpy as np
from PySide6.QtCore import QObject, QTimer, Signal, Qt
from PySide6.QtGui import QImage

from .readers import WindowFeed


def list_windows():
    try:
        from PySide6.QtMultimedia import QWindowCapture
        windows = QWindowCapture.capturableWindows()
    except (ImportError, RuntimeError, OSError, AttributeError) as exc:
        raise RuntimeError("Captura cere PySide6 cu QtMultimedia și FFmpeg. Poți încărca o înregistrare.") from exc
    return sorted([w for w in windows if w.description().strip()],
                  key=lambda w: ("meet" not in w.description().casefold(), w.description().casefold()))


def to_bgr(image):
    image = image.convertToFormat(QImage.Format.Format_RGB888)
    h, w = image.height(), image.width()
    data = np.frombuffer(image.constBits(), dtype=np.uint8).reshape(h, image.bytesPerLine())
    return data[:, :w*3].reshape(h, w, 3)[:, :, ::-1].copy()


class Capture(QObject):
    preview = Signal(QImage)
    failed = Signal(str)

    def __init__(self, window, parent):
        super().__init__(parent)
        from PySide6.QtMultimedia import QMediaCaptureSession, QVideoSink, QWindowCapture
        self.window = window
        self.title = window.description()
        self.feed = WindowFeed()
        self.dirty = Event()
        self.capture = QWindowCapture(self)
        self.session = QMediaCaptureSession(self)
        self.sink = QVideoSink(self)
        self.session.setWindowCapture(self.capture)
        self.session.setVideoSink(self.sink)
        self.capture.setWindow(window)
        self.sink.videoFrameChanged.connect(self._mark, Qt.ConnectionType.DirectConnection)
        self.capture.errorOccurred.connect(self._error, Qt.ConnectionType.QueuedConnection)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.shape = None
        self.last_check = 0.
        self.delivering = False

    def start(self):
        self.last = monotonic()
        self.timer.start(80)
        self.capture.setActive(True)

    def _mark(self, _frame):
        self.dirty.set()

    def _error(self, *_):
        self.fail("Fereastra nu permite captura. Verifică permisiunile și backendul FFmpeg sau folosește un fișier.")

    def fail(self, message):
        if not self.feed.closed:
            self.stop()
            self.failed.emit(message)

    def poll(self):
        if self.feed.closed:
            return
        now = monotonic()
        if self.shape is None and now - self.last > 12:
            self.fail("Nu sosesc cadre. Menține fereastra Meet vizibilă sau alege o înregistrare.")
            return
        try:
            if now - self.last_check >= 1 or (self.dirty.is_set() and now - self.last > 1):
                self.last_check = now
                from PySide6.QtMultimedia import QWindowCapture
                # PySide6 returns new wrappers for the same native window on each enumeration.
                if not self.window.isValid() or not any(
                    w.description() == self.title for w in QWindowCapture.capturableWindows()
                ):
                    self.fail("Fereastra s-a închis sau titlul s-a schimbat. Selecteaz-o din nou.")
                    return
            if not self.dirty.is_set():
                return
            self.dirty.clear()
            image = self.sink.videoFrame().toImage()
            if image.isNull():
                return
            self.last = now
            shape = (image.width(), image.height())
            if self.shape and self.shape != shape:
                self.fail("Dimensiunea ferestrei s-a schimbat. Redefinește zonele.")
                return
            self.shape = shape
            if self.delivering:
                self.feed.put(to_bgr(image))
            else:
                self.preview.emit(image)
        except (ValueError, RuntimeError, OSError, AttributeError):
            self._error()

    def stop(self):
        self.timer.stop()
        self.feed.stop()
        self.capture.setActive(False)
