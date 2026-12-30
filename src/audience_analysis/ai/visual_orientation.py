"""Aliniere geometrică experimentală; fără captură, inferență sau atenție cognitivă."""
from collections import deque
from dataclasses import asdict, dataclass, field, replace
import hashlib
import json
import math
from numbers import Real
from statistics import median

from ..contracts import counter, identifier

ALGORITHM_VERSION = "visual_orientation_v1"


def finite(value):
    return isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(value)


def delta(value, reference):
    return (value - reference + 180) % 360 - 180


@dataclass(frozen=True)
class OrientationConfig:
    # Ipoteze experimentale, nu praguri validate de atenție.
    yaw_tolerance_deg: float = 30.0
    pitch_tolerance_deg: float = 20.0
    iris_x_tolerance: float = .20
    iris_y_tolerance: float = .20
    window_seconds: float = 10.0
    max_gap_ms: int = 500
    min_valid_seconds: float = 2.0
    min_coverage: float = .60
    min_samples: int = 10
    max_samples: int = 4096
    calibration_seconds: float = 2.0
    calibration_min_samples: int = 12
    calibration_timeout_seconds: float = 15.0
    calibration_head_spread_deg: float = 5.0
    calibration_iris_spread: float = .04
    guided_calibration: bool = False

    def __post_init__(self):
        if type(self.guided_calibration) is not bool:
            raise ValueError("Opțiunea de calibrare asistată trebuie să fie booleană")
        for name in ("yaw_tolerance_deg", "pitch_tolerance_deg", "iris_x_tolerance", "iris_y_tolerance",
                     "window_seconds", "min_valid_seconds", "calibration_seconds", "calibration_timeout_seconds",
                     "calibration_head_spread_deg", "calibration_iris_spread"):
            if not finite(getattr(self, name)) or getattr(self, name) <= 0:
                raise ValueError(f"Parametru experimental invalid: {name}")
            object.__setattr__(self, name, float(getattr(self, name)))
        for name in ("max_gap_ms", "min_samples", "max_samples", "calibration_min_samples"):
            if type(getattr(self, name)) is not int or getattr(self, name) < 2:
                raise ValueError(f"Buget/număr invalid: {name}")
        if (not finite(self.min_coverage) or not 0 < self.min_coverage <= 1
                or self.min_valid_seconds > self.window_seconds or self.min_samples > self.max_samples
                or not 2 <= self.calibration_min_samples <= min(512, self.max_samples)
                or self.calibration_timeout_seconds < self.calibration_seconds):
            raise ValueError("Configurație temporală/calibrare incompatibilă")
        object.__setattr__(self, "min_coverage", float(self.min_coverage))


@dataclass(frozen=True)
class OrientationObservation:
    source_id: str
    run_id: str
    frame_index: int
    timestamp_ms: int
    track_id: int | None
    capture_epoch: int
    yaw: float | None
    pitch: float | None
    left_iris: tuple | None
    right_iris: tuple | None
    available: bool
    valid_for_target: bool = True
    coordinate_frame: str = "camera"

    def __post_init__(self):
        identifier(self.source_id); identifier(self.run_id)
        counter(self.frame_index); counter(self.capture_epoch)
        if self.track_id is not None: counter(self.track_id)
        if self.coordinate_frame not in {"camera", "neutral"}: raise ValueError("Reper invalid")

    @property
    def scope(self):
        return (self.source_id, self.run_id, self.capture_epoch, self.track_id, self.coordinate_frame)

    @property
    def valid(self):
        return (self.available is True and self.valid_for_target is True and self.track_id is not None
                and finite(self.yaw) and abs(self.yaw) <= 90 and finite(self.pitch) and abs(self.pitch) <= 180
                and all(isinstance(p, (tuple, list)) and len(p) == 2
                        and all(finite(v) and 0 <= v <= 1 for v in p) for p in (self.left_iris, self.right_iris)))


