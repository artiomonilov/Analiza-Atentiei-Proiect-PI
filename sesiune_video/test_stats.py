"""Rulați cu python -m pytest -q sesiune_video. Nu se captează o cameră reală."""
import csv
from types import SimpleNamespace as Obj

import cv2
import numpy as np
import pytest
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QFileDialog
from audience_analysis.ai.visual_orientation import OrientationConfig, OrientationObservation, VisualOrientationEstimator
from .test_channels import clip, hub, LEFT, RIGHT
from .stats import Totals, Sessions, RegionMovie, ObservedSession, above
from .meet import MeetDialog
from .readers import Region


def test_elapsed_and_missing_intervals():
    c = OrientationConfig()
    data = Totals("A","one")
    for t in range(0,60001,100):
        score = 87 if t<=40000 else None if t<50000 else 29
        data.observe(t, score, 1, c)
    result = data.snapshot()
    assert result.fraction == 80
    assert result.coverage == pytest.approx(100*50/60)
    assert result.aligned == 40000
    assert result.elapsed == 60000
    assert result.valid == 50000


def test_fps_independent_and_reference_change():
    c = OrientationConfig()
    for step in (20,40,100):
        data = Totals("A","run")
        for t in range(0,4001,step):
            data.observe(t,100,1,c)
        for t in range(4100,6101,step):
            data.observe(t,1,2,c)
        assert data.snapshot().fraction == pytest.approx(100*4/6)
        assert data.snapshot().valid == 6000
        data.observe(7300,100,2,c)
        assert data.snapshot().valid == 6000
        assert data.snapshot().elapsed == 7300
    assert above(30,80,70)==above(80,30,70)==.2
    assert above(70,70,70)==1


def test_history_sensor_integration():
    conf = OrientationConfig(calibration_min_samples=2, calibration_seconds=.1)
    estimator = VisualOrientationEstimator(conf)
    def row(i, good=True):
        return OrientationObservation("A","run",i,i*100,1,0,0,0,(.5,.5),(.5,.5),good)
    estimator.calibrate([row(0),row(1)])
    def process(packet):
        return Obj(visual_orientation=estimator.update(row(packet.i,packet.i!=20)),association_status="matched")
    total = Totals("A","run")
    wrapped = ObservedSession(Obj(process=process,orientation=estimator),total)
    for i in range(2,43):
        wrapped.process(Obj(i=i,media_time_s=i*.1))
    # 4 s între observații, dintre care 0,2 s în jurul cadrului invalid.
    assert total.snapshot().valid==3800
    assert total.snapshot().fraction==100


def test_automatic_csv_and_movie(tmp_path):
    total = Totals("S02","run_02",save=True)
    conf = OrientationConfig()
    base = Obj(directory=tmp_path, orientation=VisualOrientationEstimator(conf),
               process=lambda packet:Obj(visual_orientation=None),close=lambda reason:None)
    wrapper = ObservedSession(base,total)
    img = np.zeros((79,101,3),dtype=np.uint8)
    img[:,:,2]=245
    for i in range(20):
        wrapper.process(Obj(frame_id=i,media_time_s=.1*i,image=img))
    wrapper.close()
    assert total.snapshot().video=="saved"
    video=cv2.VideoCapture(str(tmp_path/"zona.avi"))
    try:
        ok,picture=video.read()
        assert ok and picture.shape==(78,100,3) and picture[30,30,2]>210
        assert int(video.get(cv2.CAP_PROP_FRAME_COUNT))==20
    finally:
        video.release()
    assert len((tmp_path/"timp_video.csv").read_text().splitlines())==21
    with (tmp_path/"orientare_sesiune.csv").open(encoding="utf-8-sig") as f:
        row=next(csv.DictReader(f))
        assert row["aligned_pct_of_valid"]=="" and row["unknown_s"]=="1.9"


def test_recording_off_unless_enabled(tmp_path):
    total=Totals("A","run")
    base=Obj(directory=tmp_path,orientation=VisualOrientationEstimator(),
             process=lambda packet:Obj(visual_orientation=None),close=lambda reason:None)
    wrapper=ObservedSession(base,total)
    wrapper.process(Obj(media_time_s=0))
    wrapper.close()
    assert not (tmp_path/"zona.avi").exists()
    assert not (tmp_path/"timp_video.csv").exists()


