"""Panoul lecției extinde direct interfața sesiunii instalate."""
from pathlib import Path
from PySide6.QtCore import Qt, QRectF, QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QFileDialog, QFrame,
    QHBoxLayout, QHeaderView, QLabel, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget)

from audience_analysis.contracts import Status
from sesiune_video.window import HubWindow, END
from .lesson import Lesson, Observations, percent, hms


class Distribution(QWidget):
    """Bare stivuite în ordinea minutelor. Ultimul minut se raportează la durata deja scursă."""
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(128)
        self.data = ()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#ffffff"))
        p.drawRoundedRect(self.rect(),10,10)
        if not self.data:
            return
        width = (self.width()-32)/len(self.data)
        height = self.height()-28
        for index, point in enumerate(self.data):
            if not point.duration:
                continue
            x = 16+index*width
            w = width-min(width*.16,5)
            p.save()
            path = QPainterPath()
            path.addRoundedRect(QRectF(x,14,w,height),min(4,w/3),min(4,w/3))
            p.setClipPath(path)
            y = 14+height
            for value, color in [(point.aligned,"#0e8073"),(point.outside,"#efb55d"),(point.unknown,"#d7e1ec")]:
                h = height*value/point.duration
                if h:
                    p.fillRect(QRectF(x,y-h,w,h),QColor(color))
                    y -= h
            p.restore()


