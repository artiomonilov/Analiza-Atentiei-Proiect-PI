"""Un interval este contabilizat o singură dată, în firul sursei, înainte de filtrarea UI."""
import csv
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from time import monotonic

THRESHOLD = 70.0  # reper operațional pentru demonstrație, fără validare cognitivă


def above(a, b, cutoff):
    """Fracția de timp peste prag între două scoruri interpolate liniar."""
    if min(a, b) >= cutoff:
        return 1.
    if max(a, b) <= cutoff:
        return 0.
    return (max(a, b) - cutoff) / abs(b - a)


def pct(x):
    return "—" if x is None else f"{x:.1f}%"


@dataclass(frozen=True)
class Summary:
    source: str
    run: str
    elapsed: int
    valid: int
    aligned: float
    ready: bool
    threshold: float
    video: str
    error: str

    @property
    def fraction(self):
        return 100*self.aligned/self.valid if self.ready and self.valid else None

    @property
    def coverage(self):
        return 100*self.valid/self.elapsed if self.elapsed else 0.

    def line(self):
        return (f"Aliniat {pct(self.fraction)}   ·   Acoperire {self.coverage:.1f}%"
                f"   ·   {self.valid/1000:.1f} s valide")

    def details(self):
        return (f"Timp aliniat {self.aligned/1000:.2f} s din {self.valid/1000:.2f} s valide. "
                f"Fără date {(self.elapsed-self.valid)/1000:.2f} s. Prag {self.threshold:g}/100. "
                "Alinierea nu indică înțelegerea cursului. " + self.error)


def write_report(path, rows):
    with Path(path).open("w", newline="", encoding="utf-8-sig") as handle:
        out = csv.writer(handle)
        out.writerow(["source_id","run_id","elapsed_s","valid_s","unknown_s","aligned_s","outside_s",
                      "aligned_pct_of_valid","coverage_pct","threshold","video_status","error"])
        for r in rows:
            out.writerow([r.source, r.run, round(r.elapsed/1000,3), round(r.valid/1000,3),
                          round((r.elapsed-r.valid)/1000,3), round(r.aligned/1000,4),
                          round((r.valid-r.aligned)/1000,4),
                          "" if r.fraction is None else round(r.fraction,3), round(r.coverage,3),
                          r.threshold, r.video, r.error])


class Totals:
    def __init__(self, key, run, *, live=False, save=False, threshold=THRESHOLD):
        self.key, self.run, self.live = key, run, live
        self.threshold = threshold
        self.lock = Lock()
        self.start = monotonic()
        self.end = None
        self.elapsed = self.valid = self.samples = 0
        self.aligned = 0.
        self.ready = False
        self.prev = None
        self.video = "requested" if save else "off"
        self.error = ""

    def observe(self, stamp, score, scope, config):
        with self.lock:
            if self.end is not None:
                return
            if stamp < 0 or self.prev is not None and stamp <= self.elapsed:
                self.prev = None
                return
            if stamp < self.elapsed:
                return
            if self.prev is not None and score is not None:
                last, value, target = self.prev
                dt = stamp-last
                if target == scope and 0 < dt <= config.max_gap_ms:
                    self.valid += dt
                    self.aligned += dt*above(value, score, self.threshold)
                    self.samples += 1
            self.elapsed = stamp
            self.prev = None if score is None else (stamp, score, scope)
            self.ready = self.valid >= config.min_valid_seconds*1000 and self.samples+1 >= config.min_samples

    def state(self, video=None, error=""):
        with self.lock:
            if video:
                self.video = video
            if error:
                self.error = error

    def finish(self):
        with self.lock:
            if self.end is None:
                self.end = monotonic()

    def snapshot(self):
        with self.lock:
            duration = self.elapsed
            if self.live:
                duration = max(duration, round(((self.end or monotonic()) - self.start)*1000))
            return Summary(self.key,self.run,duration,self.valid,self.aligned,self.ready,self.threshold,self.video,self.error)


