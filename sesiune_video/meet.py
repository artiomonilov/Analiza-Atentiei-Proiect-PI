"""Selectarea zonelor fixe dintr-o fereastră sau o înregistrare."""
from pathlib import Path
from PySide6.QtCore import Qt, QRect, Signal
from PySide6.QtGui import QImage, QPainter, QPen, QColor
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
                                QComboBox, QDialog, QFileDialog, QCheckBox)
from .readers import Region
from .capture import Capture, list_windows


class Canvas(QWidget):
    changed = Signal()
    warning = Signal(str)

    def __init__(self, limit):
        super().__init__()
        self.setMinimumSize(490, 260)
        self.limit = limit
        self.reset()

    def reset(self):
        self.image = QImage()
        self.regions = []
        self.anchor = self.cursor_pos = None
        self.update()
        self.changed.emit()

    def set_image(self, image):
        self.image = image
        self.update()

    def viewport(self):
        rect = QRect(self.image.rect())
        rect.setSize(self.image.size().scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio))
        rect.moveCenter(self.rect().center())
        return rect

    def mousePressEvent(self, event):
        if self.image.isNull() or event.button() != Qt.MouseButton.LeftButton:
            return
        pt = event.position().toPoint()
        if self.viewport().contains(pt):
            self.anchor = self.cursor_pos = pt

    def mouseMoveEvent(self, event):
        if self.anchor is not None:
            self.cursor_pos = event.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, event):
        if self.anchor is None:
            return
        r = QRect(self.anchor, event.position().toPoint()).normalized()
        self.anchor = self.cursor_pos = None
        self.update()
        vp = self.viewport()
        r = r.intersected(vp).translated(-vp.x(), -vp.y())
        w, h = self.image.width(), self.image.height()
        try:
            if len(self.regions) >= self.limit:
                raise ValueError("Nu mai sunt canale libere. Șterge o zonă sau o sursă.")
            x, y = r.x()*w//vp.width(), r.y()*h//vp.height()
            zone = Region(x, y, (r.right()+1)*w//vp.width()-x, (r.bottom()+1)*h//vp.height()-y, w, h)
            if any(zone.overlaps(other) for other in self.regions):
                raise ValueError("Zonele se suprapun. Delimitează fiecare participant o singură dată.")
            self.regions.append(zone)
            self.changed.emit()
        except ValueError as exc:
            self.warning.emit(str(exc))

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#10283e"))
        if self.image.isNull():
            p.setPen(QColor("#c3dbee"))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Alege fereastra Meet sau o înregistrare video")
            return
        vp = self.viewport()
        p.drawImage(vp, self.image)
        p.setPen(QPen(QColor("#52ffcf"), 3))
        for i, zone in enumerate(self.regions, 1):
            rect = QRect(vp.x()+zone.x*vp.width()//zone.width, vp.y()+zone.y*vp.height()//zone.height,
                         zone.w*vp.width()//zone.width, zone.h*vp.height()//zone.height)
            p.drawRect(rect)
            tag = QRect(rect.x(), rect.y(), 32, 26)
            p.fillRect(tag, QColor("#063838"))
            p.drawText(tag, Qt.AlignmentFlag.AlignCenter, str(i))
        if self.anchor is not None:
            p.drawRect(QRect(self.anchor, self.cursor_pos).normalized().intersected(vp))


class MeetDialog(QDialog):
    def __init__(self, parent, limit):
        super().__init__(parent)
        self.setWindowTitle("Meet · zone video")
        self.resize(940, 680)
        self.setStyleSheet(parent.centralWidget().widget().styleSheet())
        self.setObjectName("surface")
        self.windows = []
        self.capture = self.path = None
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(22, 18, 22, 18)
        self.box.setSpacing(12)
        title = QLabel("Alege zonele video")
        title.setObjectName("heading")
        self.box.addWidget(title)
        note = QLabel("Deschide Meet într-o fereastră separată și fixează grila. Selectează doar conținut autorizat. "
                      "Previzualizarea vede fereastra întreagă. Analiza primește doar dreptunghiurile selectate, fără sunet.")
        note.setWordWrap(True)
        self.box.addWidget(note)
        row = QHBoxLayout()
        self.combo = QComboBox()
        self.combo.setMinimumContentsLength(20)
        self.combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        row.addWidget(self.combo, 1)
        for label, method in (("Actualizează", self.refresh), ("Previzualizează", self.show_window),
                              ("Înregistrare…", self.choose_file)):
            button = QPushButton(label)
            button.clicked.connect(method)
            row.addWidget(button)
        self.box.addLayout(row)
        self.canvas = Canvas(limit)
        self.box.addWidget(self.canvas, 1)
        self.note = QLabel()
        self.note.setWordWrap(True)
        self.note.setTextFormat(Qt.TextFormat.PlainText)
        self.box.addWidget(self.note)
        self.confirm = QCheckBox("Am permisiunea să analizez aceste zone. Voi opri captura dacă se schimbă grila.")
        self.box.addWidget(self.confirm)
        self.record = QCheckBox("Am acordul pentru înregistrare. Salvează local câte un AVI pentru fiecare zonă, fără sunet.")
        self.box.addWidget(self.record)
        actions = QHBoxLayout()
        self.split = QPushButton("Împarte în 2 × 2")
        self.split.setToolTip("Marchează întâi întreaga grilă cu un dreptunghi. Verifică toate cele patru zone înainte de pornire.")
        self.split.clicked.connect(self.split_grid)
        actions.addWidget(self.split)
        self.undo = QPushButton("Șterge ultima zonă")
        self.undo.clicked.connect(self.pop)
        actions.addWidget(self.undo)
        actions.addStretch()
        cancel = QPushButton("Anulează")
        cancel.clicked.connect(self.reject)
        actions.addWidget(cancel)
        self.go = QPushButton("Conectează")
        self.go.setObjectName("start")
        self.go.clicked.connect(self.accept)
        actions.addWidget(self.go)
        self.box.addLayout(actions)
        self.canvas.changed.connect(self.update_count)
        self.canvas.warning.connect(self.note.setText)
        self.confirm.toggled.connect(self.update_count)
        self.combo.currentIndexChanged.connect(self.clear_session)
        self.refresh()

    def clear_session(self, *_):
        if self.capture is not None:
            self.capture.stop()
            self.capture.deleteLater()
        self.capture = self.path = None
        self.canvas.reset()
        self.confirm.setChecked(False)
        self.record.setChecked(False)
        self.update_count()

    def refresh(self):
        self.clear_session()
        self.combo.clear()
        self.combo.addItem("Selectează o fereastră…")
        self.windows = []
        try:
            self.windows = list_windows()
            for window in self.windows:
                self.combo.addItem(window.description()[:115])
            if not self.windows:
                self.note.setText("Nu există ferestre disponibile. Poți încărca o înregistrare.")
        except RuntimeError as exc:
            self.note.setText(str(exc))

    def failed(self, message):
        self.clear_session()
        self.note.setText(message)

    def show_window(self):
        self.clear_session()
        index = self.combo.currentIndex() - 1
        if not 0 <= index < len(self.windows):
            self.note.setText("Selectează întâi fereastra din listă.")
            return
        try:
            self.capture = Capture(self.windows[index], self)
            self.capture.preview.connect(self.canvas.set_image)
            self.capture.failed.connect(self.failed)
            self.note.setText("Aștept imaginea ferestrei…")
            self.capture.start()
        except (ImportError, RuntimeError, OSError, AttributeError):
            self.failed("Captura Qt nu este disponibilă. Alege o înregistrare.")

    def choose_file(self):
        self.clear_session()
        name, _ = QFileDialog.getOpenFileName(self, "Alege înregistrarea", "",
                                              "Video (*.mp4 *.avi *.mov *.mkv *.webm *.m4v)")
        if not name:
            return
        try:
            from audience_analysis.video.sources import FileSource
            reader = FileSource(Path(name))
            try:
                row = reader.read()
                if row is None:
                    raise ValueError("Niciun cadru")
                bgr = row[2]
                self.canvas.set_image(QImage(bgr.data, bgr.shape[1], bgr.shape[0],
                                             bgr.strides[0], QImage.Format.Format_BGR888).copy())
                self.path = name
                self.update_count()
            finally:
                reader.close()
        except (OSError, ValueError, RuntimeError, ImportError):
            self.failed("Fișierul nu poate fi decodat. Încearcă altă înregistrare.")

    def split_grid(self):
        if len(self.canvas.regions) != 1 or self.canvas.limit < 4:
            return
        zone = self.canvas.regions[0]
        x, y = zone.w//2, zone.h//2
        try:
            self.canvas.regions = [
                Region(zone.x+i, zone.y+j, w, h, zone.width, zone.height)
                for j,h in ((0,y),(y,zone.h-y)) for i,w in ((0,x),(x,zone.w-x))]
        except ValueError as exc:
            self.note.setText(str(exc))
            return
        self.canvas.update()
        self.update_count()

    def pop(self):
        if self.canvas.regions:
            self.canvas.regions.pop()
            self.canvas.update()
            self.update_count()

    def update_count(self, *_):
        count = len(self.canvas.regions)
        self.undo.setEnabled(bool(count))
        self.split.setEnabled(count == 1 and self.canvas.limit >= 4)
        self.go.setText(f"Pornește canalele ({count})")
        self.go.setEnabled(bool(count) and self.confirm.isChecked())
        self.note.setText(f"Trage cu mouse-ul câte un dreptunghi în jurul fiecărui participant. "
                          f"{count} din {self.canvas.limit} zone selectate. Dacă pozițiile se schimbă, refă selecția.")

    def done(self, result):
        if result != QDialog.DialogCode.Accepted:
            self.clear_session()
        super().done(result)

    def detach(self):
        capture = self.capture
        if capture:
            capture.preview.disconnect(self.canvas.set_image)
            capture.failed.disconnect(self.failed)
            capture.setParent(self.parent())
            self.capture = None
        return capture