def test_movie_timeline_marks_repeats_without_filling_long_gaps(tmp_path):
    total = Totals("S01", "run", save=True)
    movie = RegionMovie(tmp_path, total)
    image = np.zeros((64, 64, 3), dtype=np.uint8)
    for frame_id, timestamp in enumerate((1.0, 1.3, 2.1, 2.2)):
        movie.add(Obj(frame_id=frame_id, media_time_s=timestamp, image=image))
    movie.close()

    with (tmp_path / "timp_video.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert total.snapshot().video == "saved"
    assert [int(row["avi_index"]) for row in rows] == list(range(6))
    assert [int(row["source_frame"]) for row in rows] == [0, 0, 0, 1, 2, 3]
    assert [int(row["repeated"]) for row in rows] == [0, 1, 1, 0, 0, 0]
    assert [float(row["source_s"]) for row in rows] == [1.0, 1.0, 1.0, 1.3, 2.1, 2.2]


def test_split_grid(monkeypatch,hub):
    monkeypatch.setattr("sesiune_video.meet.list_windows",lambda:[])
    dialog=MeetDialog(hub,4)
    try:
        assert not dialog.record.isChecked()
        dialog.canvas.regions=[Region(0,0,321,239,321,239)]
        dialog.update_count()
        dialog.split.click()
        parts=dialog.canvas.regions
        assert len(parts)==4
        assert sum(a.w*a.h for a in parts)==321*239
        assert not any(a.overlaps(b) for i,a in enumerate(parts) for b in parts[i+1:])
        dialog.record.setChecked(True)
        dialog.clear_session()
        assert not dialog.record.isChecked()
    finally:
        dialog.reject()


def test_workers_summary_ui_and_csv(qtbot,hub,clip,monkeypatch,tmp_path):
    hub.connect_batch([("file",clip,LEFT),("file",clip,RIGHT)])
    qtbot.waitUntil(lambda: all(not c.current_run for c in hub.cards.values()), timeout=5000)
    hub.sync_wall()
    hub.compact.show()
    hub.update_guides()
    assert "Aliniat —" in hub.tiles["S01"].summary.text()
    assert "Acoperire" in hub.compact.rows[0][1].text()
    path=tmp_path/"sesiune.csv"
    monkeypatch.setattr(QFileDialog,"getSaveFileName",lambda *args:(str(path),""))
    hub.save_csv.click()
    with path.open(encoding="utf-8-sig") as f:
        rows=list(csv.DictReader(f))
    assert [r["source_id"] for r in rows]==["S01","S02"]
    assert all(r["video_status"]=="off" and float(r["elapsed_s"])>.7 for r in rows)
    assert all(r["aligned_pct_of_valid"]=="" for r in rows)


def test_recording_channels_end_to_end(qtbot,hub,clip,tmp_path):
    original=hub.sessions.original
    def with_directory(source,run):
        base=original(source,run)
        folder=tmp_path/source.source_id
        folder.mkdir()
        class WithOutput:
            directory=folder
            def __getattr__(self,key): return getattr(base,key)
        return WithOutput()
    hub.sessions.original=with_directory
    hub.connect_batch([("file",clip,LEFT),("file",clip,RIGHT)],record=True)
    qtbot.waitUntil(lambda: all(not c.current_run for c in hub.cards.values()), timeout=5000)
    for key,component in [("S01",0),("S02",2)]:
        f=cv2.VideoCapture(str(tmp_path/key/"zona.avi"))
        try:
            ok,img=f.read()
            assert ok and img.shape==(96,80,3) and img[5,5,component]>205
        finally:
            f.release()
        assert (tmp_path/key/"orientare_sesiune.csv").exists()


def test_static_window_waits_for_new_content(monkeypatch):
    from . import capture
    from PySide6.QtMultimedia import QWindowCapture
    from threading import Event
    win=Obj(description=lambda:"Demo",isValid=lambda:True)
    monkeypatch.setattr(QWindowCapture,"capturableWindows",lambda:[Obj(description=win.description)])
    dummy=Obj(feed=Obj(closed=False),window=win,title="Demo",shape=(600,480),last=0,last_check=0,
              dirty=Event(),fail=lambda error:pytest.fail(error))
    monkeypatch.setattr(capture,"monotonic",lambda:35)
    capture.Capture.poll(dummy)
    assert dummy.last==0


def test_recording_shared_live_feed(qtbot, hub, tmp_path):
    from PySide6.QtCore import QObject, Signal
    from .readers import WindowFeed
    class Window(QObject):
        failed = Signal(str)
        def __init__(self):
            super().__init__()
            self.feed = WindowFeed()
        def stop(self):
            self.feed.stop()
    cap = Window()
    original = hub.sessions.original
    def with_directory(source,run):
        base=original(source,run)
        folder=tmp_path/source.source_id
        folder.mkdir()
        class WithOutput:
            directory=folder
            def __getattr__(self,key): return getattr(base,key)
        return WithOutput()
    hub.sessions.original=with_directory
    hub.connect_batch([("network","window:synthetic",r) for r in (LEFT,RIGHT)],capture=cap,record=True)
    img=np.zeros((96,160,3),dtype=np.uint8)
    img[:,:80,0]=220
    img[:,80:,2]=240
    timer=QTimer(hub)
    timer.timeout.connect(lambda:cap.feed.put(img))
    timer.start(55)
    def state(key):
        return hub.sessions.get(hub.cards[key].last_run).video
    try:
        qtbot.waitUntil(lambda: all(state(key)=="recording" for key in hub.cards), timeout=5000)
        hub.tiles["S01"].stop.click()
        qtbot.waitUntil(lambda: state("S01")=="saved", timeout=5000)
        assert state("S02")=="recording" and not cap.feed.closed
        hub.stop_everything()
        qtbot.waitUntil(lambda: state("S02")=="saved", timeout=5000)
        assert cap.feed.closed
    finally:
        timer.stop()
    for key,component in [("S01",0),("S02",2)]:
        v=cv2.VideoCapture(str(tmp_path/key/"zona.avi"))
        try:
            ok,frame=v.read()
            assert ok and frame.shape==(96,80,3) and frame[10,10,component]>205
        finally:
            v.release()
