import csv

import pytest

from audience_analysis.video.stage12_cache import primary_rows


def fixture(tmp_path):
    manifest={'format':'daisee-p2-manifest-v1','source':{'research_authorized':True},'clips':[
        {'clip_id':'1','participant_id':'P1','split':'train','labels':{'engagement':0}},
        {'clip_id':'2','participant_id':'P1','split':'train','labels':{'engagement':2}},
        {'clip_id':'3','participant_id':'P2','split':'validation','labels':{'engagement':3}}]}
    path=tmp_path/'cohort.csv'
    rows=[{'clip_id':'1','participant_id':'P1','split':'train','engagement':'0','status':'OK','video_sha256':'a'},
          {'clip_id':'2','participant_id':'P1','split':'train','engagement':'2','status':'TRACK_CHANGED','video_sha256':'b'}]
    def save():
        with path.open('w',newline='') as stream:
            w=csv.DictWriter(stream,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    save();return manifest,path,rows,save


def test_primary_visual_cohort_preserves_exclusions_and_blocks_test(tmp_path):
    manifest,path,_,_=fixture(tmp_path)
    included,excluded=primary_rows(manifest,path,'train')
    assert [r['clip_id'] for r in included]==['1']
    assert included[0]['expected_video_sha256']=='a'
    assert excluded==[{'clip_id':'2','prior_status':'TRACK_CHANGED'}]
    with pytest.raises(ValueError,match='test'):primary_rows(manifest,path,'test')


def test_primary_cohort_refuses_missing_duplicate_and_relabeled_clips(tmp_path):
    manifest,path,rows,save=fixture(tmp_path)
    rows[0]['engagement']='1';save()
    with pytest.raises(ValueError,match='label mismatch'):primary_rows(manifest,path,'train')
    rows[0]['engagement']='0';rows.pop();save()
    with pytest.raises(ValueError,match='official labeled split'):primary_rows(manifest,path,'train')
    rows.append(rows[0].copy());save()
    with pytest.raises(ValueError,match='Duplicate'):primary_rows(manifest,path,'train')
