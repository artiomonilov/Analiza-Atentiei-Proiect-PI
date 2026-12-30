"""Panou local pentru sesiuni experimentale. Fără captură sau estimare în UI."""
from pathlib import Path
import json
from urllib.parse import urlsplit

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QCheckBox, QFrame, QHBoxLayout, QLabel, QPushButton,
                               QVBoxLayout, QWidget)
from ..contracts import SourceConfig


STYLE = """
QWidget { color:#23384e; font-size:14px; }
QWidget#surface, QScrollArea, QTabWidget::pane { background:#f3f6fa; border:0; }
QLabel#heading { font-size:24px; font-weight:700; color:#102940; }
QLabel#note { color:#526984; font-size:13px; }
QLabel#guide { font-size:16px; font-weight:600; color:#11675f; }
QGroupBox, QFrame#panel, QListWidget {
    background:white; border:1px solid #dbe5ef; border-radius:12px; padding:10px;
}
QGroupBox { margin-top:14px; padding-top:16px; font-weight:600; }
QGroupBox::title { subcontrol-origin:margin; left:14px; padding:0 5px; }
QPushButton, QComboBox, QLineEdit {
    border:1px solid #cddae6; border-radius:7px; background:white;
    min-height:20px; padding:6px 11px;
}
QPushButton { font-weight:600; }
QPushButton:hover { background:#e6eff8; }
QPushButton#start { background:#087568; color:white; border-color:#087568; }
QPushButton#start:hover { background:#095e57; }
QPushButton:disabled, QPushButton#start:disabled { color:#78899b; background:#edf2f7; border-color:#dce4ee; }
QLineEdit:focus, QComboBox:focus, QPushButton:focus { border:1px solid #128775; }
QTabBar::tab { padding:9px 16px; margin-right:5px; border-radius:7px; background:#e5ecf4; }
QTabBar::tab:selected { color:white; background:#183752; font-weight:600; }
QProgressBar { border:0; border-radius:5px; text-align:center; color:#173651; background:#e6edf5; min-height:13px; }
QProgressBar::chunk { background:#73dbbd; border-radius:5px; }
QCheckBox { spacing:8px; }
"""


def validate_stream(location):
    parsed = urlsplit(location)
    if (parsed.scheme not in {"rtsp", "rtsps", "http", "https"} or not parsed.hostname
            or parsed.username is not None or parsed.password is not None or parsed.query or parsed.fragment
            or any(c.isspace() for c in location)):
        raise ValueError("Folosește un flux direct RTSP(S) sau HTTP(S) fără credențiale ori tokenuri.")
    _ = parsed.port


def read_sources(path, existing):
    """Citește o listă pentru revizuire. Deschiderea are loc doar după confirmare."""
    path = Path(path)
    if path.stat().st_size > 65536:
        raise ValueError("Lista JSON depășește 64 KB.")
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(rows, list) or not rows or len(rows) + len(existing) > 4:
        raise ValueError("Alege o listă JSON cu 1–4 surse. Limita totală este patru.")
    ids = {key.casefold() for key in existing}
    result = []
    for row in rows:
        if not isinstance(row, dict) or not all(isinstance(row.get(k), str) for k in ("id", "kind", "location")):
            raise ValueError("Fiecare canal cere id, kind și location ca șiruri de caractere.")
        name, kind, value = (row[k].strip() for k in ("id", "kind", "location"))
        if name.casefold() in ids:
            raise ValueError("ID duplicat. Alege un ID anonim unic pentru fiecare sursă.")
        ids.add(name.casefold())
        if kind == "network":
            validate_stream(value)
        elif kind == "camera":
            if not value.isdecimal() or not 0 <= int(value) <= 255:
                raise ValueError("Indexul camerei trebuie să fie în intervalul 0–255.")
        elif kind == "file":
            source = (path.parent / value).resolve()
            if not source.is_file():
                raise ValueError("Un fișier video din listă lipsește.")
            value = str(source)
        else:
            raise ValueError("Tipurile acceptate sunt file, camera și network.")
        result.append(SourceConfig(name, name, kind, value))
    return result


