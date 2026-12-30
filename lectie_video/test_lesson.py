from types import SimpleNamespace
import csv
import pytest
from .lesson import Lesson, Observations
from sesiune_video.stats import Totals

cfg = SimpleNamespace(max_gap_ms=500,min_valid_seconds=2,min_samples=10)


class Clock:
    t = 0
    def __call__(self):
        return self.t / 1000


def tick(session, clock, a,b,score,run="r",scope=1,dt=100):
    for i in range(a,b+1,dt):
        clock.t = i
        session.observe(run,i,score,scope,cfg)


def active():
    clock=Clock()
    lesson=Lesson(clock)
    lesson.connect("S01","slot1","r")
    lesson.start()
    return lesson, clock


def test_entire_lesson():
    lesson,clock=active()
    tick(lesson,clock,0,40000,90)
    tick(lesson,clock,45000,60000,15)
    p=lesson.report().rows[0].total
    assert p.aligned==40000 and p.outside==15000 and p.unknown==5000
    assert p.share == pytest.approx(100*40/60)


def test_lesson_and_run_percentages_use_different_denominators(tmp_path):
    lesson, clock = active()
    tap = Observations(Totals("S01", "r"), lesson, "r")
    for stamp in range(0, 60_001, 100):
        clock.t = stamp
        score = 90 if stamp <= 40_000 else None if stamp < 50_000 else 20
        tap.observe(stamp, score, 1, cfg)

    run = tap.snapshot()
    report = lesson.finish()
    total = report.rows[0].total
    assert run.fraction == 80
    assert run.coverage == pytest.approx(100 * 50 / 60)
    assert total.share == pytest.approx(100 * 40 / 60)
    assert total.coverage == pytest.approx(run.coverage)
    assert total.unknown == 10_000

    path = tmp_path / "lesson.csv"
    report.save(path)
    with path.open(encoding="utf-8-sig", newline="") as handle:
        row = next(csv.DictReader(handle))
    assert row["aligned_pct_of_period"] == "66.6667"
    assert row["valid_pct"] == "83.3333"


def test_late_arrival_end_and_report(tmp_path):
    lesson,clock=active()
    clock.t=10000
    lesson.connect("S02","slot2","two")
    tick(lesson,clock,10000,30000,90,"two")
    lesson.disconnect("S02","two")
    clock.t=60000
    r=lesson.finish()
    assert r.rows[1].total.share==pytest.approx(100/3)
    assert r.rows[1].total.unknown==40000
    assert r.rows[0].total.share is None
    clock.t=95000
    assert lesson.report().elapsed==60000
    path=tmp_path/"report.csv"
    r.save(path)
    with path.open(encoding="utf-8-sig") as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==4 and rows[0]["aligned_pct_of_period"]==""
    assert rows[2]["aligned_pct_of_period"]=="33.3333"


def test_new_lesson_excludes_earlier_frames():
    lesson,clock=active()
    tick(lesson,clock,0,3000,90)
    first=lesson.finish()
    clock.t=4000
    lesson.start()
    tick(lesson,clock,4000,8000,0)
    second=lesson.finish()
    assert first.code!=second.code
    assert first.rows[0].total.share==100 and second.rows[0].total.share==0


def test_zero_and_gap_and_reference_change():
    lesson,clock=active()
    assert lesson.report().rows[0].total.share is None
    tick(lesson,clock,0,3000,91)
    tick(lesson,clock,3100,4200,85,scope=2)
    tick(lesson,clock,9000,10000,8,scope=2)
    assert lesson.report().rows[0].total.unknown==4900


def test_same_card_restart_vs_reuse():
    lesson,clock=active()
    tick(lesson,clock,0,3000,90)
    lesson.disconnect("S01","r")
    lesson.connect("S01","slot1","b")
    tick(lesson,clock,3100,6100,0,"b")
    lesson.disconnect("S01","b")
    lesson.connect("S01","slot2","c")
    tick(lesson,clock,6200,9200,90,"c")
    a,b=lesson.report().rows
    assert a.label=="S01" and b.label=="S01.2"
    assert a.runs==("r","b") and a.total.valid==6000 and b.total.valid==3000
    assert a.total.aligned==b.total.aligned==3000


