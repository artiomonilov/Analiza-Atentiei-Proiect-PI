"""Interfața P3 Ema cu motor injectat; fără captură sau inferență în widgeturi."""
from collections import deque
from dataclasses import asdict
from pathlib import Path
import shutil
import json

from time import monotonic

from PySide6.QtCore import QEvent, QTimer, Qt, Slot
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout, QGroupBox,
                              QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                              QMainWindow, QMessageBox, QPlainTextEdit, QPushButton, QScrollArea,
                              QTabWidget, QVBoxLayout, QWidget)

from .studio import CompactWindow, STYLE, decorate_card, guidance, read_sources, validate_stream

from ..contracts import PredictionResult, SourceConfig, SourceStatusEvent, Status
from .history import ResultHistory
from .source_card import SourceCard


class MainWindow(QMainWindow):
    """Formularul Ema și carduri per sursă; motorul rămâne în P2."""
    def __init__(self, engine, *, mode="demo", configure_source=None, output_root=None,
                 model_path=None, calibration_path=None):
        super().__init__()
        if mode not in {"real", "demo"}: raise ValueError("Mod UI invalid")
        self.engine, self.mode, self.configure_source = engine, mode, configure_source
        self.output_root = Path(output_root or "artifacts/ui-runs").resolve()
        self.cards, self.dashboards = {}, []
        self.history, self.geometry_history = ResultHistory(), deque(maxlen=2000)
        self._closing = self._allow_close = False
        self.setWindowTitle("Analiza Atentiei si Angajamentul Audientei - P1 / P2 / P3")
        self.resize(1050, 1000)
        root, scroll = QWidget(), QScrollArea()
        scroll.setWidgetResizable(True); scroll.setWidget(root); self.setCentralWidget(scroll)
        layout = QVBoxLayout(root)
        self.banner = QLabel("MOD REAL — analiză geometrică locală; fără scor de atenție" if mode == "real" else "SIMULARE — fără analiză AI reală")
        self.banner.setStyleSheet("background:#e3d7fa;color:#312247;padding:12px;font-weight:bold;" if mode == "real" else "background:#ffdc86;color:#292318;padding:12px;font-weight:bold;")
        self.compact = None
        self._freshness = {}
        if mode == "real":
            self.resize(1160, 840)
            self.setWindowTitle("Laborator video · Orientare vizuală")
            root.setObjectName("surface")
            root.setStyleSheet(STYLE)
            layout.setContentsMargins(22, 16, 22, 16)
            layout.setSpacing(10)
            bar = QHBoxLayout()
            title = QLabel("Sesiune video")
            title.setObjectName("heading")
            bar.addWidget(title)
            bar.addStretch()
            self.show_form = QCheckBox("Configurare")
            self.show_form.setChecked(True)
            self.pin = QCheckBox("Listă la minimizare")
            self.pin.setToolTip("Pe ecran vor rămâne doar ID-urile anonime și orientarea vizuală.")
            self.batch = QPushButton("Importă lista JSON")
            self.batch.clicked.connect(self.import_list)
            for element in (self.show_form, self.pin, self.batch):
                bar.addWidget(element)
            layout.addLayout(bar)
            self.banner.setText("MOD REAL    /    Analiză locală    ·    Un singur participant pe fiecare canal    ·    Maximum 4 surse")
            self.banner.setStyleSheet("background:#d8f2eb;color:#105c55;padding:9px;border-radius:7px;font-weight:600;")
        layout.addWidget(self.banner)
        self.model_label = QLabel("Model de angajament indisponibil (MODEL_UNAVAILABLE). Poți analiza orientarea vizuală." if mode == "real" else "Predictor SIMULARE")
        self.model_label.setWordWrap(True); self.model_label.setTextFormat(Qt.TextFormat.PlainText)
        self.model_label.setObjectName("note")
        layout.addWidget(self.model_label)
        self.form_box = QGroupBox("Configurarea sursei")
        form = QFormLayout(self.form_box)
        self.input_participant_id = QLineEdit("S01" if mode == "real" else "P01")
        self.input_display_name = QLineEdit("Sursa 1" if mode == "real" else "Participant sintetic")
        self.source_kind = QComboBox()
        for text, kind in (("Fișier video", "file"), ("Cameră — index explicit", "camera"), ("Flux de rețea", "network")) if mode == "real" else (("SIMULARE", "demo"),):
            self.source_kind.addItem(text, kind)
        self.input_source = QLineEdit("" if mode == "real" else "demo")
        self.browse_button = QPushButton("Alege fișier…")
        self.browse_button.clicked.connect(self.browse_media)
        row = QHBoxLayout(); row.addWidget(self.input_source); row.addWidget(self.browse_button)
        form.addRow("ID anonim al sursei:", self.input_participant_id)
        form.addRow("Nume afișat:", self.input_display_name)
        form.addRow("Tip:", self.source_kind)
        form.addRow("Cale, index sau URL:", row)
        self.model_input = QLineEdit(str(model_path or "models/face_landmarker.task"))
        self.calibration_input = QLineEdit(str(calibration_path or ""))
        if mode == "real":
            for label, field, pattern in (("Model MediaPipe local:", self.model_input, "Model (*.task)"),
                                          ("Profil individual opțional:", self.calibration_input, "Profil (*.json)")):
                line = QHBoxLayout(); line.addWidget(field)
                button = QPushButton("Alege…")
                button.clicked.connect(lambda _=False, edit=field, filt=pattern: self.browse_path(edit, filt))
                line.addWidget(button); form.addRow(label, line)
            form.addRow(QLabel("Folosește înregistrări autorizate și un nume anonim. Numele afișat nu este exportat."))
            self.show_form.toggled.connect(self.form_box.setVisible)
            self.auto_reference = QCheckBox("Calibrare la pornire · privește centrul ecranului. Prima poziție stabilă devine reper.")
            self.auto_reference.setToolTip("La cameră, privește centrul ecranului. La fișier sau flux, activează doar dacă începutul este un reper cunoscut.")
            form.addRow(self.auto_reference)
            self.source_kind.currentIndexChanged.connect(
                lambda _: self.auto_reference.setChecked(self.source_kind.currentData() == "camera"))
            self.input_source.setPlaceholderText("Cale, index de cameră sau URL de flux direct")
        layout.addWidget(self.form_box)
        controls = QHBoxLayout()
        self.start_button, self.stop_button, self.remove_button = QPushButton("Pornește"), QPushButton("Oprește"), QPushButton("Elimină sursa")
        self.orientation_calibrate_button = QPushButton("Calibrează referința vizuală")
        self.orientation_calibrate_button.clicked.connect(self.calibrate_orientation)
        self.orientation_calibrate_button.setVisible(mode == "real")
        self.start_button.clicked.connect(self.start_source)
        self.stop_button.clicked.connect(self.stop_source)
        self.remove_button.clicked.connect(self.remove_source)
        self.start_button.setObjectName("start")
        if mode == "real":
            self.orientation_calibrate_button.setText("Calibrează")
            self.orientation_calibrate_button.setToolTip("Înlocuiește referința sursei selectate. Datele vechi nu intră în noua estimare.")
        self.stop_button.setEnabled(False)
        for button in (self.start_button, self.stop_button, self.remove_button): controls.addWidget(button)
        controls.addWidget(self.orientation_calibrate_button)
        layout.addLayout(controls)
        self.message_label = QLabel("")
        self.message_label.setStyleSheet("color:#9b2359;"); self.message_label.setWordWrap(True)
        self.message_label.setTextFormat(Qt.TextFormat.PlainText); layout.addWidget(self.message_label)
        self.tabs, self.empty_card = QTabWidget(), SourceCard()
        self.tabs.addTab(self.empty_card, "Sursă neconfigurată")
        self.tabs.currentChanged.connect(self.select_card); layout.addWidget(self.tabs)
        exports = QHBoxLayout()
        self.export_button = QPushButton("Export CSV P1 (istoric recent)")
        self.export_geometry_button = QPushButton("Export măsurători și evenimente")
        self.dashboard_button = QPushButton("Deschide în dashboard")
        self.export_button.clicked.connect(self.export_history)
        self.export_geometry_button.clicked.connect(self.export_geometry)
        self.dashboard_button.clicked.connect(self.open_dashboard)
        for button in (self.export_button, self.export_geometry_button, self.dashboard_button): exports.addWidget(button)
        layout.addLayout(exports)
        layout.addWidget(QLabel("Istoric recent · dublu clic pentru măsurători / detalii · datele complete sunt în CSV"))
        self.history_list = QListWidget(); self.history_list.setMaximumHeight(155); layout.addWidget(self.history_list)
        self.history_list.itemDoubleClicked.connect(self.show_history_details)
        self.engine.result_ready.connect(self.on_result)
        self.engine.status_changed.connect(self.on_status)
        self.engine.shutdown_finished.connect(self.finish_close, Qt.ConnectionType.QueuedConnection)
        if hasattr(engine, "geometry_ready"): engine.geometry_ready.connect(self.on_geometry)
        if hasattr(engine, "model_status_changed"): engine.model_status_changed.connect(self.on_model_status)
        if hasattr(engine, "run_finished"): engine.run_finished.connect(self.on_run_finished)
        if mode == "demo":
            source = SourceConfig(source_id="P01", display_name="Participant sintetic", kind="demo")
            self.engine.add_source(source); self.add_card(source)
        if mode == "real":
            decorate_card(self.empty_card)
            self.export_button.setText("Exportă istoricul CSV")
            self.dashboard_button.setText("Deschide raportul")
            self.compact = CompactWindow()
            self.compact.restore_requested.connect(self.restore_main)
            self.guide_timer = QTimer(self)
            self.guide_timer.timeout.connect(self.update_guides)
            self.guide_timer.start(250)
        self.preview_timer = QTimer(self); self.preview_timer.setInterval(50)
        self.preview_timer.timeout.connect(self.refresh_preview); self.preview_timer.start()
        self.input_participant_id.textChanged.connect(self.update_controls)
        self.update_controls()

    def update_guides(self):
        if self._closing or self.compact is None:
            return
        entries = []
        now = monotonic()
        for key, card in self.cards.items():
            marker = (card.current_run, card.last_frame)
            previous, since = self._freshness.get(key, (None, now))
            if previous != marker:
                since = now
            self._freshness[key] = marker, since
            state, score = guidance(card)
            if card.current_run and now - since > 3:
                state, score = "Aștept cadre noi…", "—"
            if not card.current_run and card.last_run:
                state = "Rulare încheiată. Consultă istoricul pentru rezultate."
            card.guide.setText(state)
            card.orientation_label.setText("Orientare vizuală    " + score)
            entries.append((key, state, score))
        if self.compact.isVisible():
            self.compact.sync(entries)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange and getattr(self, "compact", None):
            QTimer.singleShot(0, self.sync_minimized)

    def sync_minimized(self):
        if self._closing or self.compact is None:
            return
        if self.isMinimized() and self.pin.isChecked() and self.cards:
            self.compact.show()
            self.update_guides()
        else:
            self.compact.hide()

    def restore_main(self):
        self.compact.hide()
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def import_list(self):
        if self._closing or self.mode != "real":
            return
        filename, _ = QFileDialog.getOpenFileName(self, "Alege lista canalelor", "", "JSON (*.json)")
        if not filename:
            return
        try:
            sources = read_sources(filename, self.cards)
        except (OSError, ValueError, TypeError, RecursionError) as exc:
            self.error(str(exc))
            return
        summary = "\n".join(f"{src.source_id}  ·  {src.kind}  ·  {src.location}" for src in sources)
        dialog = QMessageBox(self)
        dialog.setWindowTitle("Pornește canalele")
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setText("Pornești aceste surse autorizate, fără profil individual?\n\n" + summary)
        dialog.setInformativeText("Calibrarea începe automat doar la camere. Pentru celelalte canale alegi momentul din fila fiecăruia.")
        dialog.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel)
        dialog.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if dialog.exec() != QMessageBox.StandardButton.Yes or self._closing:
            return
        model = self.model_input.text()
        errors = []
        for source in sources:
            self.source_kind.setCurrentIndex(self.source_kind.findData(source.kind))
            self.auto_reference.setChecked(source.kind == "camera")
            self.input_participant_id.setText(source.source_id)
            self.input_display_name.setText(source.display_name)
            self.input_source.setText(source.location)
            self.model_input.setText(model)
            self.calibration_input.clear()
            self.start_source()
            if self.message_label.text():
                errors.append(source.source_id + " · " + self.message_label.text())
        if errors:
            self.error(" / ".join(errors))

    @property
    def card(self): return self.tabs.currentWidget() or self.empty_card
    @property
    def source(self): return self.card.source
    @property
    def current_run(self): return self.card.current_run
    @property
    def preview(self): return self.card.preview
    @property
    def status_label(self): return self.card.status_label
    @property
    def result_label(self): return self.card.result_label
    @property
    def interval_label(self): return self.card.interval_label

    def log(self, text, details=None):
        item = QListWidgetItem(text)
        if details is not None: item.setData(Qt.ItemDataRole.UserRole, details)
        self.history_list.addItem(item)
        while self.history_list.count() > 500: self.history_list.takeItem(0)
        self.history_list.scrollToBottom()

    def show_history_details(self, item):
        details = item.data(Qt.ItemDataRole.UserRole)
        dialog = QDialog(self)
        dialog.setWindowTitle("Înregistrare istoric — null înseamnă date indisponibile")
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.resize(650, 600)
        layout = QVBoxLayout(dialog)
        text = QPlainTextEdit()
        text.setReadOnly(True)
        text.setPlainText(json.dumps(details, indent=2, ensure_ascii=False) if details is not None else item.text())
        layout.addWidget(text)
        dialog.show()
        return dialog

    def error(self, message):
        self.message_label.setText(message); self.log("EROARE · " + message)

    def browse_path(self, edit, pattern):
        path, _ = QFileDialog.getOpenFileName(self, "Alege fișier local", "", pattern)
        if path: edit.setText(path)

    def browse_media(self):
        if self.mode == "real": self.browse_path(self.input_source, "Video (*.mp4 *.avi *.mov *.mkv *.webm *.m4v);;Toate fișierele (*.*)")

    def build_source(self):
        kind, location = self.source_kind.currentData(), self.input_source.text().strip()
        if kind not in ({"demo"} if self.mode == "demo" else {"file", "camera", "network"}): raise ValueError("Tip de sursă nepermis în acest mod")
        if kind == "network":
            validate_stream(location)
        if kind == "file":
            if not Path(location).is_file(): raise ValueError("Selectează un fișier video existent")
            location = str(Path(location).resolve())
        if kind == "camera" and (not location.isdecimal() or not 0 <= int(location) <= 255):
            raise ValueError("Camera necesită un index între 0 și 255; disponibilitatea se verifică la Start")
        return SourceConfig(source_id=self.input_participant_id.text().strip(),
                            display_name=self.input_display_name.text().strip(), kind=kind,
                            location=location if kind != "demo" else "")

    def add_card(self, source):
        if not self.cards:
            card = self.empty_card; self.tabs.setTabText(0, source.source_id)
        else:
            card = SourceCard(); self.tabs.addTab(card, source.source_id)
        if self.mode == "real":
            decorate_card(card)
        card.source = source; self.cards[source.source_id] = card
        self.tabs.setCurrentWidget(card)
        return card

    def select_card(self, _index):
        if self.source:
            self.input_participant_id.setText(self.source.source_id)
            self.input_display_name.setText(self.source.display_name)
            self.input_source.setText(self.source.location or "demo")
            self.source_kind.setCurrentIndex(self.source_kind.findData(self.source.kind))
            if self.mode == "real" and self.card.model_path is not None:
                self.auto_reference.setChecked(getattr(self.card, "auto_reference", False))
                self.model_input.setText(self.card.model_path)
                self.calibration_input.setText(self.card.profile_path or "")
        self.update_controls()

    def update_controls(self):
        running = bool(self.current_run)
        target = self.cards.get(self.input_participant_id.text().strip())
        self.start_button.setEnabled(not self._closing and not (target and target.current_run))
        self.stop_button.setEnabled(not self._closing and running)
        self.remove_button.setEnabled(not self._closing and self.source is not None)
        self.orientation_calibrate_button.setEnabled(not self._closing and running and self.mode == "real"
                                                     and hasattr(self.engine, "calibrate_visual_orientation"))

    @Slot()
    def calibrate_orientation(self):
        if self._closing or not self.source or not self.current_run: return
        method = getattr(self.engine, "calibrate_visual_orientation", None)
        if method and method(self.source.source_id, self.current_run):
            self.card.begin_orientation_calibration()
            self.message_label.setText("Cerere trimisă. Menține poziția aleasă până la confirmarea calibrării.")
        else:
            self.error("Rularea nu mai este activă sau nu permite calibrarea vizuală.")

    @Slot()
    def start_source(self):
        if self._closing: return
        try:
            source = self.build_source(); card = self.cards.get(source.source_id)
            if card is None and len(self.cards) >= 4: raise ValueError("Maximum 4 surse în această interfață")
            if card and card.current_run: raise ValueError("Oprește sursa înainte de a-i schimba configurația")
            model_text, profile_text = self.model_input.text().strip(), self.calibration_input.text().strip()
            auto = self.mode == "real" and self.auto_reference.isChecked()
            if self.configure_source:
                kwargs = {"auto_start": auto} if getattr(self.configure_source, "supports_guided", False) else {}
                self.configure_source(source, Path(model_text), Path(profile_text) if profile_text else None, **kwargs)
            if getattr(self.engine, "sources", {}).get(source.source_id) != source: self.engine.add_source(source)
            card = card or self.add_card(source); card.source = source
            card.auto_reference = auto
            card.model_path, card.profile_path = model_text, profile_text
            self.tabs.setCurrentWidget(card)
            self.message_label.clear(); self.engine.start_source(source.source_id)
            if self.mode == "real":
                self.show_form.setChecked(False)
        except (OSError, RuntimeError, ValueError, KeyError, TypeError) as error:
            self.error(str(error)); self.update_controls()

    @Slot()
    def stop_source(self):
        if self.source: self.engine.stop_source(self.source.source_id)

    @Slot()
    def remove_source(self):
        card, source = self.card, self.source
        if source is None: return
        self.engine.remove_source(source.source_id); self.cards.pop(source.source_id, None)
        if self.configure_source and hasattr(self.configure_source, "forget"):
            self.configure_source.forget(source.source_id)
        self._freshness.pop(source.source_id, None)
        self.tabs.removeTab(self.tabs.indexOf(card)); card.deleteLater()
        if not self.cards:
            self.empty_card = SourceCard(); self.tabs.addTab(self.empty_card, "Sursă neconfigurată")
            if self.mode == "real":
                decorate_card(self.empty_card)
                self.show_form.setChecked(True)
        self.update_controls()

    @Slot(object)
    def on_status(self, event: SourceStatusEvent):
        card = self.cards.get(event.source_id)
        if card is None or self._closing: return
        if event.status == Status.STARTED: card.reset_run(event.run_id)
        elif card.current_run != event.run_id: return
        card.status_label.setText(f"{event.status}: {event.message}")
        self.log(f"{event.source_id} · {event.run_id[:8]} · {event.status} · {event.message}")
        if event.status in {Status.STOPPED, Status.REMOVED, Status.END_OF_SOURCE, Status.ERROR}:
            if card is self.card: self.message_label.clear()
            if event.status == Status.END_OF_SOURCE:
                self.refresh_card(card); card.progress.setRange(0, 100); card.progress.setValue(100); card.progress.setFormat("Terminat · EOF")
                if card.latest and card.latest.visual_orientation and card.latest.visual_orientation.calibration_status == "COLLECTING":
                    value = card.latest.visual_orientation
                    card.orientation_details.setText(
                        f"Cap: N/A / 1 · Ochi: N/A / 1 · Acoperire: {value.coverage * 100:.1f}% din {value.window_seconds:g} s\n"
                        "Rulare încheiată înainte de obținerea referinței. Indice N/A. Repornește și calibrează pe suficiente cadre cu față observabilă.")
            else:
                card.progress.setRange(0, 100); card.progress.setFormat("Oprit / eroare · export parțial")
                card.packet = card.features = None; card.image = card.image.__class__()
                card.preview.clear(); card.preview.setText("Oprit — măsurătorile afișate aparțin ultimului cadru analizat")
                card.clear_orientation()
            card.current_run = None
            self.update_guides()
        self.update_controls()

    @Slot(object)
    def on_model_status(self, status):
        if self.mode == "real" and status["status"] == "MODEL_UNAVAILABLE":
            self.model_label.setText("Model de angajament indisponibil (MODEL_UNAVAILABLE). Analiza orientării vizuale continuă.")
            return
        tag = "SIMULARE" if status.get("is_demo") else "REAL"
        self.model_label.setText(f"P1 {tag}: {status['status']}" + (" — N/A; geometria continuă" if status['status'] == "MODEL_UNAVAILABLE" else ""))

    @Slot(object)
    def on_result(self, result: PredictionResult):
        card = self.cards.get(result.source_id)
        if self._closing or card is None or result.run_id != card.current_run: return
        if result.is_demo != (self.mode == "demo"):
            self.error("Rezultat cu marcaj REAL/DEMO incompatibil; ignorat"); return
        if not self.history.add(result): return
        tag = "SIMULARE" if result.is_demo else "REAL"
        levels = ", ".join(f"{name}: nivel {value}" for name, value in (result.levels or {}).items()) or "N/A"
        card.result_label.setText(f"Angajament P1 {tag}: {levels} · {result.status}")
        interval = f"{result.window_start_s:.2f}–{result.window_end_s:.2f} s"
        card.interval_label.setText(f"Interval P1: {interval} · track {result.track_id if result.track_id is not None else 'N/A'} · separat de cadrul curent")
        self.log(f"P1 {tag} · {result.source_id} · cererea {result.request_id} · {interval} · {result.status} · {levels} · {result.error_message or ''}", asdict(result))

    def record_geometry(self, card, features):
        if features.frame_index <= card.last_logged_frame: return
        card.last_logged_frame = features.frame_index
        details = {"source_id": features.source_id, "run_id": features.run_id,
                   "association_status": features.association_status,
                   "measurement": asdict(features.measurement),
                   "visual_orientation": features.visual_orientation.to_dict() if features.visual_orientation else None}
        self.geometry_history.append(details)
        self.log(f"GEOMETRIE · {features.source_id} · cadru {features.frame_index} · {features.timestamp_ms} ms · {features.association_status}", details)

    @Slot(object)
    def on_geometry(self, features):
        card = self.cards.get(features.source_id)
        if self._closing or card is None or features.run_id != card.current_run: return
        self.refresh_card(card)
        if (card.packet is None or card.packet.frame_id == features.frame_index) and card.accept_features(features):
            self.record_geometry(card, features)
        if hasattr(self.engine, "take_latest_features"): self.engine.take_latest_features(features.source_id)

    def refresh_card(self, card):
        if not card.source or not card.current_run: return
        if self.mode == "real" and hasattr(self.engine, "take_latest_analysis_preview"):
            bundle = self.engine.take_latest_analysis_preview(card.source.source_id)
            if bundle is not None and card.set_preview(bundle.packet, bundle.features, bundle.total_frames):
                self.record_geometry(card, bundle.features)
        else:
            packet = self.engine.take_latest_preview(card.source.source_id)
            if packet is not None: card.set_preview(packet)

    @Slot()
    def refresh_preview(self):
        if not self._closing:
            for card in self.cards.values(): self.refresh_card(card)

    @Slot(object)
    def on_run_finished(self, outcome):
        card = self.cards.get(outcome["source_id"])
        if card:
            card.finished_runs.append(outcome["run_id"])
            if outcome["error"]: self.error(f"{outcome['source_id']} · rularea {outcome['run_id'][:8]}: {outcome['error']}")

    def completed_directory(self):
        card = self.card
        if not card.source or card.last_run not in card.finished_runs: raise ValueError("Așteaptă finalizarea exportului după Stop/EOF")
        directory = self.output_root / card.source.source_id / card.last_run
        if not (directory / "measurements.csv").is_file(): raise ValueError("Nu există export geometric pentru această rulare")
        return directory

    def export_history(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export istoric P1 recent", "p1-history.csv", "CSV (*.csv)")
        if path:
            try: self.history.export_csv(path)
            except (OSError, ValueError) as error: self.error(str(error))

    def export_geometry_to(self, destination):
        source = self.completed_directory(); target = Path(destination) / source.parent.name / source.name
        if target.resolve().is_relative_to(source.resolve()): raise ValueError("Alege un director diferit de rularea originală")
        shutil.copytree(source, target)
        return target

    def export_geometry(self):
        try:
            self.completed_directory()
            destination = QFileDialog.getExistingDirectory(self, "Director pentru exporturile existente")
            if destination: self.message_label.setText("Exportat: " + str(self.export_geometry_to(destination)))
        except (OSError, ValueError) as error: self.error(str(error))

    def open_dashboard(self):
        try:
            directory = self.completed_directory()
            from ..dashboard_data import DashboardSession
            from .experimental_dashboard import ExperimentalDashboard
            dashboard = ExperimentalDashboard(self.output_root / "dashboard-sessions")
            dashboard.add_session(DashboardSession.from_csv(directory / "measurements.csv", "D01"))
            dashboard.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            dashboard.destroyed.connect(lambda: self.dashboards.remove(dashboard) if dashboard in self.dashboards else None)
            self.dashboards.append(dashboard); dashboard.show()
            return dashboard
        except (OSError, ValueError) as error: self.error(str(error))

    def closeEvent(self, event):
        if self.compact is not None:
            self.guide_timer.stop()
            self.compact.close()
        if self._allow_close or self.engine.is_shutdown:
            self.preview_timer.stop()
            for dashboard in self.dashboards[:]: dashboard.close()
            for dialog in self.findChildren(QDialog): dialog.close()
            event.accept(); return
        event.ignore(); self._closing = True; self.form_box.setEnabled(False); self.update_controls()
        self.message_label.setText("Se închid cooperativ lucrătorii și exporturile…"); self.engine.shutdown()

    @Slot()
    def finish_close(self):
        if self._closing: self._allow_close = True; self.close()