@dataclass(frozen=True)
class OrientationReference:
    scope: tuple
    yaw: float
    pitch: float
    left_iris: tuple
    right_iris: tuple
    sample_count: int
    start_ms: int
    end_ms: int
    valid_duration_ms: int

    @property
    def reference_id(self):
        return hashlib.sha256(json.dumps(asdict(self), sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


@dataclass(frozen=True)
class OrientationResult:
    source_id: str
    run_id: str
    frame_index: int
    timestamp_ms: int | None
    track_id: int | None
    capture_epoch: int
    visual_orientation_score: float | None
    head_alignment: float | None
    eye_alignment: float | None
    window_seconds: float
    coverage: float
    valid_seconds: float
    valid_samples: int
    calibration_status: str
    status: str
    reason: str
    parameters: OrientationConfig
    reference: OrientationReference | None
    calibration_generation: int = 0
    calibration_started_ms: int | None = None
    calibration_valid_ms: int = 0
    calibration_samples: int = 0
    validated_for_attention: bool = field(default=False, init=False)
    algorithm_version: str = field(default=ALGORITHM_VERSION, init=False)

    def to_dict(self):
        return {**asdict(self), "reference_id": self.reference.reference_id if self.reference else None,
                "interpretation": "experimental_visual_alignment_not_attention_probability"}


class VisualOrientationEstimator:
    """O instanță per flux; schimbarea contextului invalidează referința."""
    def __init__(self, config=None):
        self.config = config or OrientationConfig()
        self.scope = None
        self.reference = None
        self.last_timestamp = None
        self.last_frame = None
        self.history = deque()
        self.evicted = None
        self.calibrating = False
        self.calibration = deque(maxlen=512)
        self.calibration_started = None
        self.calibration_generation = 0
        self.calibration_status = "UNCALIBRATED"

    def reset(self):
        self.__init__(self.config)

    def request_calibration(self):
        self.calibration_generation += 1
        self.reference = None
        self.history.clear(); self.evicted = None
        self.calibration.clear(); self.calibration_started = None
        self.calibrating = True
        self.calibration_status = "COLLECTING"

    def calibrate(self, observations):
        """Referință din eșantioane existente; nu recalculează landmarks sau head pose."""
        rows = list(observations)
        if len(rows) > 512 or not rows: raise ValueError("Buget/calibrare fără eșantioane")
        if any(type(r.timestamp_ms) is not int or r.timestamp_ms < 0 for r in rows):
            raise ValueError("Timestamp invalid la calibrare")
        if any(a.timestamp_ms >= b.timestamp_ms or a.frame_index >= b.frame_index for a, b in zip(rows, rows[1:])):
            raise ValueError("Ordine invalidă la calibrare")
        valid = [r for r in rows if r.valid]
        c = self.config
        if len(valid) < c.calibration_min_samples or len({r.scope for r in valid}) != 1:
            raise ValueError("Calibrarea cere suficiente date din aceeași țintă")
        # Inclusiv rândurile indisponibile trebuie să fie din același flux/reper.
        scope = valid[0].scope
        if any(r.scope[:3] != scope[:3] or r.coordinate_frame != scope[4]
               or (r.track_id is not None and r.track_id != scope[3]) for r in rows):
            raise ValueError("Context schimbat în calibrare")
        duration = sum(b.timestamp_ms - a.timestamp_ms for a, b in zip(rows, rows[1:])
                       if a.valid and b.valid and b.timestamp_ms - a.timestamp_ms <= c.max_gap_ms)
        span = rows[-1].timestamp_ms - rows[0].timestamp_ms
        if duration < c.calibration_seconds * 1000 or span <= 0 or duration / span < c.min_coverage:
            raise ValueError("Durată/acoperire insuficientă pentru referință")
        def angle(name):
            first = getattr(valid[0], name)
            return (first + median(delta(getattr(r, name), first) for r in valid) + 180) % 360 - 180
        yaw, pitch = float(angle("yaw")), float(angle("pitch"))
        left = tuple(float(median(r.left_iris[i] for r in valid)) for i in range(2))
        right = tuple(float(median(r.right_iris[i] for r in valid)) for i in range(2))
        if any(abs(delta(r.yaw, yaw)) > c.calibration_head_spread_deg
               or abs(delta(r.pitch, pitch)) > c.calibration_head_spread_deg
               or any(abs(p[i] - ref[i]) > c.calibration_iris_spread
                      for p, ref in ((r.left_iris, left), (r.right_iris, right)) for i in range(2)) for r in valid):
            raise ValueError("Referință instabilă; repetă calibrarea într-o poziție neutră")
        reference = OrientationReference(scope, yaw, pitch, left, right, len(valid), rows[0].timestamp_ms,
                                         rows[-1].timestamp_ms, duration)
        self.scope, self.reference = scope, reference
        self.calibrating = False; self.calibration_status = "READY"
        self.calibration.clear(); self.history.clear(); self.evicted = None
        return reference

    def frame_alignment(self, row):
        if self.reference is None or not row.valid or row.scope != self.reference.scope: return None
        r, c = self.reference, self.config
        head_distance = math.hypot(delta(row.yaw, r.yaw) / c.yaw_tolerance_deg,
                                   delta(row.pitch, r.pitch) / c.pitch_tolerance_deg)
        head = max(0.0, 1.0 - head_distance)
        def eye(values, neutral):
            return max(0.0, 1.0 - math.hypot((values[0] - neutral[0]) / c.iris_x_tolerance,
                                            (values[1] - neutral[1]) / c.iris_y_tolerance))
        return head, (eye(row.left_iris, r.left_iris) + eye(row.right_iris, r.right_iris)) / 2

    def _result(self, row, status, reason, head=None, eye=None, coverage=0.0, duration=0.0, count=0):
        if head is not None: head = min(1.0, max(0.0, head))
        if eye is not None: eye = min(1.0, max(0.0, eye))
        score = None if head is None or eye is None else 100 * (.60 * head + .40 * eye)
        timestamp = row.timestamp_ms if type(row.timestamp_ms) is int and row.timestamp_ms >= 0 else None
        return OrientationResult(row.source_id, row.run_id, row.frame_index, timestamp, row.track_id,
                                 row.capture_epoch, score, head, eye, self.config.window_seconds, coverage,
                                 duration / 1000, count, self.calibration_status, status, reason, self.config, self.reference,
                                 self.calibration_generation, self.calibration_started)

    def _guided_step(self, row):
        """Fereastră mobilă. Aceleași verificări de stabilitate ca la calibrarea manuală."""
        c = self.config
        elapsed = row.timestamp_ms - self.calibration_started
        if elapsed >= c.calibration_timeout_seconds * 1000:
            self.calibrating = False
            self.calibration_status = "REJECTED"
            self.calibration.clear()
            return self._result(row, "CALIBRATION_REJECTED", "Nu am găsit o poziție stabilă. Verifică lumina și reîncearcă.")

        self.calibration.append(row)
        horizon = max(2 * c.calibration_seconds * 1000, c.calibration_min_samples * c.max_gap_ms)
        while self.calibration[0].timestamp_ms < row.timestamp_ms - horizon:
            self.calibration.popleft()

        # Cel mai scurt sufix suficient. O mișcare anterioară iese automat din selecție.
        # Nu eliminăm eșantioane din mijloc și nu unim intervalele de o parte și alta a unui gol.
        duration = count = 0
        recent = []
        for item in reversed(self.calibration):
            if recent and recent[-1].valid and item.valid:
                dt = recent[-1].timestamp_ms - item.timestamp_ms
                if 0 < dt <= c.max_gap_ms:
                    duration += dt
            recent.append(item)
            count += int(item.valid)
            if count >= c.calibration_min_samples and duration >= c.calibration_seconds * 1000:
                break

        if not row.valid:
            hint = "Aștept o față vizibilă și ambii ochi. Poți clipi normal."
        elif count < c.calibration_min_samples or duration < c.calibration_seconds * 1000:
            hint = "Privește centrul ecranului. Poți mișca ușor capul."
        else:
            try:
                self.calibrate(reversed(recent))
            except ValueError:
                hint = "Poziția a variat. Caut automat un interval stabil."
            else:
                return self._result(row, "INSUFFICIENT_DATA", "Referință stabilită. Colectez date pentru prima estimare.")
        return replace(self._result(row, "CALIBRATING", hint),
                       calibration_valid_ms=duration, calibration_samples=count)

    def update(self, row):
        if type(row.timestamp_ms) is not int or row.timestamp_ms < 0:
            return self._result(row, "INVALID_TIMESTAMP", "Timestamp invalid")
        base_changed = self.scope is not None and (row.scope[:3] != self.scope[:3] or row.coordinate_frame != self.scope[4])
        target_changed = self.scope is not None and row.track_id is not None and self.scope[3] is not None and row.track_id != self.scope[3]
        if base_changed or target_changed:
            self.reset()
            self.scope = row.scope
            self.calibration_status = "INVALIDATED"
            self.last_timestamp, self.last_frame = row.timestamp_ms, row.frame_index
            return self._result(row, "CONTEXT_CHANGED", "Sursă/rulare/track/reper schimbat; recalibrează")
        if self.last_timestamp is not None and (row.timestamp_ms <= self.last_timestamp or row.frame_index <= self.last_frame):
            return self._result(row, "INVALID_TIMESTAMP", "Cadru sau timestamp neordonat; rezultat ignorat")
        self.last_timestamp, self.last_frame = row.timestamp_ms, row.frame_index
        if self.scope is None or self.scope[3] is None:
            self.scope = row.scope
        if not row.valid_for_target:
            self.reference = None; self.history.clear(); self.calibrating = False
            self.calibration_status = "INVALIDATED"
            return self._result(row, "CALIBRATION_REQUIRED", "Ținta profilului geometric nu mai este validă")
        if self.calibrating:
            if self.calibration_started is None: self.calibration_started = row.timestamp_ms
            if self.config.guided_calibration:
                return self._guided_step(row)
            if len(self.calibration) == self.calibration.maxlen:
                self.calibrating = False; self.calibration_status = "REJECTED"
                return self._result(row, "CALIBRATION_REJECTED", "Buget de calibrare depășit; redu rata sau repetă")
            self.calibration.append(row)
            valid = sum(r.valid for r in self.calibration)
            span = row.timestamp_ms - self.calibration_started
            valid_duration = sum(b.timestamp_ms - a.timestamp_ms for a, b in zip(self.calibration, list(self.calibration)[1:])
                                 if a.valid and b.valid and b.timestamp_ms - a.timestamp_ms <= self.config.max_gap_ms)
            if valid_duration >= self.config.calibration_seconds * 1000 and valid >= self.config.calibration_min_samples:
                try: self.calibrate(self.calibration)
                except ValueError as error:
                    self.calibrating = False; self.calibration_status = "REJECTED"
                    return self._result(row, "CALIBRATION_REJECTED", str(error))
                return self._result(row, "INSUFFICIENT_DATA", "Referință fixată; se colectează o fereastră nouă")
            if span >= self.config.calibration_timeout_seconds * 1000:
                self.calibrating = False; self.calibration_status = "REJECTED"
                return self._result(row, "CALIBRATION_REJECTED", "Calibrare expirată fără suficiente date valide")
            return self._result(row, "CALIBRATING", f"Referință: {valid} eșantioane valide, {span / 1000:.1f} s")
        if self.reference is None:
            return self._result(row, "CALIBRATION_REQUIRED", "Calibrează explicit referința vizuală")
        if row.timestamp_ms <= self.reference.end_ms:
            return self._result(row, "INSUFFICIENT_DATA", "Eșantioanele calibrării nu sunt folosite pentru scor")
        self.history.append((row.timestamp_ms, self.frame_alignment(row)))
        cutoff = row.timestamp_ms - self.config.window_seconds * 1000
        while len(self.history) > 1 and self.history[1][0] <= cutoff: self.history.popleft()
        while len(self.history) > self.config.max_samples: self.evicted = self.history.popleft()[0]
        if self.evicted is not None and self.evicted >= cutoff:
            return self._result(row, "CAPACITY_LIMIT", "Istoric insuficient din cauza bugetului de memorie")
        duration = head_area = eye_area = 0.0
        used = set()
        for a, b in zip(self.history, list(self.history)[1:]):
            ta, va = a; tb, vb = b
            if va is None or vb is None or tb - ta > self.config.max_gap_ms: continue
            start = max(ta, cutoff); dt = tb - start
            if dt <= 0: continue
            # Interpolare numai între două observații valide consecutive, cu gap limitat.
            alpha = (start - ta) / (tb - ta)
            h_start = va[0] + alpha * (vb[0] - va[0]); e_start = va[1] + alpha * (vb[1] - va[1])
            head_area += dt * (h_start + vb[0]) / 2
            eye_area += dt * (e_start + vb[1]) / 2
            duration += dt; used.update((ta, tb))
        coverage = min(1.0, duration / (self.config.window_seconds * 1000))
        if duration < self.config.min_valid_seconds * 1000 or coverage + 1e-12 < self.config.min_coverage or len(used) < self.config.min_samples:
            return self._result(row, "INSUFFICIENT_DATA", "Acoperire/durată/eșantioane insuficiente", coverage=coverage, duration=duration, count=len(used))
        return self._result(row, "OK" if row.valid and coverage >= 1 - 1e-9 else "PARTIAL",
                            "Medie pe intervalele valide; lipsurile nu primesc scor zero",
                            head_area / duration, eye_area / duration, coverage, duration, len(used))
