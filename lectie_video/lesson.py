"""O singură axă temporală pentru surse cu origini și rate de cadre diferite."""
import csv
import os
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from math import isfinite
from pathlib import Path
from threading import RLock
from time import monotonic
from uuid import uuid4

from sesiune_video.stats import THRESHOLD, above

MINUTE = 60_000


def hms(ms):
    minutes, seconds = divmod(int(ms // 1000), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}"


def percent(number):
    return "—" if number is None else f"{number:.1f}%".replace(".", ",")


@dataclass(frozen=True)
class Period:
    start: int
    end: int
    aligned: float
    valid: int
    ready: bool

    @property
    def duration(self):
        return self.end - self.start

    @property
    def outside(self):
        return max(0, self.valid - self.aligned)

    @property
    def unknown(self):
        return self.duration - self.valid

    @property
    def share(self):
        if self.ready and self.duration and self.valid:
            return 100 * self.aligned / self.duration
        return None

    @property
    def unknown_pct(self):
        return 100 * self.unknown / self.duration if self.duration else None

    @property
    def coverage(self):
        return 100 * self.valid / self.duration if self.duration else None

    def detail(self):
        return (f"Spre reper {self.aligned/1000:.1f} s   ·   În afara reperului {self.outside/1000:.1f} s"
                f"   ·   Fără date {self.unknown/1000:.1f} s")


@dataclass(frozen=True)
class Row:
    label: str
    source: str
    runs: tuple
    total: Period
    minutes: tuple

    def short(self):
        p = self.total
        if p.share is None:
            result = f"Date insuficiente · {p.valid/1000:.1f} s valide"
        else:
            result = f"{percent(p.share)} din lecție spre reper"
        return f"{self.label}   ·   {result}   ·   Acoperire {percent(p.coverage)}"


@dataclass(frozen=True)
class Report:
    code: str
    elapsed: int
    closed: bool
    rows: tuple

    def by_run(self):
        return {row.runs[-1]: row for row in self.rows}

    def save(self, path):
        path = Path(path)
        path.parent.mkdir(exist_ok=True, parents=True)
        tmp = path.with_name("." + uuid4().hex + ".tmp")
        try:
            with tmp.open("x", newline="", encoding="utf-8-sig") as file:
                writer = csv.writer(file)
                writer.writerow(["lesson_id","state","participant","source_id","run_ids","period",
                                 "start_s","end_s","duration_s","aligned_s","outside_s","unknown_s",
                                 "aligned_pct_of_period","valid_pct","threshold","sufficient_data"])
                for row in self.rows:
                    for i, p in enumerate((row.total, *row.minutes)):
                        writer.writerow([self.code, "final" if self.closed else "live", row.label, row.source,
                                         "|".join(row.runs), "total" if i == 0 else f"minute_{i}",
                                         p.start/1000, p.end/1000, p.duration/1000,
                                         round(p.aligned/1000,5), round(p.outside/1000,5), p.unknown/1000,
                                         "" if p.share is None else round(p.share,4),
                                         "" if p.coverage is None else round(p.coverage,4),
                                         THRESHOLD, int(p.share is not None)])
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


@dataclass
class _Person:
    label: str
    source: str
    runs: list = field(default_factory=list)
    buckets: dict = field(default_factory=lambda: defaultdict(lambda: [0.,0,0]))
    last: tuple | None = None
    valid: int = 0
    aligned: float = 0.
    intervals: int = 0
    min_ms: float = 2000
    min_samples: int = 10

    def observe(self, now, stamp, value, scope, config):
        previous = self.last
        self.last = None
        if value is None or scope is None or not isfinite(value) or not 0 <= value <= 100:
            return
        self.min_ms = config.min_valid_seconds * 1000
        self.min_samples = config.min_samples
        self.last = now, stamp, value, scope
        if previous is None:
            return
        begin, media, old, target = previous
        elapsed = now - begin
        if (target != scope or not 0 < stamp - media <= config.max_gap_ms
                or not 0 < elapsed <= config.max_gap_ms):
            return
        # Împărțire exactă la limita dintre minute, inclusiv la trecerea prin prag.
        left = begin
        while left < now:
            index = left // MINUTE
            right = min(now, (index+1)*MINUTE)
            a = old + (value-old)*((left-begin)/elapsed)
            b = old + (value-old)*((right-begin)/elapsed)
            duration = right-left
            aligned = duration*above(a,b,THRESHOLD)
            bucket = self.buckets[index]
            bucket[0] += aligned
            bucket[1] += duration
            bucket[2] += 1
            self.aligned += aligned
            self.valid += duration
            left = right
        self.intervals += 1

    def period(self, start, end, aligned, valid, intervals):
        return Period(start, end, aligned, valid,
                      valid >= self.min_ms and intervals + 1 >= self.min_samples)

    def row(self, now, history):
        total = self.period(0,now,self.aligned,self.valid,self.intervals)
        minutes = ()
        if history:
            minutes = tuple(self.period(i,min(i+MINUTE,now),*self.buckets.get(i//MINUTE,(0.,0,0)))
                            for i in range(0,now,MINUTE))
        return Row(self.label,self.source,tuple(self.runs),total,minutes)


class Lesson:
    """Numai ID-uri locale. O sursă eliminată și recreată nu moștenește elevul anterior."""
    def __init__(self, clock=monotonic):
        self.clock = clock
        self.lock = RLock()
        self.code = ""
        self.begin = self.end = None
        self.active = {}  # sursele în curs, inclusiv cele deschise înainte de start
        self.people = {}
        self.running = {}
        self.counts = defaultdict(int)

    @property
    def live(self):
        return self.begin is not None and self.end is None

    def start(self):
        with self.lock:
            if self.live:
                return
            self.code = datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid4().hex[:8]
            self.begin, self.end = self.clock(), None
            self.people.clear()
            self.running.clear()
            self.counts.clear()
            for source, (slot, run) in self.active.items():
                self._join(source,slot,run)

    def _join(self, source, slot, run):
        if slot not in self.people:
            self.counts[source] += 1
            n = self.counts[source]
            label = source if n == 1 else f"{source}.{n}"
            self.people[slot] = _Person(label,source)
        p = self.people[slot]
        p.last = None
        p.runs.append(run)
        self.running[run] = p

    def connect(self, source, slot, run):
        with self.lock:
            current = self.active.get(source)
            if current == (slot,run):
                return
            if current:
                self.disconnect(source,current[1])
            self.active[source] = slot,run
            if self.live:
                self._join(source,slot,run)

    def disconnect(self, source, run):
        with self.lock:
            if self.active.get(source,(None,None))[1] == run:
                del self.active[source]
            person = self.running.pop(run,None)
            if person is not None:
                person.last = None

    def elapsed(self):
        if self.begin is None:
            return 0
        return max(0,round(((self.end if self.end is not None else self.clock())-self.begin)*1000))

    def observe(self, run, stamp, value, scope, config):
        with self.lock:
            person = self.running.get(run)
            if self.live and person is not None:
                person.observe(self.elapsed(),stamp,value,scope,config)

    def finish(self):
        with self.lock:
            if self.live:
                self.end = self.clock()
                self.running.clear()
            return self.report(True)

    def report(self, history=False):
        with self.lock:
            now = self.elapsed()
            return Report(self.code, now, self.end is not None,
                          tuple(p.row(now,history) for p in self.people.values()))


class Observations:
    """Redirecționează observațiile procesate de motor, fără o a doua inferență."""
    def __init__(self, totals, lesson, run):
        self.totals, self.lesson, self.run = totals, lesson, run

    def __getattr__(self, attr):
        return getattr(self.totals,attr)

    def observe(self, stamp, score, scope, config):
        self.totals.observe(stamp,score,scope,config)
        self.lesson.observe(self.run,stamp,score,scope,config)
