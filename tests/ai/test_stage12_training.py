import json
import os
from pathlib import Path

import numpy as np
import pytest


def test_weighted_head_is_deterministic_with_train_only_weights():
    torch=pytest.importorskip('torch');pytest.importorskip('pandas');pytest.importorskip('sklearn')
    from audience_analysis.ai.stage12_training import fit_head
    config={'seed':42,'variants':['unweighted','balanced_train_inverse_frequency'],
            'learning_rate':.001,'max_epochs':3,'early_stopping_patience':2}
    rng=np.random.default_rng(5);x=rng.normal(size=(20,576)).astype(np.float32)
    y=np.array([0]*2+[1]*3+[2]*8+[3]*7);v=x[:8];vy=np.arange(8)%4
    a,p,meta=fit_head(x,y,v,vy,config,'balanced_train_inverse_frequency')
    b,q,_=fit_head(x,y,v,vy,config,'balanced_train_inverse_frequency')
    np.testing.assert_array_equal(p,q)
    np.testing.assert_allclose(meta['class_weights'],20/(4*np.bincount(y)))
    assert all(torch.equal(t,b.state_dict()[n]) for n,t in a.state_dict().items())
    assert 1<=meta['best_epoch']<=meta['epochs']<=3
    with pytest.raises(ValueError):fit_head(x,y,v,vy,config,'unregistered')


def test_supplied_official_checkpoint_native_inference_and_integrity():
    torch=pytest.importorskip('torch');pytest.importorskip('torchvision')
    path=os.environ.get('STAGE12_CHECKPOINT')
    if not path:pytest.skip('Explicit local Stage12 checkpoint integration test')
    from audience_analysis.ai.video_representation import FrozenMobileNet
    from audience_analysis.ai.predictor import ModelUnavailableError
    from audience_analysis.contracts import PreparedSequence
    from audience_analysis.video.visual_sampling import VisualConfig
    digest='047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f'
    torch.set_num_threads(1);backbone=FrozenMobileNet(path,digest);config=VisualConfig(frames=2)
    sequence=PreparedSequence(np.zeros((2,3,224,224),np.float32),(0.,9.),config.preprocessing_id)
    a=backbone.encode(sequence,config);b=backbone.encode(sequence,config)
    assert a.shape==(2,576) and np.isfinite(a).all()
    np.testing.assert_array_equal(a,b)
    assert not backbone.encoder.training and all(not p.requires_grad for p in backbone.encoder.parameters())
    with pytest.raises(ModelUnavailableError):FrozenMobileNet(path,'047dcff4'+'0'*56)


def test_actual_stage12_package_loads_offline_and_is_refused_by_realpredictor():
    pytest.importorskip('torchvision')
    path=os.environ.get('STAGE12_MODEL')
    if not path:pytest.skip('Actual trained Stage12 package required; no synthetic export')
    from audience_analysis.ai.video_representation import VideoMeanPredictor
    from audience_analysis.ai.predictor import RealPredictor,ModelUnavailableError
    from audience_analysis.video.visual_sampling import sample_visual_clip
    package=VideoMeanPredictor(path)
    assert package.model is not None,package.reason
    assert package.predict(None,live=True)['status']=='LIVE_DISABLED'
    root=Path(__file__).resolve().parents[2]
    sequence=sample_visual_clip(root/'artifacts/daisee/native-probe.avi',package.config)
    result=package.predict(sequence)
    assert result['status']=='OK' and result['levels']['engagement'] in range(4)
    assert np.isclose(sum(result['probabilities_daisee']),1) and not result['validated_for_attention']
    with pytest.raises(ModelUnavailableError):RealPredictor(path)
    with pytest.raises(ValueError):package.predict(None)
