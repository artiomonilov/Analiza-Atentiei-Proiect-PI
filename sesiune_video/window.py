"""Extinde fereastra deja instalată. Nu copiază modelul, algoritmul sau motorul."""
from pathlib import Path
from time import monotonic
from uuid import uuid4

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap, QPainter, QPen, QColor
from PySide6.QtWidgets import (QDialog, QFileDialog, QFrame, QGridLayout, QHBoxLayout,
    QInputDialog, QLabel, QPushButton, QVBoxLayout, QWidget, QSizePolicy)

from audience_analysis.contracts import SourceConfig, Status
from audience_analysis.ui.main_window import MainWindow
from audience_analysis.ui.studio import guidance
from .stats import Sessions, pct
from .meet import MeetDialog
from .readers import stream_url

END = {Status.STOPPED, Status.REMOVED, Status.END_OF_SOURCE, Status.ERROR}


class CameraMark(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(72, 72)

    def paintEvent(self, _):
        from PySide6.QtCore import QPoint
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#daf2eb"))
        p.drawEllipse(1, 1, 70, 70)
        p.setPen(QPen(QColor("#096e63"), 2.6))
        p.drawRoundedRect(16, 24, 28, 24, 6, 6)
        p.drawPolygon([QPoint(44, 32), QPoint(55, 26), QPoint(55, 46), QPoint(44, 40)])
        p.drawLine(25, 36, 35, 36)
        p.drawLine(30, 31, 30, 41)


class Tile(QFrame):
    def __init__(self, key, parent):
        super().__init__()
        self.setObjectName("panel")
        self.key = key
        self.host = parent
        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        self.name = QLabel(key)
        self.name.setObjectName("guide")
        self.score = QLabel("—")
        self.score.setObjectName("guide")
        row.addWidget(self.name)
        row.addStretch()
        row.addWidget(self.score)
        layout.addLayout(row)
        self.video = QLabel("Aștept imaginea…")
        self.video.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.video.setFixedHeight(139)
        self.video.setMinimumWidth(160)
        self.video.setStyleSheet("background:#10283e; color:white; border-radius:7px;")
        layout.addWidget(self.video)
        self.summary = QLabel("Sesiune · aștept date")
        self.summary.setObjectName("guide")
        self.summary.setWordWrap(True)
        self.summary.setStyleSheet("background:#e2f4f1;color:#075c54;border-radius:6px;padding:6px;font-weight:600;")
        layout.addWidget(self.summary)
        self.note = QLabel()
        self.note.setTextFormat(Qt.TextFormat.PlainText)
        self.note.setWordWrap(True)
        self.note.setMinimumHeight(36)
        layout.addWidget(self.note)
        row = QHBoxLayout()
        self.detail = QPushButton("Detalii")
        self.detail.clicked.connect(lambda: parent.show_detail(key))
        self.calibrate = QPushButton("Calibrează")
        self.calibrate.clicked.connect(lambda: parent.calibrate_tile(key))
        self.stop = QPushButton("Oprește")
        self.stop.clicked.connect(lambda: parent.engine.stop_source(key) if self.host.cards[key].current_run else parent.discard(key))
        for button in (self.detail, self.calibrate, self.stop):
            row.addWidget(button)
        layout.addLayout(row)

    def sync(self, card):
        running = bool(card.current_run)
        state, score = guidance(card)
        kind = self.host.labels.get(self.key, {"file": "Fișier", "camera": "Cameră",
                                             "network": "Rețea"}.get(card.source.kind, "Sursă"))
        self.name.setText(self.key + "   /   " + kind)
        since = self.host._freshness.get(self.key, (None, monotonic()))[1]
        stale = running and monotonic() - since > 3
        if not running:
            state, score = self.host.ends.get(self.key, "Oprit"), "—"
        elif stale:
            state, score = "Aștept cadre noi…", "—"
        self.note.setText(state)
        row = self.host.sessions.get(card.last_run)
        self.score.setText("Recent  " + score)
        self.summary.setText(row.line() if row else "Sesiune · aștept date")
        if row:
            self.summary.setToolTip(row.details())
            if row.video in ("requested", "recording"):
                self.name.setText(self.name.text() + "   ● REC")
            if row.video == "saved":
                self.name.setText(self.name.text() + "   · AVI salvat")
            if row.error:
                self.note.setText(row.error)
        self.stop.setText("Oprește" if running else "Elimină")
        self.calibrate.setEnabled(running and not stale and not card.orientation_pending)
        if running and not stale and not card.image.isNull():
            pixmap = QPixmap.fromImage(card.image)
            self.video.setPixmap(pixmap.scaled(max(160, self.width()-54), 139,
                                 Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        else:
            self.video.setText("Aștept imaginea…" if running else "Fără transmisie")


class HubWindow(MainWindow):
    def __init__(self, engine, readers, **kwargs):
        self.readers = readers
        self.sessions = Sessions(engine)
        self._recording_request = set()
        self.tiles, self.live, self.labels, self.ends = {}, {}, {}, {}
        self.locked = set()
        super().__init__(engine, mode="real", **kwargs)
        self.setWindowTitle("Laborator video   /   Orientare pe durata sesiunii")
        self.compact.resize(490, 300)
        for row, caption, score in self.compact.rows:
            row.layout().setContentsMargins(2, 1, 2, 1)
            for label in (caption, score):
                label.setMinimumHeight(label.fontMetrics().lineSpacing()*2+8)
        self.resize(1180, 890)
        self.setMinimumWidth(740)
        self.show_form.setText("Avansat")
        self.show_form.setChecked(False)
        self.batch.setText("Import JSON")
        self.banner.setText("Maximum 4 canale    •    Folosește surse autorizate. Măsurătorile se salvează local. "
                            "Orientarea vizuală nu măsoară atenția.")
        self.banner.setWordWrap(True)
        self.banner.setMaximumHeight(62)
        panel = self.centralWidget().widget().layout()
        actions = QHBoxLayout()
        for caption, method in (("＋  Fișiere video", self.files), ("Cameră", self.camera),
                                ("Fluxuri URL", self.network), ("Meet · fereastră sau video", self.meet)):
            b = QPushButton(caption)
            if method == self.files:
                b.setObjectName("start")
            b.clicked.connect(method)
            actions.addWidget(b)
        self.grid_button = QPushButton("Grilă")
        self.grid_button.setCheckable(True)
        self.grid_button.toggled.connect(self.display_grid)
        actions.addWidget(self.grid_button)
        self.stop_all = QPushButton("Oprește tot")
        self.stop_all.clicked.connect(self.stop_everything)
        actions.addWidget(self.stop_all)
        panel.insertLayout(1, actions)
        bar = QHBoxLayout()
        info = QLabel("Sesiune   ·   timp aliniat la pragul de 70/100 din timpul valid")
        info.setObjectName("note")
        info.setWordWrap(True)
        bar.addWidget(info,1)
        self.all_cal = QPushButton("Calibrează toate")
        self.all_cal.clicked.connect(self.calibrate_all)
        bar.addWidget(self.all_cal)
        self.save_csv = QPushButton("Exportă sesiunea CSV")
        self.save_csv.clicked.connect(self.export_session)
        bar.addWidget(self.save_csv)
        panel.insertLayout(2,bar)
        self.wall = QWidget()
        self.grid = QGridLayout(self.wall)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(10)
        self.empty = QFrame()
        self.empty.setObjectName("panel")
        empty_layout = QVBoxLayout(self.empty)
        empty_layout.setContentsMargins(30, 35, 30, 35)
        empty_layout.addStretch()
        empty_layout.addWidget(CameraMark(), 0, Qt.AlignmentFlag.AlignCenter)
        empty_layout.setSpacing(17)
        heading = QLabel("Conectează prima sursă")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading.setObjectName("heading")
        empty_layout.addWidget(heading)
        note = QLabel("Selectează mai multe fișiere deodată sau adaugă camere și adrese video directe. "
                      "Pentru un apel Meet, alege fereastra și marchează zonele participanților. "
                      "Fiecare zonă primește un canal propriu, cu calibrare și istoric separate.")
        note.setWordWrap(True)
        note.setFixedSize(600, 76)
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        note.setObjectName("note")
        empty_layout.addWidget(note, 0, Qt.AlignmentFlag.AlignCenter)
        shortcuts = QHBoxLayout()
        shortcuts.addStretch()
        for title, method in (("Alege fișiere", self.files), ("Deschide din Meet", self.meet)):
            shortcut = QPushButton(title)
            if method == self.files:
                shortcut.setObjectName("start")
            shortcut.clicked.connect(method)
            shortcuts.addWidget(shortcut)
        shortcuts.addStretch()
        empty_layout.addLayout(shortcuts)
        empty_layout.addStretch()
        self.grid.addWidget(self.empty, 0, 0, 1, 2)
        panel.insertWidget(panel.indexOf(self.tabs), self.wall)
        panel.setStretch(panel.indexOf(self.wall), 1)
        self.grid_button.setChecked(True)
        self.grid_button.setStyleSheet("QPushButton:checked{background:#17364e;color:white;}")
        self.show_form.toggled.connect(self.form_changed)
        self.wall_timer = QTimer(self)
        self.wall_timer.timeout.connect(self.sync_wall)
        self.wall_timer.start(200)
        self.sync_wall()

    def update_guides(self):
        super().update_guides()
        if self._closing or self.compact is None:
            return
        for i,card in enumerate(self.cards.values()):
            data = self.sessions.get(card.last_run)
            if data:
                card.guide.setText(card.guide.text() + "\n" + data.line())
                card.guide.setToolTip(data.details())
                if self.compact.isVisible() and i < len(self.compact.rows):
                    _, caption, score = self.compact.rows[i]
                    marker = "   ● REC" if data.video in ("requested","recording") else ""
                    caption.setText(card.source.source_id + marker + "  ·  Aliniat " + pct(data.fraction)
                                    + f"\nAcoperire {data.coverage:.1f}% · {data.valid/1000:.1f} s valide")
                    caption.setToolTip(data.details())
                    label = "Recent" if card.current_run else "Oprit"
                    score.setText(label + "\n" + score.text())

    def calibrate_all(self):
        for key, card in list(self.cards.items()):
            if card.current_run and not card.orientation_pending:
                self.calibrate_tile(key)

    def export_session(self):
        name,_ = QFileDialog.getSaveFileName(self, "Salvează toate rulările", "orientare_sesiune.csv",
                                             "Raport CSV (*.csv)")
        if name:
            try:
                self.sessions.export(name)
            except OSError as exc:
                self.error(str(exc))

    def form_changed(self, enabled):
        if enabled:
            self.grid_button.setChecked(False)

    def display_grid(self, enabled):
        if enabled:
            self.show_form.setChecked(False)
        self.wall.setVisible(enabled)
        self.history_list.setVisible(not enabled)
        self.export_button.setVisible(not enabled)
        for label in self.centralWidget().widget().findChildren(QLabel):
            if label.text().startswith("Istoric recent ·"):
                label.setVisible(not enabled)
        self.tabs.setVisible(not enabled)
        for button in (self.start_button, self.stop_button, self.orientation_calibrate_button, self.remove_button):
            button.setVisible(not enabled)
        # Exportul geometric și raportul sunt legate de o singură filă.
        self.export_geometry_button.setVisible(not enabled)
        self.dashboard_button.setVisible(not enabled)

    def discard(self, key):
        if key in self.cards and not self.cards[key].current_run:
            self.tabs.setCurrentWidget(self.cards[key])
            self.remove_source()

    def show_detail(self, key):
        if key in self.cards:
            self.tabs.setCurrentWidget(self.cards[key])
            self.grid_button.setChecked(False)

    def calibrate_tile(self, key):
        if key in self.cards:
            self.tabs.setCurrentWidget(self.cards[key])
            self.calibrate_orientation()

    def sync_wall(self):
        if self._closing:
            return
        for key in self.tiles.keys() - self.cards.keys():
            tile = self.tiles.pop(key)
            self.grid.removeWidget(tile)
            tile.hide()
            tile.deleteLater()
        self.empty.setVisible(not self.cards)
        self.stop_all.setEnabled(any(c.current_run for c in self.cards.values()))
        self.all_cal.setEnabled(self.stop_all.isEnabled())
        self.save_csv.setEnabled(bool(self.sessions.rows))
        self.grid_button.setText(f"Grilă  {len(self.cards)}/4")
        self.message_label.setVisible(bool(self.message_label.text()))
        if self.live:
            self.banner.setText(f"CAPTURĂ MEET ACTIVĂ    /    {len(self.live)} zone    ·    Menține grila fixă. "
                                "Oprește captura înainte de a schimba fereastra sau participanții.")
        else:
            self.banner.setText("Maximum 4 canale    •    Folosește surse autorizate. Măsurătorile se salvează local. "
                                "Orientarea vizuală nu măsoară atenția.")
        if any(s and s.video in ("requested","recording") for s in
               (self.sessions.get(c.last_run) for c in self.cards.values())):
            self.banner.setText("● REC    ·    Se salvează local zonele marcate, fără sunet. Oprește înainte de schimbarea grilei.")
        if self.wall.isVisible() and not self.isMinimized():
            for idx, (key, card) in enumerate(self.cards.items()):
                if key not in self.tiles:
                    self.tiles[key] = Tile(key, self)
                tile = self.tiles[key]
                row, col = divmod(idx, 2)
                span = 2 if len(self.cards) == 1 else 1
                pos = self.grid.indexOf(tile)
                if pos < 0 or self.grid.getItemPosition(pos) != (row, col, 1, span):
                    self.grid.addWidget(tile, row, col, 1, span)
                tile.sync(card)

    def _ids(self, count):
        busy = {key.casefold() for key in self.cards}
        if not 1 <= count <= 4 - len(busy):
            raise ValueError("Maximum 4 canale. În Detalii, elimină o sursă oprită ca să eliberezi locul.")
        return [f"S{idx:02}" for idx in range(1, 9) if f"s{idx:02}" not in busy][:count]

    def connect_batch(self, entries, *, capture=None, record=False):
        # entries = (kind, location, Region | None). Nu copiem profilul individual al altei surse.
        connected, errors = [], []
        try:
            keys = self._ids(len(entries))
            model = Path(self.model_input.text().strip())
            for key, (kind, location, region) in zip(keys, entries):
                if kind == "network" and capture is None:
                    stream_url(location)
                if kind == "file" and not Path(location).is_file():
                    raise ValueError("Unul dintre fișiere nu este disponibil.")
                if kind == "camera" and any(c.source.kind == "camera" and int(c.source.location) == int(location)
                                            for c in self.cards.values()):
                    raise ValueError("Această cameră are deja un canal.")
            for key, (kind, location, region) in zip(keys, entries):
                try:
                    source = SourceConfig(key, key, kind, location)
                    auto = kind == "camera"
                    if self.configure_source:
                        kw = {"auto_start": auto} if getattr(self.configure_source, "supports_guided", False) else {}
                        self.configure_source(source, model, None, **kw)
                    if region:
                        self.readers.register(source, region, capture.feed if capture else None)
                        self.locked.add(key)
                        self.labels[key] = "Meet live" if capture else "Înregistrare · zonă"
                    self.engine.add_source(source)
                    card = self.add_card(source)
                    card.auto_reference = auto
                    card.model_path, card.profile_path = str(model), ""
                    self.select_card(self.tabs.currentIndex())
                    if capture:
                        self.live[key] = capture
                    if record and region:
                        self._recording_request.add(key)
                    try:
                        self.engine.start_source(key)
                    finally:
                        self._recording_request.discard(key)
                    connected.append(key)
                except (ValueError, OSError, RuntimeError, TypeError, KeyError) as exc:
                    self.live.pop(key, None)
                    self.clear_channel(key)
                    if key in self.cards:
                        self.tabs.setCurrentWidget(self.cards[key])
                        super().remove_source()
                    elif key in getattr(self.engine, "sources", {}):
                        self.engine.remove_source(key)
                    errors.append(f"{key} · {exc}")
        except (ValueError, OSError, TypeError) as exc:
            errors.append(str(exc))
        if capture:
            if connected:
                capture.failed.connect(lambda msg: self.capture_error(capture, msg))
                capture.delivering = True
            else:
                capture.stop()
                capture.deleteLater()
        if connected:
            self.grid_button.setChecked(True)
            self.sync_wall()
        if errors:
            self.error(" / ".join(errors))
        else:
            self.message_label.clear()
        return connected

    def files(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Selectează unul sau mai multe videoclipuri", "",
                                                 "Video (*.mp4 *.avi *.mov *.mkv *.webm *.m4v)")
        if paths:
            self.connect_batch([("file", str(Path(name).resolve()), None) for name in paths])

    def camera(self):
        index, ok = QInputDialog.getInt(self, "Conectează o cameră",
                                        "Indexul camerei locale (de obicei 0). Calibrarea pornește automat.", 0, 0, 255)
        if ok:
            self.connect_batch([("camera", str(index), None)])

    def network(self):
        links, ok = QInputDialog.getMultiLineText(self, "Conectează fluxuri",
            "Câte un URL video direct RTSP(S) sau HTTP(S) pe rând, fără parole sau tokenuri.\n"
            "Pentru Meet folosește butonul dedicat.")
        if ok:
            values = [x.strip() for x in links.splitlines() if x.strip()]
            if not values or len(set(values)) != len(values):
                self.error("Introdu adrese video distincte.")
                return
            self.connect_batch([("network", x, None) for x in values])

    def meet(self):
        if len(self.cards) >= 4:
            self.error("Toate cele 4 canale sunt ocupate. Elimină o sursă din Detalii.")
            return
        dialog = MeetDialog(self, 4-len(self.cards))
        try:
            if dialog.exec() == QDialog.DialogCode.Accepted and dialog.confirm.isChecked() and dialog.canvas.regions:
                cap = dialog.detach()
                if cap or dialog.path:
                    # Token intern, direcționat numai către WindowReader, niciodată către OpenCV sau HTTP.
                    kind = "network" if cap else "file"
                    location = "window:" + uuid4().hex if cap else dialog.path
                    self.connect_batch([(kind, location, zone) for zone in dialog.canvas.regions], capture=cap,
                                       record=dialog.record.isChecked())
        finally:
            dialog.clear_session()
            dialog.deleteLater()

    def start_source(self):
        key = self.input_participant_id.text().strip()
        if key in self.locked:
            if key in self.cards and self.cards[key].source.kind == "file" and not self.cards[key].current_run:
                self.engine.start_source(key)
            else:
                self.error("Pentru o nouă captură Meet elimină canalul, apoi selectează din nou fereastra.")
            return
        super().start_source()

    def build_source(self):
        if self.source_kind.currentData() == "network":
            stream_url(self.input_source.text())
        return super().build_source()

    def capture_error(self, capture, message):
        for key in [k for k, owner in self.live.items() if owner is capture]:
            self.engine.stop_source(key)
            self.ends[key] = "Captură întreruptă"
        self.error(message)

    def release_live(self, key):
        cap = self.live.pop(key, None)
        if cap and cap not in self.live.values():
            cap.stop()
            cap.deleteLater()

    def clear_channel(self, key):
        self.release_live(key)
        self.locked.discard(key)
        self.labels.pop(key, None)
        self.ends.pop(key, None)
        self.readers.forget(key)

    def remove_source(self):
        key = self.source.source_id if self.source else None
        super().remove_source()
        if key:
            self.clear_channel(key)
        self.grid_button.setChecked(True)
        self.sync_wall()

    def on_status(self, event):
        card = self.cards.get(event.source_id)
        if card and event.status == Status.STARTED:
            self.sessions.begin(card.source, event.run_id, event.source_id in self._recording_request)
        ended = card and event.run_id == card.current_run and event.status in END
        super().on_status(event)
        if ended:
            data = self.sessions.rows.get(event.run_id)
            if data:
                data.finish()
            self.release_live(event.source_id)
            self.ends[event.source_id] = {Status.ERROR:"Eroare · verifică istoricul",
                                          Status.END_OF_SOURCE:"Finalizat"}.get(event.status, "Oprit")

    def stop_everything(self):
        for key, card in list(self.cards.items()):
            if card.current_run:
                self.engine.stop_source(key)
        for key in list(self.live):
            self.release_live(key)

    def closeEvent(self, event):
        self.wall_timer.stop()
        for key in list(self.live):
            self.release_live(key)
        super().closeEvent(event)
