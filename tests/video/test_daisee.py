import csv
import io
import zipfile

import numpy as np
import pytest

from audience_analysis.video.daisee import build_manifest, parse_labels


def archive_fixture(path, *, overlap=False, invalid_label=False):
    with zipfile.ZipFile(path, "w") as z:
        all_rows = ["ClipID,Boredom,Engagement,Confusion,Frustration "]
        for i,s in enumerate(["Train","Validation","Test"],1):
            person = "100" if overlap else str(i)+"00"
            clip = person+"001"
            line = f"{clip}.avi,0,{4 if invalid_label else i},0,0"
            z.writestr(f"DAiSEE/Labels/{s}Labels.csv", all_rows[0]+"\n"+line+"\n")
            z.writestr(f"DAiSEE/DataSet/{s}.txt",clip+".avi\n")
            # The official label extension need not equal the actual extension.
            z.writestr(f"DAiSEE/DataSet/{s}/{person}/{clip}/{clip}.mp4", b"synthetic non-video bytes for manifest tests only")
            all_rows.append(line)
        z.writestr("DAiSEE/Labels/AllLabels.csv","\n".join(all_rows)+"\n")
    return path


def test_manifest_maps_mp4_to_avi_labels_and_keeps_official_people(tmp_path):
    path = archive_fixture(tmp_path / "synthetic.zip")
    m = build_manifest(path, authorized=True)
    assert m["audit"]["labeled_count"] == 3 and not m["audit"]["participant_overlap"]
    assert {r["labels"]["engagement"] for r in m["clips"]} == {1,2,3}
    assert all(r["archive_member"].endswith(".mp4") for r in m["clips"])
    assert all(r["session_id"] is None for r in m["clips"])
    with pytest.raises(ValueError, match="authorization"): build_manifest(path)


def test_manifest_rejects_participant_leakage_invalid_labels_and_duplicate_ids(tmp_path):
    with pytest.raises(ValueError): build_manifest(archive_fixture(tmp_path / "overlap.zip", overlap=True), authorized=True)
    with pytest.raises(ValueError): build_manifest(archive_fixture(tmp_path / "bad.zip", invalid_label=True), authorized=True)
    with pytest.raises(ValueError): parse_labels(b"ClipID,Boredom,Engagement,Confusion,Frustration\n1.avi,0,1,0,0\n1.mp4,0,1,0,0\n")


def test_sparse_file_reader_matches_sequential_frames_and_timestamps(tmp_path):
    cv2 = pytest.importorskip("cv2")
    from audience_analysis.video.sources import FileSource
    path = tmp_path / "synthetic.avi"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 10., (64,48))
    assert writer.isOpened()
    for i in range(30): writer.write(np.full((48,64,3), i*7, np.uint8))
    writer.release()
    reader = FileSource(path); expected = {}
    try:
        for i in range(30):
            item = reader.read()
            if i in [0,10,20]: expected[i] = item
    finally: reader.close()
    reader = FileSource(path)
    try:
        for i in [0,10,20]:
            index,t,image = reader.read_at_frame(i)
            assert (index,t) == expected[i][:2]
            np.testing.assert_array_equal(image, expected[i][2])
        with pytest.raises(ValueError): reader.read_at_frame(10)
    finally: reader.close()


def test_manifest_import_has_no_optional_ml_or_native_side_effects():
    import subprocess,sys
    code = """
import builtins
original = builtins.__import__
def checked(name,*args,**kwargs):
    if name.split('.')[0] in {'pandas','sklearn','cv2','mediapipe','torch'}:
        raise AssertionError('unexpected optional import: '+name)
    return original(name,*args,**kwargs)
builtins.__import__=checked
import audience_analysis.video.daisee
print('MANIFEST_IMPORT_PURE')
"""
    result=subprocess.run([sys.executable,"-c",code],capture_output=True,text=True,timeout=15)
    assert result.returncode==0,result.stderr
    assert "MANIFEST_IMPORT_PURE" in result.stdout


def test_corrupt_zip_member_is_recorded_without_fabricating_features(tmp_path,monkeypatch):
    pytest.importorskip("cv2")
    from audience_analysis.video.daisee import _extract_job
    class CorruptArchive:
        def __init__(self,*args): pass
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def read(self,name): raise zipfile.BadZipFile("Bad CRC-32 for synthetic member")
    monkeypatch.setattr("audience_analysis.video.daisee.zipfile.ZipFile",CorruptArchive)
    (tmp_path/'tmp').mkdir();(tmp_path/'clips').mkdir()
    row={"clip_id":"123","participant_id":"P1","split":"train","labels":{"engagement":2},"label_origin":"synthetic",
         "archive_member":"DAiSEE/DataSet/Train/P1/123/123.avi"}
    clip,status=_extract_job(("unused.zip",row,"unused.task","synthetic-pp",str(tmp_path)))
    import json
    result=json.loads((tmp_path/'clips/123.json').read_text())
    assert clip=="123" and status=="EXTRACTION_ERROR" and "BadZipFile" in result["error"]
    assert result["yaw_mean"] is None and result["sample_count"]==0
