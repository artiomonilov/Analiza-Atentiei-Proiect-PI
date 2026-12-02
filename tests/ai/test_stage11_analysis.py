import numpy as np
import pytest

pytest.importorskip('sklearn');pytest.importorskip('pandas')
from audience_analysis.ai.stage11_analysis import median_level,constant_probabilities,acceptance
from audience_analysis.video.cache_embeddings import verify_rows


def test_ordinal_median_and_constant_baselines():
    assert median_level([0,2,3,3])==2
    assert median_level([0,0,1,3])==0
    p=constant_probabilities(2,5)
    assert p.shape==(5,4) and (p[:,2]==1).all() and (p.sum(axis=1)==1).all()


def test_acceptance_requires_balanced_metrics_and_ordinal_mae():
    from pathlib import Path
    import json
    protocol=json.loads((Path(__file__).parents[2]/'configs/stage11-acceptance.json').read_text())
    base={'macro_f1':.2,'balanced_accuracy':.25,'ordinal_mae':.5}
    good={'macro_f1':.3,'balanced_accuracy':.4,'ordinal_mae':.4}
    support={str(i):20 for i in range(4)}
    assert acceptance(good,base,base,support,19,protocol)['passes_validation_gates']
    assert not acceptance({**good,'ordinal_mae':.6},base,base,support,19,protocol)['passes_validation_gates']
    assert not acceptance(good,base,base,{**support,'0':3},19,protocol)['passes_validation_gates']
    assert not acceptance(good,base,base,support,19,protocol)['ready_for_live']


def test_visual_manifest_split_identity_and_seen_test_guard():
    m={'format':'daisee-p2-manifest-v1','source':{'research_authorized':True},'clips':[
        {'clip_id':'1','participant_id':'P1','split':'train','labels':{'engagement':2}},
        {'clip_id':'2','participant_id':'P2','split':'test','labels':{'engagement':3}}]}
    assert len(verify_rows(m,'train'))==1
    with pytest.raises(ValueError):verify_rows(m,'test')
    assert len(verify_rows(m,'test',allow_seen_test=True))==1
    m['clips'][1]['participant_id']='P1'
    with pytest.raises(ValueError,match='leakage'):verify_rows(m,'train')


def test_embedding_cache_hash_labels_temporal_order_and_fixture_provenance(tmp_path):
    import json
    from audience_analysis.ai.visual_experiment import load_embedding_rows
    from audience_analysis.video.visual_sampling import VisualConfig
    from audience_analysis.video.daisee import sha256
    c=VisualConfig();path=tmp_path/'1.npz'
    np.savez_compressed(path,features=np.ones((10,576),np.float32),sample_times_s=np.arange(10),
                        backbone_sha256=np.array('synthetic'),preprocessing_id=np.array(c.preprocessing_id))
    m={'format':'daisee-visual-embeddings-v1','config':c.__dict__,'pretrained_verified':False,'is_software_fixture':True,
       'split':'train','backbone_sha256':'synthetic','preprocessing_id':c.preprocessing_id,
       'records':[{'clip_id':'1','participant_id':'P1','split':'train','engagement':2,'status':'OK','file':'1.npz','sha256':sha256(path)}]}
    p=tmp_path/'manifest.json';p.write_text(json.dumps(m));expected={'1':('P1','train',2)}
    with pytest.raises(ValueError):load_embedding_rows(tmp_path,'train','synthetic',expected,{'1'})
    x,y,people,ids,_=load_embedding_rows(tmp_path,'train','synthetic',expected,{'1'},software_test=True)
    assert x.shape==(1,576) and y.tolist()==[2] and people=={'P1'} and ids==['1']
    with pytest.raises(ValueError):load_embedding_rows(tmp_path,'train','synthetic',{'1':('P1','train',1)},{'1'},software_test=True)
    m['records'][0]['split']='validation';p.write_text(json.dumps(m))
    with pytest.raises(ValueError,match='split mismatch'):
        load_embedding_rows(tmp_path,'train','synthetic',{'1':('P1','validation',2)},{'1'},software_test=True)
    m['records'][0]['split']='train';p.write_text(json.dumps(m))
    path.write_bytes(b'broken')
    with pytest.raises(ValueError):load_embedding_rows(tmp_path,'train','synthetic',expected,{'1'},software_test=True)


def test_visual_training_blocked_before_reading_data_when_pretrained_is_absent(tmp_path):
    from audience_analysis.ai.visual_experiment import train_cached
    from audience_analysis.ai.predictor import ModelUnavailableError
    with pytest.raises(ModelUnavailableError):train_cached('unused','unused','unused','unused',tmp_path/'absent.pth','unavailable','unused',tmp_path/'output')
    assert not (tmp_path/'output').exists()


def test_saved_ordinal_heads_keep_probabilities_and_feature_order(tmp_path):
    import joblib
    import pandas as pd
    from sklearn.linear_model import LogisticRegression
    from audience_analysis.ai.stage11_analysis import ordinal_probabilities
    rng=np.random.default_rng(3)
    x=pd.DataFrame(rng.normal(size=(80,3)),columns=['ear','iris_x','coverage'])
    y=np.arange(80)%4
    heads=[LogisticRegression().fit(x,y>k) for k in range(3)]
    before=ordinal_probabilities(heads,x)
    path=tmp_path/'ordinal.joblib';joblib.dump({'models':heads,'features':list(x),'classes':[0,1,2,3]},path)
    loaded=joblib.load(path)
    np.testing.assert_array_equal(before,ordinal_probabilities(loaded['models'],x.loc[:,loaded['features']]))
    assert (before>=0).all() and np.allclose(before.sum(axis=1),1)
