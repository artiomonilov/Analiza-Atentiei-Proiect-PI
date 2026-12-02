"""All encoders and inputs used in these tests are explicit software fixtures."""
from dataclasses import replace
from types import SimpleNamespace as NS

import numpy as np
import pytest

from audience_analysis.ai.video_representation import (FrozenMobileNet,VideoMeanPredictor,mean_pool,encode_prepared,
                                                      export_visual_package,fit_linear_head,resource_status)
from audience_analysis.ai.predictor import ModelUnavailableError,RealPredictor
from audience_analysis.video.visual_sampling import VisualConfig,prepare_visual_frames,validate_visual_sequence
from audience_analysis.contracts import PreparedSequence


def test_missing_pretrained_resource_never_becomes_random_model(tmp_path):
    assert resource_status(tmp_path/'absent.pth')['status']=='MODEL_UNAVAILABLE'
    with pytest.raises(ModelUnavailableError):FrozenMobileNet(tmp_path/'absent.pth','0'*64)
    assert VideoMeanPredictor(tmp_path/'absent').predict(None)['levels'] is None
    with pytest.raises(ValueError):export_visual_package(tmp_path/'bad',NS(pretrained_verified=False),None,VisualConfig(),{})


def test_temporal_mean_pooling_and_missing_or_invalid_embeddings():
    x=np.arange(10*576,dtype=np.float32).reshape(10,576)
    np.testing.assert_array_equal(mean_pool(x),x.mean(axis=0))
    with pytest.raises(ValueError):mean_pool(x[:1])
    with pytest.raises(ValueError):mean_pool(np.full((10,576),np.nan))


def test_sampling_order_and_preprocessing_identity():
    config=VisualConfig();x=np.zeros((10,3,224,224),np.float32)
    s=PreparedSequence(x,tuple(range(10)),config.preprocessing_id);validate_visual_sequence(s,config)
    with pytest.raises(ValueError):validate_visual_sequence(PreparedSequence(x,tuple(range(10)),'old-nearest'),config)
    with pytest.raises(ValueError):validate_visual_sequence(PreparedSequence(x,tuple(i*.5 for i in range(10)),config.preprocessing_id),config)
    with pytest.raises(ValueError):prepare_visual_frames([np.zeros((2,2,3),np.uint8)],(0,),config)


def test_official_rgb_transform_and_no_double_normalization():
    pytest.importorskip('torchvision')
    config=VisualConfig(frames=2);bgr=np.zeros((300,400,3),np.uint8);bgr[:,:,2]=255
    s=prepare_visual_frames([bgr,bgr],(0,9),config)
    expected=np.array([(1-.485)/.229,-.456/.224,-.406/.225])
    np.testing.assert_allclose(s.frames[0,:,100,100],expected,rtol=1e-6)
    assert s.frames.shape==(2,3,224,224) and s.frames.dtype==np.float32
    with pytest.raises(ValueError):prepare_visual_frames([s.frames[0],s.frames[1]],(0,9),config)


def test_native_encoder_fixture_determinism_frozen_batchnorm_and_cpu(monkeypatch):
    torch=pytest.importorskip('torch');pytest.importorskip('torchvision')
    monkeypatch.setattr(torch.hub,'load_state_dict_from_url',lambda *a,**k:pytest.fail('network-backed weights forbidden'))
    from audience_analysis.ai.models import build_baseline
    torch.manual_seed(42);torch.set_num_threads(1)
    model=build_baseline();model.train()
    assert not model.encoder.training and all(not p.requires_grad for p in model.encoder.parameters())
    config=VisualConfig(frames=2);s=PreparedSequence(np.zeros((2,3,224,224),np.float32),(0.,9.),config.preprocessing_id)
    before={k:v.clone() for k,v in model.encoder.state_dict().items()}
    a=encode_prepared(s,model.encoder,config);b=encode_prepared(s,model.encoder,config)
    np.testing.assert_array_equal(a,b)
    assert a.shape==(2,576)
    assert all(torch.equal(v,model.encoder.state_dict()[k]) for k,v in before.items())
    # In-memory software fixture only; no trained-package claim.
    adapter=VideoMeanPredictor.__new__(VideoMeanPredictor)
    adapter.encoder=model.encoder;adapter.model=torch.nn.Linear(576,4).eval();adapter.config=config;adapter.reason=None
    with torch.no_grad():
        adapter.model.weight.zero_();adapter.model.bias.copy_(torch.tensor([0.,0.,0.,1.]))
    prediction=adapter.predict(s)
    assert prediction['status']=='OK' and prediction['levels']=={'engagement':3}
    assert not prediction['validated_for_attention'] and len(prediction['probabilities_daisee'])==4
    assert adapter.predict(s,live=True)['status']=='LIVE_DISABLED'
    assert adapter.predict(s,live=True)['levels'] is None


def test_linear_head_training_is_software_only_and_deterministic():
    torch=pytest.importorskip('torch');pytest.importorskip('sklearn')
    torch.set_num_threads(1)
    rng=np.random.default_rng(2);x=rng.normal(size=(24,576)).astype(np.float32);y=np.arange(24)%4
    a,meta=fit_linear_head(x,y,x[:8],y[:8],max_epochs=3,patience=2)
    b,_=fit_linear_head(x,y,x[:8],y[:8],max_epochs=3,patience=2)
    assert meta['epochs']<=3
    assert all(torch.equal(v,b.state_dict()[k]) for k,v in a.state_dict().items())


def test_visual_package_cannot_masquerade_as_p1_nearest_neighbor(tmp_path):
    import json
    (tmp_path/'manifest.json').write_text(json.dumps({'format':'frozen-mnv3-mean-v1'}))
    with pytest.raises(ModelUnavailableError):RealPredictor(tmp_path)