def decorate_card(card):
    """Rearanjează controalele existente ale sursei reale, păstrând semnalele."""
    if hasattr(card, "guide"):
        return
    root = card.layout()
    # Rândul de opțiuni este singurul sublayout din cardul original.
    old = []
    while root.count():
        old.append(root.takeAt(0))
    overlays = next(item.layout() for item in old if item.layout() is not None)
    columns = QHBoxLayout()
    columns.setSpacing(16)
    root.addLayout(columns)
    left, right = QFrame(), QFrame()
    left.setObjectName("panel")
    right.setObjectName("panel")
    columns.addWidget(left, 6)
    columns.addWidget(right, 5)
    image, summary = QVBoxLayout(left), QVBoxLayout(right)
    card.preview.setText("Adaugă un fișier sau o cameră pentru previzualizare")
    card.preview.setStyleSheet("background:#132b40;color:#deebf5;border-radius:9px;")
    card.preview.setMinimumHeight(210)
    image.addWidget(card.preview, 1)
    image.addWidget(card.progress)
    image.addLayout(overlays)
    card.guide = QLabel("Alege sursa și pornește analiza.")
    card.guide.setObjectName("guide")
    card.guide.setWordWrap(True)
    card.orientation_label.setText("Orientare vizuală    —")
    card.orientation_label.setStyleSheet("color:#183752;font-size:17px;font-weight:bold;")
    card.orientation_explanation.setText("Indicele arată apropierea de poziția de referință. Atenția la curs rămâne necunoscută.")
    card.orientation_explanation.setObjectName("note")
    for widget in (card.orientation_label, card.guide, card.orientation_trend, card.orientation_explanation):
        summary.addWidget(widget)
    summary.addStretch()
    toggle = QCheckBox("Detalii tehnice și predicții")
    root.addWidget(toggle)
    for item in (card.orientation_details, card.status_label, card.quality_label, card.head_label,
                 card.eye_label, card.temporal_label, card.result_label, card.interval_label):
        root.addWidget(item)
        item.hide()
        toggle.toggled.connect(item.setVisible)


def guidance(card):
    """Rezumatul stării curente. Nicio valoare veche nu devine scorul unei surse oprite."""
    if not card.current_run:
        return "Sursă oprită", "—"
    feature = card.latest
    if feature is None or feature.run_id != card.current_run or card.orientation_pending:
        return "Aștept date de la sursă…", "—"
    item = feature.visual_orientation
    if item is None:
        return "Geometrie indisponibilă", "—"
    if feature.association_status == "calibration_target_lost":
        return "Profil incompatibil. Repornește cu profilul potrivit sau fără profil.", "—"
    if item.calibration_status == "INVALIDATED":
        return "Sursa sau fața urmărită s-a schimbat. Recalibrează.", "—"
    if item.calibration_status == "REJECTED":
        return item.reason, "—"
    if item.calibration_status == "COLLECTING":
        if not item.parameters.guided_calibration:
            return item.reason, "—"
        target = item.parameters.calibration_seconds
        if item.calibration_valid_ms >= 1000 * target:
            return (item.reason if card.source.kind == "camera" else "Caut un interval stabil…"), "—"
        hint = "Privește centrul ecranului" if card.source.kind == "camera" else "Caut o poziție stabilă"
        if feature.association_status != "matched":
            hint = "Aștept o singură față vizibilă"
        return f"{hint} · {item.calibration_valid_ms/1000:.1f} / {target:g} s valide", "—"
    if item.reference is None:
        return "Alege momentul de referință și apasă Calibrează.", "—"
    if feature.association_status != "matched":
        return "Fața nu este vizibilă clar. Referința este păstrată.", "—"
    if item.status in {"INVALID_TIMESTAMP", "CAPACITY_LIMIT"}:
        return item.reason, "—"
    if item.visual_orientation_score is None:
        need = max(item.parameters.min_valid_seconds, item.window_seconds * item.parameters.min_coverage)
        if item.valid_seconds >= need and item.valid_samples < item.parameters.min_samples:
            return f"Calibrat · {item.valid_samples} / {item.parameters.min_samples} observații utile", "—"
        return f"Calibrat · {item.valid_seconds:.1f} / {need:g} s valide pentru estimare", "—"
    return (f"Calibrat · {item.coverage:.0%} acoperire în ultimele {item.window_seconds:g} s",
            f"{item.visual_orientation_score:.0f} / 100")


class CompactWindow(QWidget):
    """Fereastră independentă de minimizarea părintelui. Fără cadre și nume."""
    restore_requested = Signal()

    def __init__(self):
        super().__init__(None, Qt.WindowType.Window | Qt.WindowType.WindowStaysOnTopHint)
        self.setWindowTitle("Orientare vizuală")
        self.setObjectName("surface")
        self.setStyleSheet(STYLE)
        self.resize(372, 200)
        layout = QVBoxLayout(self)
        heading = QLabel("Orientare vizuală")
        heading.setObjectName("heading")
        layout.addWidget(heading)
        layout.addWidget(QLabel("Aliniere față de referință · scară 0–100"))
        self.rows = []
        for _ in range(4):
            row = QFrame()
            row.setObjectName("panel")
            box = QHBoxLayout(row)
            caption, value = QLabel(), QLabel()
            caption.setWordWrap(True)
            caption.setTextFormat(Qt.TextFormat.PlainText)
            value.setObjectName("guide")
            box.addWidget(caption, 1)
            box.addWidget(value)
            self.rows.append((row, caption, value))
            layout.addWidget(row)
        self.restore = QPushButton("Revino la sesiune")
        self.restore.clicked.connect(self.restore_requested.emit)
        layout.addWidget(self.restore)

    def sync(self, entries):
        for index, (row, caption, value) in enumerate(self.rows):
            row.setVisible(index < len(entries))
            if index < len(entries):
                key, state, score = entries[index]
                caption.setText(key + "  ·  " + state)
                value.setText(score)
