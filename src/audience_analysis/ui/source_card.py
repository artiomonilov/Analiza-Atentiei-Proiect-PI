"""Prezentare Qt: fără captură, inferență sau calcul de caracteristici."""
import math
from collections import deque

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QProgressBar, QVBoxLayout, QWidget
from .orientation_trend import OrientationTrend


def number(value, decimals=3):
    return f"{value:.{decimals}f}" if isinstance(value, (int, float)) and math.isfinite(value) else "N/A"


class SourceCard(QWidget):
    def __init__(self):
        super().__init__()
        self.source = None
        self.model_path = self.profile_path = None
        self.current_run = self.last_run = None
        self.last_frame = -1
        self.last_logged_frame = -1
        self.latest = None
        self.orientation_pending = False
        self.orientation_previous_reference = None
        self.packet = self.features = None
        self.rendered_key = None
        self.finished_runs = deque(maxlen=100)
        self.image = QImage()
        layout = QVBoxLayout(self)
        self.preview = QLabel("Alege o sursă și apasă Pornește")
        self.preview.setMinimumSize(320, 180)
        self.preview.setMaximumHeight(330)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setStyleSheet("background:#171526;color:#e8e4f5;border-radius:6px;")
        layout.addWidget(self.preview, 1)
        overlays = QHBoxLayout()
        self.show_contour = QCheckBox("Contur facial aproximativ")
        self.show_eyes = QCheckBox("Punctele ochilor și irisurilor")
        for box in (self.show_contour, self.show_eyes):
            box.setChecked(True)
            box.toggled.connect(self.render)
            overlays.addWidget(box)
        layout.addLayout(overlays)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        layout.addWidget(self.progress)
        self.status_label = QLabel("Pregătit")
        self.quality_label = QLabel("Calitate: N/A")
        self.head_label = QLabel("Yaw / Pitch / Roll: N/A")
        self.eye_label = QLabel("EAR și irisuri: N/A")
        self.temporal_label = QLabel("Caracteristici temporale: N/A")
        self.result_label = QLabel("Angajament P1: N/A")
        self.interval_label = QLabel("Interval P1: N/A · separat de cadrul curent")
        for label in (self.status_label, self.quality_label, self.head_label, self.eye_label,
                      self.temporal_label, self.result_label, self.interval_label):
            label.setWordWrap(True)
            label.setTextFormat(Qt.TextFormat.PlainText)
            layout.addWidget(label)
        self.orientation_label = QLabel("Indice experimental de orientare vizuală: N/A")
        self.orientation_label.setStyleSheet("color:#834bc4;font-weight:bold;font-size:15px;")
        self.orientation_details = QLabel("Calibrează explicit referința într-o poziție neutră, cu ochii deschiși.")
        self.orientation_explanation = QLabel("Aliniere geometrică față de referință. Nu este probabilitate sau măsură validată a atenției.")
        for index, label in enumerate((self.orientation_label, self.orientation_details, self.orientation_explanation)):
            label.setWordWrap(True); label.setTextFormat(Qt.TextFormat.PlainText); layout.insertWidget(index, label)
        self.orientation_trend = OrientationTrend()
        layout.insertWidget(3, self.orientation_trend)

    def reset_run(self, run):
        self.current_run = self.last_run = run
        self.last_frame = -1
        self.last_logged_frame = -1
        self.latest = None
        self.packet = self.features = None
        self.rendered_key = None
        self.image = QImage()
        self.preview.clear()
        self.preview.setText("Inițializare model / sursă…")
        self.progress.setRange(0, 0)
        self.clear_orientation()
        for label, text in ((self.head_label, "Yaw / Pitch / Roll: N/A"), (self.eye_label, "EAR și irisuri: N/A"),
                            (self.quality_label, "Calitate: N/A"), (self.temporal_label, "Caracteristici temporale: N/A"),
                            (self.result_label, "Angajament P1: N/A"), (self.interval_label, "Interval P1: N/A")):
            label.setText(text)

    def clear_orientation(self):
        self.orientation_pending = False
        if hasattr(self, "guide"):
            self.orientation_label.setText("Orientare vizuală    —")
        else:
            self.orientation_label.setText("Indice experimental de orientare vizuală: N/A")
        self.orientation_details.setText("Referință necalibrată pentru această rulare.")
        self.orientation_trend.clear()

    def begin_orientation_calibration(self):
        previous = self.latest.visual_orientation if self.latest is not None else None
        self.clear_orientation()
        self.orientation_pending = True
        self.orientation_previous_reference = previous.reference.reference_id if previous is not None and previous.reference else None
        self.orientation_details.setText("Se așteaptă începerea calibrării referinței.")

    def show_orientation(self, result):
        if result is None:
            self.clear_orientation(); return
        if self.orientation_pending:
            changed = result.reference and result.reference.reference_id != self.orientation_previous_reference
            if result.calibration_status in {"COLLECTING", "REJECTED", "INVALIDATED"} or changed:
                self.orientation_pending = False
            else:
                return  # Nu reapare scorul vechii referințe după click, dintr-un cadru încă în tranzit.
        value = number(result.visual_orientation_score, 1)
        # În vizualizarea compactă, update_guides actualizează valoarea și explicația împreună.
        if not hasattr(self, "guide"):
            self.orientation_label.setText("Indice experimental de orientare vizuală: " + value + (" / 100" if result.visual_orientation_score is not None else ""))
        c = result.parameters
        self.orientation_details.setText(
            f"Cap: {number(result.head_alignment)} / 1 · Ochi: {number(result.eye_alignment)} / 1 · "
            f"Acoperire: {result.coverage * 100:.1f}% din {result.window_seconds:g} s\n"
            f"Calibrare: {result.calibration_status} · {result.status}: {result.reason}\n"
            f"Ipoteze: yaw {c.yaw_tolerance_deg:g}°, pitch {c.pitch_tolerance_deg:g}°, iris {c.iris_x_tolerance:g}/{c.iris_y_tolerance:g}; "
            f"acoperire minimă {c.min_coverage * 100:g}%; ponderi cap/ochi 60/40.")
        self.orientation_trend.add(result)

    def accept_features(self, features):
        if features.run_id != self.current_run or features.frame_index < self.last_frame:
            return False
        self.last_frame, self.latest = features.frame_index, features
        m, t = features.measurement, features.temporal_features
        available = features.association_status == "matched"
        angles = [number(getattr(m, name)) if available and m.head_pose_available else "N/A" for name in ("yaw", "pitch", "roll")]
        self.head_label.setText("Yaw / Pitch / Roll (°): " + " / ".join(angles))
        def eye(side):
            ear = number(getattr(m, side + "_ear")) if available and getattr(m, side + "_ear_available") else "N/A"
            iris = ", ".join(number(getattr(m, side + "_iris_" + axis)) for axis in ("x", "y")) if available and getattr(m, side + "_iris_available") else "N/A"
            return f"{ear}; iris ({iris})"
        self.eye_label.setText(f"EAR stâng: {eye('left')} | EAR drept: {eye('right')} · stânga/dreapta subiectului")
        calibration = features.calibration_status
        calibration_text = "profil geometric aplicat" if calibration.get("profile_applied") else "fără profil geometric"
        if not calibration.get("valid_for_target", True):
            calibration_text = "N/A — ținta calibrării s-a schimbat"
        self.quality_label.setText(
            f"Față: {'detectată' if m.face_detected else 'absentă'} · asociere: {features.association_status} · track: {features.track_id if features.track_id is not None else 'N/A'}\n"
            f"Cadru {features.frame_index} · {features.timestamp_ms} ms ({m.timestamp_source}) · FPS procesare măsurat: {number(m.processing_fps, 1)} · {calibration_text}"
            + (f"\nEroare: {m.error}" if m.error else ""))
        window = t.windows[0] if t.windows else {}
        counts = []
        for side, label in (("left", "stâng"), ("right", "drept")):
            blink = window.get(side + "_blink", {})
            enabled = blink.get("enabled") and blink.get("count") is not None and available
            counts.append(f"{label}: {t.blink_totals.get(side, 0) if enabled else 'N/A'}")
        head = window.get("head", {})
        last_duration = [window.get(side + "_blink", {}).get("last_duration_ms") for side in ("left", "right")]
        durations = " / ".join(number(value, 0) if available else "N/A" for value in last_duration)
        variance = head.get("variance")
        variation = ", ".join(number(v) for v in variance) if available and variance is not None else "N/A"
        rate = window.get("left_blink", {}).get("rate_per_min") if available else None
        self.temporal_label.setText(
            "Clipiri automate pe ochi — " + "; ".join(counts)
            + f" · ultima durată în fereastră stâng/drept: {durations} ms\n"
            + f"Fereastră: {number(window.get('window_s'), 1)} s · eșantioane: {window.get('sample_count', 'N/A')} · clipiri/min stâng: {number(rate)}\n"
            + f"Variație circulară yaw/pitch/roll (adimensională): {variation}"
            + (" · istoric trunchiat" if t.history_truncated else ""))
        self.show_orientation(features.visual_orientation)
        return True

    def set_preview(self, packet, features=None, total_frames=None):
        if self.source is None or (packet.source_id, packet.run_id) != (self.source.source_id, self.current_run):
            return False
        if features is not None:
            key = (packet.source_id, packet.run_id, packet.frame_id, packet.capture_epoch, round(packet.media_time_s * 1000))
            if key != (features.source_id, features.run_id, features.frame_index, features.capture_epoch, features.timestamp_ms):
                return False
            if not self.accept_features(features):
                return False
        elif packet.frame_id < self.last_frame:
            return False
        self.packet, self.features = packet, features
        frame = packet.image
        self.image = QImage(frame.data, frame.shape[1], frame.shape[0], frame.strides[0], QImage.Format.Format_BGR888).copy()
        self.rendered_key = (packet.source_id, packet.run_id, packet.frame_id)
        if total_frames:
            self.progress.setRange(0, 100)
            self.progress.setValue(min(99, round(100 * (packet.frame_id + 1) / total_frames)))
            self.progress.setFormat("%p% · estimare din metadatele fișierului")
        self.render()
        return True

    def render(self, *_args):
        if self.image.isNull():
            return
        image = self.image.copy()
        overlay = self.features.overlay if self.features is not None and self.features.association_status == "matched" else None
        if overlay:
            painter = QPainter(image)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            def points(values):
                return QPolygonF([QPointF(x * image.width(), y * image.height()) for x, y in values])
            if self.show_contour.isChecked() and overlay.outline:
                painter.setPen(QPen(QColor("#ae86ff"), 2))
                painter.drawPolygon(points(overlay.outline))
            if self.show_eyes.isChecked():
                painter.setPen(QPen(QColor("#64e8ca"), 3))
                painter.drawPoints(points(overlay.eyes))
                painter.setPen(QPen(QColor("#ffc857"), 5))
                painter.drawPoints(points(overlay.iris_centers))
            painter.end()
        self.preview.setPixmap(QPixmap.fromImage(image).scaled(self.preview.size(), Qt.AspectRatioMode.KeepAspectRatio,
                                                             Qt.TransformationMode.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.render()
