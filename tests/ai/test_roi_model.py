import os

import numpy as np
import pytest


def test_partial_tuning_changes_tail_only_and_keeps_all_batchnorm_frozen():
    torch=pytest.importorskip('torch');pytest.importorskip('torchvision')
    from audience_analysis.ai.roi_model import empty_model
    torch.set_num_threads(1);torch.manual_seed(42);model=empty_model(partial=True);model.train()
    before={k:v.clone() for k,v in model.state_dict().items()}
    assert not model.prefix.training
    assert all(not m.training and all(not p.requires_grad for p in m.parameters()) for m in model.modules() if isinstance(m,torch.nn.BatchNorm2d))
    opt=torch.optim.Adam([p for p in model.parameters() if p.requires_grad],lr=.001)
    loss=torch.nn.functional.cross_entropy(model.forward_prefix(torch.randn(2,10,96,7,7)),torch.tensor([0,1]))
    loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1.);opt.step()
    state=model.state_dict()
    assert all(torch.equal(v,state[k]) for k,v in before.items() if k.startswith('prefix.') or 'running_' in k or 'num_batches_tracked' in k)
    assert any(not torch.equal(v,state[k]) for k,v in before.items() if k.startswith('tail.'))
    assert any(not torch.equal(v,state[k]) for k,v in before.items() if k.startswith('head.'))


def test_roi_model_missing_untrained_export_and_input_guards(tmp_path):
    torch=pytest.importorskip('torch');pytest.importorskip('torchvision')
    from audience_analysis.ai.roi_model import RoiPredictor,export_roi,empty_model
    from audience_analysis.video.face_roi import RoiConfig
    model=empty_model()
    assert RoiPredictor(tmp_path/'absent').predict(None)['status']=='MODEL_UNAVAILABLE'
    with pytest.raises(ValueError):export_roi(tmp_path/'fake',model,RoiConfig(),{'real_daisee_training':True})
    with pytest.raises(ValueError):model.forward_prefix(torch.zeros(1,9,96,7,7))


def test_real_pretrained_frozen_prefix_split_matches_complete_encoder():
    torch=pytest.importorskip('torch');pytest.importorskip('torchvision')
    path=os.environ.get('STAGE13_CHECKPOINT')
    if not path:pytest.skip('Explicit local official checkpoint required')
    from audience_analysis.ai.roi_model import pretrained_model,prefix_embeddings
    from audience_analysis.ai.video_representation import FrozenMobileNet
    from audience_analysis.contracts import PreparedSequence
    from audience_analysis.video.face_roi import RoiConfig
    digest='047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f'
    torch.set_num_threads(1);model=pretrained_model(path,digest);original=FrozenMobileNet(path,digest)
    frames=np.random.default_rng(42).normal(size=(10,3,224,224)).astype(np.float32)
    sequence=PreparedSequence(frames,tuple(range(10)),RoiConfig().preprocessing_id)
    p,e=prefix_embeddings(model,sequence)
    with torch.inference_mode():expected=original.encoder(torch.from_numpy(sequence.frames.copy())).numpy()
    np.testing.assert_array_equal(e,expected)
    assert p.shape==(10,96,7,7)
    assert all(not t.requires_grad for t in model.prefix.parameters())