class RegionMovie:
    """Doar decupajul P2, fără sunet. Un CSV păstrează timpii sursei și salturile."""
    def __init__(self, directory, data):
        self.directory, self.data = directory, data
        self.movie = self.times = None
        self.index, self.last_tick = 0, None

    def add(self, packet):
        import cv2
        try:
            image = packet.image
            height, width = image.shape[:2]
            size = (width//2*2, height//2*2)
            if self.movie is None:
                self.size = size
                self.movie = cv2.VideoWriter(str(self.directory / "zona.avi"),
                                             cv2.VideoWriter_fourcc(*"MJPG"), 10., size)
                if not self.movie.isOpened():
                    raise OSError("MJPG indisponibil")
                self.times = (self.directory / "timp_video.csv").open("x", newline="", encoding="utf-8")
                self.out = csv.writer(self.times)
                self.out.writerow(["avi_index","source_s","source_frame","repeated"])
                self.zero = packet.media_time_s
                self.data.state("recording")
            if self.size != size:
                raise ValueError("Rezoluție modificată")
            tick = round((packet.media_time_s-self.zero)*10)
            if self.last_tick is not None:
                if tick <= self.last_tick:
                    return
                # O pauză peste 0,5 s nu este umplută cu ultima imagine.
                if packet.media_time_s-self.last_stamp <= .5:
                    for _ in range(self.last_tick+1, tick):
                        self.write(self.last_frame, self.last_stamp, self.last_id, True)
            self.last_frame = image[:size[1],:size[0]].copy()
            self.last_tick, self.last_id, self.last_stamp = tick, packet.frame_id, packet.media_time_s
            self.write(self.last_frame, self.last_stamp, self.last_id, False)
        except (cv2.error, OSError, ValueError, RuntimeError):
            self.data.state("error", "Nu am putut scrie zona video. Verifică spațiul și codecul MJPG.")
            self.close()

    def write(self, image, stamp, frame, repeat):
        self.movie.write(image)
        self.out.writerow([self.index, f"{stamp:.6f}", frame, int(repeat)])
        self.index += 1

    def close(self):
        try:
            if self.movie is not None:
                self.movie.release()
                self.movie = None
            if self.times is not None:
                self.times.close()
                self.times = None
            if self.data.video != "error":
                if not self.index or not (self.directory / "zona.avi").stat().st_size:
                    self.data.state("error", "Nu s-au salvat cadre video.")
                else:
                    self.data.state("saved")
        except (OSError, RuntimeError):
            self.data.state("error", "Fișierul video nu a putut fi finalizat.")


class ObservedSession:
    def __init__(self, base, stats):
        self.base, self.stats = base, stats
        self.directory = getattr(base, "directory", None)
        self.movie = None
        if stats.video == "requested":
            if self.directory is not None:
                self.movie = RegionMovie(self.directory, stats)
            else:
                stats.state("error", "Lipsește directorul de export.")

    def __getattr__(self, name):
        return getattr(self.base, name)

    def process(self, packet):
        result = self.base.process(packet)
        if self.movie and self.stats.video != "error":
            self.movie.add(packet)
        r = result.visual_orientation
        # history conține alinierea brută a ultimului cadru. Nu integrăm ferestrele mobile suprapuse.
        history = self.base.orientation.history
        value = scope = None
        if (r is not None and r.reference is not None and r.calibration_status == "READY"
                and r.status in ("OK","PARTIAL","INSUFFICIENT_DATA")
                and result.association_status == "matched" and history and history[-1][0] == r.timestamp_ms
                and history[-1][1] is not None and r.timestamp_ms > r.reference.end_ms):
            head, eyes = history[-1][1]
            value = 100*(.6*head+.4*eyes)
            scope = (r.track_id,r.capture_epoch,r.calibration_generation,r.reference.end_ms)
        self.stats.observe(round(packet.media_time_s*1000), value, scope, self.base.orientation.config)
        return result

    def close(self, reason="stopped"):
        self.stats.finish()
        try:
            if self.movie:
                self.movie.close()
            if self.directory is not None:
                try:
                    write_report(self.directory / "orientare_sesiune.csv", [self.stats.snapshot()])
                except OSError:
                    self.stats.state(error="Nu am putut salva raportul sesiunii.")
        finally:
            self.base.close(reason)


class Sessions:
    def __init__(self, engine):
        self.rows = {}
        self.lock = Lock()
        self.original = engine.geometry_factory
        if self.original is not None:
            engine.geometry_factory = self.create

    def begin(self, source, run, record):
        with self.lock:
            self.rows[run] = Totals(source.source_id,run,live=source.kind!="file",save=record)

    def create(self, source, run):
        with self.lock:
            data = self.rows.get(run)
        try:
            base = self.original(source, run)
            return ObservedSession(base, data) if data else base
        except Exception:
            if data:
                data.finish()
                data.state("error" if data.video != "off" else "off", "Motorul nu a putut porni.")
            raise

    def get(self, run):
        with self.lock:
            data = self.rows.get(run)
        return data.snapshot() if data else None

    def export(self, path):
        with self.lock:
            rows = list(self.rows.values())
        write_report(path, [r.snapshot() for r in rows])
