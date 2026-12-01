"""Grafic Qt mic al rezultatelor deja calculate, fără analiză sau inferență."""
from collections import deque
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget


class OrientationTrend(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.points = deque(maxlen=240)
        self.context = self.last_key = None
        self.setMinimumHeight(85)
        self.setMaximumHeight(110)

    def clear(self):
        self.points.clear(); self.context = self.last_key = None; self.update()

    def add(self, result):
        reference = result.reference.reference_id if result.reference else None
        context = (result.source_id, result.run_id, result.capture_epoch, reference)
        key = (context, result.frame_index)
        if key == self.last_key: return
        if context != self.context: self.points.clear()
        self.context, self.last_key = context, key
        self.points.append((result.timestamp_ms, result.visual_orientation_score))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        left, top, width, height = 30, 8, max(1, self.width() - 40), max(1, self.height() - 30)
        painter.setPen(QColor("#6f667c"))
        painter.drawText(0, top + 8, "100"); painter.drawText(12, top + height, "0")
        painter.drawLine(left, top, left, top + height)
        painter.drawLine(left, top + height, left + width, top + height)
        painter.drawText(left, self.height() - 3, "Evoluția indicelui pe ferestre succesive")
        if not self.points: return
        first, last = self.points[0][0], self.points[-1][0]
        previous = None
        painter.setPen(QPen(QColor("#834bc4"), 2))
        for timestamp, value in self.points:
            if value is None:
                previous = None; continue
            point = QPointF(left + width * (timestamp - first) / max(1, last - first), top + height * (1 - value / 100))
            if previous is not None: painter.drawLine(previous, point)
            painter.drawPoint(point)
            previous = point
