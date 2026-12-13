import json
import os
from pathlib import Path

import numpy as np
import pytest


def test_original_acceptance_is_not_relaxed_by_roi_attrition():
    pytest.importorskip('torch');pytest.importorskip('sklearn');pytest.importorskip('pandas')
    from audience_analysis.ai.stage13_training import validation_gate
    protocol=json.loads((Path(__file__).parents[2]/'configs/stage11-acceptance.json').read_text())
    easy={'macro_f1':.1,'balanced_accuracy':.25,'ordinal_mae':.6}
    original={'macro_f1':.181363636,'balanced_accuracy':.25,'ordinal_mae':.446504993}
    candidate={'macro_f1':.3,'balanced_accuracy':.4,'ordinal_mae':.41}
    result=validation_gate(candidate,easy,easy,{str(c):20 for c in range(4)},19,protocol,original)
    assert result['validation_gates']['ordinal_mae']
    assert not result['unchanged_original_absolute_gates']['ordinal_mae']
    assert not result['passes_validation_gates'] and not result['ready_for_live']


def test_partial_checkpoint_resume_reproduces_completed_epoch(tmp_path):
    torch=pytest.importorskip('torch');pytest.importorskip('torchvision');pytest.importorskip('sklearn');pytest.importorskip('pandas')
    from audience_analysis.ai.roi_model import empty_model
    from audience_analysis.ai.stage13_training import fit_partial,PrefixDataset
    torch.set_num_threads(1);torch.manual_seed(42)
    initial=empty_model(partial=True);state={k:v.clone() for k,v in initial.state_dict().items()}
    files=[];labels=np.array([0,1,2,3]);rng=np.random.default_rng(1)
    for i in range(4):
        path=tmp_path/f'{i}.npz';np.savez_compressed(path,prefix=rng.normal(size=(10,96,7,7)).astype(np.float32));files.append(path)
    dataset=PrefixDataset(files,labels)
    config={'seed':42,'B_partial':{'threads':1,'backbone_learning_rate':1e-5,'head_learning_rate':1e-4,
            'max_epochs':1,'early_stopping_patience':3,'active_training_budget_minutes':2,'batch_size':2,'gradient_clip_norm':1.}}
    model,p,meta=fit_partial(initial,dataset,dataset,config,tmp_path/'epochs',{'fixture':'software-only'})
    again=empty_model(partial=True);again.load_state_dict(state)
    restored,q,other=fit_partial(again,dataset,dataset,config,tmp_path/'epochs',{'fixture':'software-only'})
    np.testing.assert_array_equal(p,q)
    assert len(list((tmp_path/'epochs').glob('epoch-*.pt')))==1
    assert meta['tail_changed_from_A'] and meta['prefix_and_batchnorm_unchanged']
    assert all(torch.equal(v,restored.state_dict()[k]) for k,v in model.state_dict().items())
    assert other['best_epoch']==1


def test_actual_roi_package_offline_parity_and_realpredictor_refusal():
    torch=pytest.importorskip('torch');pytest.importorskip('torchvision')
    path=os.environ.get('STAGE13_MODEL')
    if not path:pytest.skip('Real trained Stage13 ROI package required')
    from audience_analysis.ai.roi_model import RoiPredictor
    from audience_analysis.ai.predictor import RealPredictor,ModelUnavailableError
    from audience_analysis.video.face_roi import RoiPreprocessor,read_clip
    root=Path(__file__).resolve().parents[2]
    predictor=RoiPredictor(path);assert predictor.model is not None,predictor.reason
    torch.set_num_threads(1)
    prepared=read_clip(root/'artifacts/daisee/native-probe.avi',RoiPreprocessor(predictor.config))
    if prepared.sequence is not None:
        result=predictor.predict(prepared.sequence)
        assert result['status']=='OK' and np.isclose(sum(result['probabilities_daisee']),1)
    assert predictor.predict(None)['levels'] is None
    assert predictor.predict(None,live=True)['status']=='LIVE_DISABLED'
    with pytest.raises(ModelUnavailableError):RealPredictor(path)
