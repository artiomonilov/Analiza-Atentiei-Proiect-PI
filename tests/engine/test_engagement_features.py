"""Synthetic geometry only; no attention/engagement validation."""
from dataclasses import replace
from types import SimpleNamespace as NS

import pytest

from audience_analysis.engine.engagement_features import FeatureWindowBuilder, FEATURES, FeatureWindow
from audience_analysis.eye_features import EyeFeatures, EyesResult
from audience_analysis.head_pose import HeadPose
from audience_analysis.video_processor import measurement


def observation(i, *, yaw=2., face=True, run="R1", track=1, epoch=0):
    pose = HeadPose(yaw=yaw, pitch=0., roll=0., valid=True)
    eyes = EyesResult(EyeFeatures("left", ear=.3, iris_position=(.5,.5)), EyeFeatures("right", ear=.3, iris_position=(.5,.5)))
    m = measurement(i*1000, i, face, pose, eyes, "video_pos_msec", 30.)
    return NS(source_id="S1", run_id=run, track_id=track if face else None, capture_epoch=epoch,
              timestamp_ms=i*1000, frame_index=i, measurement=m,
              association_status="matched" if face else "no_face", calibration_status={"profile_applied": False, "eye_baselines": []})


def window():
    b = FeatureWindowBuilder("S1", "R1", "test-pp")
    for i in range(10): b.add(observation(i))
    return b.finish()


def test_clip_aggregation_availability_and_circular_angles():
    b = FeatureWindowBuilder("S1", "R1", "test-pp")
    for i in range(10): b.add(observation(i, yaw=179. if i%2 else -179.))
    w = b.finish()
    assert w.sample_count == 10 and w.status == "OK"
    assert w.features["face_coverage"] == pytest.approx(1)
    assert abs(w.features["yaw_mean"]) == pytest.approx(180)
    assert w.features["yaw_std"] == pytest.approx(1)
    assert w.features["yaw_speed"] == pytest.approx(2)
    assert set(w.features) == set(FEATURES)


def test_missing_no_face_and_track_change_never_become_zero_geometry():
    b = FeatureWindowBuilder("S1", "R1", "test-pp")
    for i in range(10): b.add(observation(i, face=False))
    w = b.finish()
    assert w.status == "NO_FACE" and w.features["yaw_mean"] is None and w.features["face_coverage"] == 0
    b = FeatureWindowBuilder("S1", "R1", "test-pp")
    for i in range(10): b.add(observation(i, track=1 if i<5 else 2))
    assert b.finish().status == "TRACK_CHANGED" and b.finish().track_id is None


def test_source_run_epoch_frame_and_calibration_are_checked():
    for kwargs in [{"run":"R2"}, {"epoch":1}]:
        with pytest.raises(ValueError): FeatureWindowBuilder("S1", "R1", "pp").add(observation(0, **kwargs))
    o = observation(0); o.measurement = replace(o.measurement, frame_index=1)
    with pytest.raises(ValueError, match="frame mismatch"): FeatureWindowBuilder("S1","R1","pp").add(o)
    o = observation(0); o.measurement = replace(o.measurement, head_pose_calibrated=True)
    with pytest.raises(ValueError, match="calibrated"): FeatureWindowBuilder("S1","R1","pp").add(o)
    b = FeatureWindowBuilder("S1","R1","pp"); b.add(observation(0))
    with pytest.raises(ValueError): b.add(observation(0))


def test_low_coverage_window_and_nonfinite_schema():
    b = FeatureWindowBuilder("S1","R1","pp")
    for i in range(3): b.add(observation(i))
    assert b.finish().status == "INSUFFICIENT_DATA"
    w = window()
    with pytest.raises(ValueError): replace(w, features={**w.features, "yaw_mean": float("nan")})
    with pytest.raises(ValueError): replace(w, features={**w.features, "new_field": 1})


def test_shared_extractor_samples_before_geometry_and_rejects_stale_context(monkeypatch,tmp_path):
    import numpy as np
    from audience_analysis.engine.engagement_extraction import P2FeatureStream
    from audience_analysis.contracts import FramePacket,SourceConfig
    from audience_analysis.video.preprocessing import FaceDetection
    from audience_analysis.contracts import Status
    monkeypatch.setattr("audience_analysis.engine.engagement_extraction.runtime_preprocessing",lambda p:("pp",{},{}))
    calls=[]
    class Detector:
        def detect(self,image): return FaceDetection(Status.OK,((0,0,64,48),),(image,))
    class Session:
        def __init__(self,*args): pass
        def process(self,packet):
            calls.append(packet.frame_id)
            o=observation(round(packet.media_time_s));o.frame_index=packet.frame_id
            o.measurement=replace(o.measurement,frame_index=packet.frame_id)
            return o
        def close(self): calls.append("closed")
    source=SourceConfig("S1","Synthetic","file",str(tmp_path/'synthetic.avi'))
    stream=P2FeatureStream(source,"R1",tmp_path/'mock.task',"pp",detector_factory=Detector,session_factory=Session)
    for i in range(50): stream.add(FramePacket("S1","R1",i,i/5,np.zeros((48,64,3),np.uint8)))
    assert calls == list(range(0,50,5))
    assert stream.finish().sample_count==10
    with pytest.raises(ValueError): stream.add(FramePacket("S1","R2",50,10,np.zeros((48,64,3),np.uint8)))
    stream.close()
    with pytest.raises(ValueError): stream.add(FramePacket("S1","R1",50,10,np.zeros((48,64,3),np.uint8)))