class History(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.host = parent
        self.setWindowTitle("Lecție · evoluția orientării vizuale")
        self.resize(840,590)
        self.setStyleSheet(parent.centralWidget().widget().styleSheet()+
             "QDialog {background:#f3f6fa;} QTableWidget {background:white;border:0;}"
             "QHeaderView::section{background:#e5edf5;color:#25415a;border:0;padding:8px;}")
        box = QVBoxLayout(self)
        box.setContentsMargins(20,18,20,18)
        box.setSpacing(12)
        top = QHBoxLayout()
        self.title = QLabel()
        self.title.setObjectName("heading")
        self.picker = QComboBox()
        self.picker.setMinimumWidth(150)
        top.addWidget(self.title,1)
        top.addWidget(self.picker)
        box.addLayout(top)
        self.summary = QLabel()
        self.summary.setObjectName("guide")
        self.summary.setWordWrap(True)
        box.addWidget(self.summary)
        legend = QHBoxLayout()
        for color, text in [("#0e8073","Spre reper"),("#ba7216","În afara reperului"),("#69839b","Fără date")]:
            legend.addWidget(QLabel(f'<span style="color:{color}">●</span> {text}'))
        legend.addStretch()
        legend.addWidget(QLabel("O bară pentru fiecare minut"))
        box.addLayout(legend)
        self.plot = Distribution()
        box.addWidget(self.plot)
        self.table = QTableWidget(0,6)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setHorizontalHeaderLabels(["Interval", "Spre reper", "În afara reperului", "Fără date", "% spre reper", "Acoperire"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().hide()
        box.addWidget(self.table,1)
        footer = QHBoxLayout()
        note = QLabel("Spre reper = timp la cel puțin 70/100 din interval. Acoperire = timp valid din interval.")
        note.setWordWrap(True)
        note.setObjectName("note")
        footer.addWidget(note,1)
        export = QPushButton("Exportă lecția CSV")
        export.setObjectName("start")
        export.clicked.connect(parent.export_lesson)
        footer.addWidget(export)
        box.addLayout(footer)
        self.picker.currentIndexChanged.connect(self.refresh)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.setInterval(1000)

    def showEvent(self,event):
        super().showEvent(event)
        self.refresh()
        self.timer.start()

    def hideEvent(self,event):
        self.timer.stop()
        super().hideEvent(event)

    def refresh(self,*_):
        report = self.host.lesson.report(True)
        self.title.setText(("Raport final" if report.closed else "Evoluție") + "   ·   " + hms(report.elapsed))
        names = [r.label for r in report.rows]
        if names != [self.picker.itemText(i) for i in range(self.picker.count())]:
            old = self.picker.currentText()
            self.picker.blockSignals(True)
            self.picker.clear()
            self.picker.addItems(names)
            if old in names:
                self.picker.setCurrentText(old)
            self.picker.blockSignals(False)
        if not names:
            self.summary.setText("Aștept primul canal.")
            self.table.setRowCount(0)
            self.plot.data = ()
            self.plot.update()
            return
        row = report.rows[self.picker.currentIndex()]
        self.summary.setText(row.short())
        self.plot.data = row.minutes
        self.plot.update()
        self.table.setRowCount(1 + len(row.minutes))
        for i, p in enumerate((row.total, *row.minutes)):
            line = ["Toată lecția" if i==0 else f"{hms(p.start)} – {hms(p.end)}",
                    *(f"{v/1000:.1f} s".replace(".",",") for v in (p.aligned,p.outside,p.unknown)),
                    percent(p.share), percent(p.coverage)]
            for col, text in enumerate(line):
                cell = self.table.item(i,col)
                if cell is None:
                    cell = QTableWidgetItem()
                    cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    self.table.setItem(i,col,cell)
                    if not i:
                        cell.setBackground(QColor("#d8f2eb"))
                cell.setText(text)


class LessonWindow(HubWindow):
    def __init__(self, engine, readers, **kwargs):
        self.lesson = Lesson()
        self.slots = {}
        self.auto_path = None
        super().__init__(engine, readers, **kwargs)
        # Motorul cheamă fabrica pentru fiecare rulare în propriul fir.
        original = engine.geometry_factory
        lesson = self.lesson
        def create(source, run):
            observed = original(source,run)
            observed.stats = Observations(observed.stats,lesson,run)
            return observed
        if original is not None:
            engine.geometry_factory = create
        self.setWindowTitle("Lecție · orientare vizuală")
        layout = self.centralWidget().widget().layout()
        self.note_session = layout.itemAt(2).layout().itemAt(0).widget()
        self.note_session.setText("Recent = scor mobil. În lecție, «Spre reper» și «Acoperire» folosesc timpul total. «CSV pe rulări» păstrează alinierea din timpul valid.")
        self.save_csv.setText("CSV pe rulări")
        strip = QFrame()
        strip.setStyleSheet("QFrame#lessonStrip {background:#112f46;border-radius:12px;}"
                          "QLabel{color:#f2faff;} QPushButton{padding:6px 12px;} "
                          "QPushButton:disabled{background:#365067;color:#c2cfd9;border:0;}")
        strip.setObjectName("lessonStrip")
        bar = QHBoxLayout(strip)
        bar.setContentsMargins(15,10,15,10)
        self.clock = QLabel("00:00:00")
        self.clock.setStyleSheet("font-size:23px;font-weight:bold;color:#82ebcd;")
        self.phase = QLabel("În pregătire")
        self.phase.setWordWrap(True)
        self.toggle = QPushButton("Începe lecția")
        self.toggle.setObjectName("start")
        self.toggle.clicked.connect(self.toggle_lesson)
        self.history_btn = QPushButton("Istoric pe minute")
        self.history_btn.clicked.connect(self.history_open)
        self.csv_btn = QPushButton("Exportă lecția CSV")
        self.csv_btn.clicked.connect(self.export_lesson)
        bar.addWidget(self.clock)
        bar.addWidget(self.phase,1)
        for button in (self.toggle,self.history_btn,self.csv_btn):
            bar.addWidget(button)
        layout.insertWidget(1,strip)
        self.timeline = History(self)
        self.compact_clock = self.compact.layout().itemAt(1).widget()
        self.compact.resize(512,355)
        self.sync_wall()

    def on_status(self, event):
        card = self.cards.get(event.source_id)
        if card and event.status == Status.STARTED:
            key = event.source_id
            if key not in self.slots or self.slots[key][0] != card.source:
                self.slots[key] = (card.source,object())
            self.lesson.connect(key,self.slots[key][1],event.run_id)
        elif event.status in END:
            self.lesson.disconnect(event.source_id,event.run_id)
        super().on_status(event)

    def clear_channel(self,key):
        self.slots.pop(key,None)
        super().clear_channel(key)

    def toggle_lesson(self):
        if self.lesson.live:
            self.end_lesson()
            self.timeline.show()
            self.timeline.refresh()
        else:
            if self.lesson.code and self.auto_path is None:
                self.error("Salvează raportul curent înainte de o lecție nouă.")
                return
            self.timeline.hide()
            self.auto_path = None
            self.lesson.start()
        self.sync_wall()
        self.update_guides()

    def end_lesson(self):
        report = self.lesson.finish()
        self.stop_everything()
        path = self.output_root / "lectii" / (report.code + ".csv")
        try:
            report.save(path)
            self.auto_path = path
        except OSError as exc:
            self.error(f"Raport nesalvat. Folosește Exportă lecția CSV. {exc}")

    def history_open(self):
        self.timeline.refresh()
        self.timeline.show()
        self.timeline.raise_()

    def export_lesson(self):
        name,_ = QFileDialog.getSaveFileName(self, "Totaluri și minute pentru toate canalele",
                                             "lectie-" + self.lesson.code + ".csv", "CSV (*.csv)")
        if name:
            report = self.lesson.report(True)
            try:
                report.save(name)
                if report.closed:
                    self.auto_path = Path(name)
            except OSError as exc:
                self.error(str(exc))

    def sync_wall(self):
        super().sync_wall()
        if self._closing or not hasattr(self,"clock"):
            return
        report = self.lesson.report()
        self.clock.setText(hms(report.elapsed))
        phase = "Finalizată" if report.closed else "În curs" if report.code else "În pregătire"
        if report.closed:
            phase += "   ·   CSV salvat" if self.auto_path else "   ·   CSV nesalvat"
        self.phase.setText(phase)
        self.phase.setToolTip(str(self.auto_path or "Timp comun pentru toate canalele"))
        self.toggle.setText("Lecție nouă" if report.closed else "Încheie lecția" if report.code else "Începe lecția")
        self.toggle.setToolTip("Încheierea oprește toate sursele și salvează raportul.")
        self.history_btn.setEnabled(bool(report.code))
        self.csv_btn.setEnabled(bool(report.rows))
        rows = report.by_run()
        for key,tile in self.tiles.items():
            row = rows.get(self.cards[key].last_run)
            if row:
                tile.summary.setText(row.short())
                tile.summary.setToolTip(row.total.detail())
            else:
                tile.summary.setText("În pregătire · pornește lecția pentru statistica totală.")

    def update_guides(self):
        super().update_guides()
        if self._closing or not hasattr(self,"compact_clock"):
            return
        report = self.lesson.report()
        self.compact_clock.setText("Lecție   ·   " + hms(report.elapsed) if report.code else "În pregătire")
        rows = report.by_run()
        for i,card in enumerate(self.cards.values()):
            row = rows.get(card.last_run)
            if row:
                card.guide.setText(card.guide.text().split("\n")[0] + "\n" + row.short())
                card.guide.setToolTip(row.total.detail())
            if self.compact.isVisible() and i < len(self.compact.rows):
                _,caption,_ = self.compact.rows[i]
                rec = "  ● REC" if "REC" in caption.text() else ""
                if row:
                    caption.setText(f"{row.label}{rec}  ·  Spre reper {percent(row.total.share)} din lecție"
                                    + f"\nAcoperire {percent(row.total.coverage)} · Fără date {percent(row.total.unknown_pct)}")
                    caption.setToolTip(row.total.detail())
                else:
                    caption.setText(card.source.source_id+rec+"  ·  În pregătire")

    def closeEvent(self,event):
        if self.lesson.live:
            self.end_lesson()
        if self.lesson.code and not self.auto_path and self.lesson.people and not self._closing:
            response = QMessageBox.question(self,"Raport nesalvat","Închizi fără să salvezi raportul lecției?",
                                            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                            QMessageBox.StandardButton.No)
            if response != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
        super().closeEvent(event)