def test_boundary_crossing():
    lesson,clock=active()
    tick(lesson,clock,57000,59900,80)
    tick(lesson,clock,60100,63000,60)
    r=lesson.report(True).rows[0]
    assert r.minutes[0].aligned==pytest.approx(3000)
    assert r.minutes[1].aligned==pytest.approx(0)
    assert r.minutes[1].share==0
    assert sum(v.valid for v in r.minutes)==r.total.valid
    assert sum(v.unknown for v in r.minutes)==r.total.unknown


def test_observations_do_not_reuse_preview():
    lesson,clock=active()
    tap=Observations(Totals("S01","r"),lesson,"r")
    for i in range(50):
        clock.t=i*100
        tap.observe(i*100,None if i==20 else 90,1,cfg)
    assert lesson.report().rows[0].total.valid==4700
    assert tap.snapshot().valid==4700


def test_ui(qtbot,monkeypatch,tmp_path):
    from sesiune_video import test_channels as fixtures
    from .window import LessonWindow
    from PySide6.QtWidgets import QFileDialog
    monkeypatch.setattr(fixtures,"HubWindow",LessonWindow)
    gen=fixtures.hub.__wrapped__(qtbot,tmp_path,monkeypatch)
    w=next(gen)
    w.output_root=tmp_path
    clip=fixtures.clip.__wrapped__(tmp_path)
    try:
        w.toggle.click()
        assert w.lesson.live
        w.connect_batch([("file",clip,None)]*4)
        qtbot.waitUntil(lambda: all(not x.image.isNull() for x in w.cards.values()),timeout=3000)
        assert len(w.lesson.report().rows)==4
        w.tiles["S01"].stop.click()
        w.discard("S01")
        assert "S01" not in w.cards
        w.compact.show()
        w.update_guides()
        assert "Fără date" in w.compact.rows[0][1].text()
        w.history_open()
        assert w.timeline.picker.count()==4
        assert w.timeline.table.rowCount()==2
        w.timeline.picker.setCurrentIndex(1)
        assert "S02" in w.timeline.summary.text()
        assert w.timeline.table.horizontalHeaderItem(5).text() == "Acoperire"
        w.toggle.click()
        assert not w.lesson.live and w.auto_path.is_file()
        assert len(w.lesson.report().rows)==4
        assert not w.engine.active
        assert "S01" in w.auto_path.read_text(encoding="utf-8-sig")
        auto=w.auto_path
        export=tmp_path/"export.csv"
        monkeypatch.setattr(QFileDialog,"getSaveFileName",lambda *args:(str(export),""))
        w.csv_btn.click()
        assert export.read_bytes()==auto.read_bytes()
        w.toggle.click()
        assert not w.lesson.report().rows
    finally:
        next(gen,None)


def test_valid_data_from_worker(qtbot,monkeypatch,tmp_path):
    """Semnal după pornirea sursei înainte de lecție, prin fabrica reală a workerului."""
    from sesiune_video import test_channels as fixtures
    from sesiune_video.stats import ObservedSession
    from .window import LessonWindow
    from threading import Event
    monkeypatch.setattr(fixtures,"HubWindow",LessonWindow)
    clock=Clock()
    ready=Event()
    def feed(self,packet):
        ready.wait(1)
        result=self.base.process(packet)
        clock.t=packet.frame_id*250
        self.stats.observe(packet.frame_id*100,90,1,cfg)
        return result
    monkeypatch.setattr(ObservedSession,"process",feed)
    gen=fixtures.hub.__wrapped__(qtbot,tmp_path,monkeypatch)
    w=next(gen)
    w.output_root=tmp_path
    w.lesson.clock=clock
    try:
        clip=fixtures.clip.__wrapped__(tmp_path)
        w.connect_batch([("file",clip,None)])
        w.toggle.click()
        ready.set()
        qtbot.waitUntil(lambda: not w.cards["S01"].current_run, timeout=5000)
        p=w.lesson.report().rows[0].total
        assert p.share==100 and p.aligned==2250
        clock.t=4500
        w.sync_wall()
        assert "50,0%" in w.tiles["S01"].summary.text()
        w.close()
        assert w.auto_path.is_file()
        assert w.lesson.report().closed
    finally:
        ready.set()
        next(gen,None)
