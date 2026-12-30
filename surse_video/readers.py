"""Adaptoare pentru reader_factory. Un singur cadru în memorie pe fereastră."""
from dataclasses import dataclass
from threading import Condition, Lock
from time import monotonic
from urllib.parse import urlsplit

from audience_analysis.video.sources import open_real_source
from audience_analysis.ui.studio import validate_stream


def stream_url(value):
    value = value.strip()
    validate_stream(value)
    host = (urlsplit(value).hostname or "").lower().rstrip(".")
    if host == "meet.google.com" or host.endswith(".meet.google.com"):
        raise ValueError("Pentru un link Meet, deschide întâlnirea în browser și alege «Meet» în aplicație.")
    return value


@dataclass(frozen=True)
class Region:
    x: int
    y: int
    w: int
    h: int
    width: int
    height: int

    def __post_init__(self):
        if (min(self.x, self.y) < 0 or min(self.w, self.h) < 48 or
                self.x + self.w > self.width or self.y + self.h > self.height):
            raise ValueError("Alege o zonă de cel puțin 48 × 48 pixeli, în interiorul imaginii.")

    def extract(self, image):
        if image.shape[:2] != (self.height, self.width):
            raise ValueError("Rezoluția s-a schimbat. Selectează din nou zonele.")
        return image[self.y:self.y+self.h, self.x:self.x+self.w].copy()

    def overlaps(self, other):
        return (self.x < other.x + other.w and other.x < self.x + self.w
                and self.y < other.y + other.h and other.y < self.y + self.h)


class WindowFeed:
    def __init__(self):
        self.condition = Condition()
        self.last = None
        self.seq = 0
        self.closed = False

    def put(self, bgr):
        with self.condition:
            if not self.closed:
                self.seq += 1
                self.last = (monotonic(), bgr)
                self.condition.notify_all()

    def stop(self):
        with self.condition:
            self.closed = True
            self.last = None
            self.condition.notify_all()


class WindowReader:
    live = True
    timestamp_source = "window_monotonic"

    def __init__(self, feed, region):
        self.feed, self.region = feed, region
        self.origin = monotonic()
        self.index = 0
        self.seq = feed.seq  # niciun cadru din previzualizarea anterioară pornirii
        self.closed = False

    def read(self, stop_event):
        deadline = monotonic() + 8
        with self.feed.condition:
            while not self.closed and not stop_event.is_set():
                if self.feed.closed:
                    raise OSError("Fereastra nu mai este disponibilă.")
                if self.feed.seq > self.seq:
                    self.seq = self.feed.seq
                    stamp, image = self.feed.last
                    break
                if monotonic() >= deadline:
                    raise TimeoutError("Fereastra nu mai transmite cadre.")
                self.feed.condition.wait(.08)
            else:
                return None
        index = self.index
        self.index += 1
        return index, max(0., stamp-self.origin), self.region.extract(image)

    def close(self):
        with self.feed.condition:
            self.closed = True
            self.feed.condition.notify_all()


class CroppedFile:
    live = False

    def __init__(self, reader, region):
        self.reader, self.region = reader, region
        self.frame_count = reader.frame_count

    @property
    def timestamp_source(self):
        return self.reader.timestamp_source

    def read(self):
        frame = self.reader.read()
        if frame is None:
            return None
        index, stamp, image = frame
        return index, stamp, self.region.extract(image)

    def close(self):
        self.reader.close()


class Readers:
    def __init__(self):
        self.lock = Lock()
        self.entries = {}

    def register(self, source, region, feed=None):
        with self.lock:
            self.entries[source.source_id] = (source, region, feed)

    def forget(self, key):
        with self.lock:
            self.entries.pop(key, None)

    def __call__(self, source, *, clock_origin=None):
        with self.lock:
            entry = self.entries.get(source.source_id)
        if entry and entry[0] == source:
            _, region, feed = entry
            if feed is not None:
                return WindowReader(feed, region)
            return CroppedFile(open_real_source(source, clock_origin=clock_origin), region)
        if source.kind == "network":
            stream_url(source.location)
        return open_real_source(source, clock_origin=clock_origin)
