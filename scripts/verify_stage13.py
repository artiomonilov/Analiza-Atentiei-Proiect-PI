"""Actual ROI packages: checkpoint, frozen parameters, cached/direct CPU parity."""
import argparse
import json
from pathlib import Path
import tempfile
import time
import zipfile

import numpy as np
import torch

from audience_analysis.ai.roi_model import RoiPredictor,pretrained_model
from audience_analysis.ai.stage13_training import load_roi,PrefixDataset,evaluate_prefix
from audience_analysis.ai.stage12_training import fit_head,resources
from audience_analysis.ai.feature_engagement.training import load_features,metrics
from audience_analysis.ai.predictor import RealPredictor,ModelUnavailableError
from audience_analysis.video.face_roi import RoiPreprocessor,read_clip
from audience_analysis.video.preprocessing import DEFAULT_DETECTOR_PATH
from audience_analysis.video.daisee import sha256,write_json


def verify(models,train_cache,val_cache,manifest_path,cohort_csv,weights,config_path,archive,output):
    output=Path(output)
    if output.exists():raise FileExistsError(output)
    models=Path(models);r=json.loads((models/'comparison.json').read_text());c=json.loads(Path(config_path).read_text())
    official=json.loads(Path(manifest_path).read_text());primary=load_features(cohort_csv)
    x,y,ti,tp,tf,te,tm=load_roi(train_cache,'train',official,primary,config_path,c['checkpoint_sha256'])
    v,vy,vi,vp,vf,ve,vm=load_roi(val_cache,'validation',official,primary,config_path,c['checkpoint_sha256'])
    if tp&vp:raise ValueError('Participant overlap')
    torch.set_num_threads(2)
    original=pretrained_model(weights,c['checkpoint_sha256']);a=RoiPredictor(models/'A_frozen');b=RoiPredictor(models/'B_partial')
    if a.model is None or b.model is None:raise ValueError((a.reason,b.reason))
    for name,tensor in original.state_dict().items():
        if not name.startswith('head.') and not torch.equal(tensor,a.model.state_dict()[name]):raise ValueError('Frozen A encoder differs from official ImageNet weights')
    for name,p in b.model.named_parameters():
        if not p.requires_grad and not torch.equal(a.model.state_dict()[name],p):raise ValueError('B changed frozen parameter: '+name)
    for name,t in b.model.named_buffers():
        if not torch.equal(a.model.state_dict()[name],t):raise ValueError('B changed BatchNorm buffer')
    changed=[name for name,p in b.model.named_parameters() if name.startswith('tail.') and p.requires_grad and not torch.equal(a.model.state_dict()[name],p)]
    if not changed:raise ValueError('B tail was not fine-tuned')
    evidence={}
    for name,predictor in [('A_frozen',a),('B_partial',b)]:
        package=models/name;spec=r['variants'][name]
        if sha256(package/'manifest.json')!=spec['manifest_sha256'] or sha256(package/'weights.pt')!=spec['weights_sha256']:raise ValueError('Package hash failed')
        for filename,digest in predictor.manifest['payload_sha256'].items():
            if sha256(package/filename)!=digest:raise ValueError('Package sidecar integrity failed')
        if predictor.manifest['roi_detector_asset']['sha256']!=sha256(DEFAULT_DETECTOR_PATH):raise ValueError('ROI asset mismatch')
        with np.load(package/'validation-predictions.npz',allow_pickle=False) as z:
            saved=z['probabilities'];np.testing.assert_array_equal(z['clip_id'],np.asarray(vi));np.testing.assert_array_equal(z['labels'],vy)
        actual,_=evaluate_prefix(predictor.model,PrefixDataset(vf,vy),32)
        np.testing.assert_allclose(saved,actual,rtol=5e-5,atol=1e-6)
        np.testing.assert_array_equal(saved.argmax(1),actual.argmax(1))
        actual_metrics=metrics(vy,actual)
        for metric in ['accuracy','balanced_accuracy','macro_f1','ordinal_mae','confusion_matrix','per_class']:
            if actual_metrics[metric]!=spec['validation'][metric]:raise ValueError('Saved/loaded classification differs')
        if predictor.predict(None,live=True)['status']!='LIVE_DISABLED':raise ValueError('Live guard failed')
        try:RealPredictor(package)
        except ModelUnavailableError:pass
        else:raise ValueError('Incompatible ROI package accepted by RealPredictor')
        evidence[name]={'cpu_load':True,'validation_classification_exact_match':True,
                        'maximum_probability_difference':float(np.max(abs(saved-actual))),'real_predictor_compatible':False}
    # Repeat the frozen A head, with exactly the preregistered head configuration.
    hc={'seed':c['seed'],'variants':['unweighted'],'learning_rate':c['A_frozen']['learning_rate'],
        'max_epochs':c['A_frozen']['max_epochs'],'early_stopping_patience':c['A_frozen']['early_stopping_patience']}
    head,p,training=fit_head(x,y,v,vy,hc,'unweighted')
    if any(not torch.equal(t,a.model.head.state_dict()[n]) for n,t in head.state_dict().items()):raise ValueError('A head deterministic refit failed')
    evidence['A_frozen']['deterministic_refit_exact']=True
    best=r['variants']['B_partial']['training']['best_epoch']
    checkpoint=torch.load(models/'B-epochs'/f'epoch-{best:03d}.pt',map_location='cpu',weights_only=True)
    if any(not torch.equal(t,checkpoint['model'][n]) for n,t in b.model.state_dict().items()):raise ValueError('B package is not its best checkpoint')
    samples=[];rows={s['clip_id']:s for s in official['clips'] if s['split']=='validation'}
    import cv2
    cv2.setNumThreads(1);torch.set_num_threads(2)
    preprocessor=RoiPreprocessor(a.config)
    with zipfile.ZipFile(archive) as z:
        for clip in vi[:3]:
            with tempfile.TemporaryDirectory(prefix='parity-',dir=output.parent) as directory:
                path=Path(directory)/('video'+Path(rows[clip]['archive_member']).suffix);path.write_bytes(z.read(rows[clip]['archive_member']))
                start=time.perf_counter();prepared=read_clip(path,preprocessor);pre_s=time.perf_counter()-start
                if prepared.sequence is None:raise ValueError('ROI preprocessing not reproducible on actual validation clip')
                index=vi.index(clip)
                for name,predictor in [('A_frozen',a),('B_partial',b)]:
                    start=time.perf_counter();result=predictor.predict(prepared.sequence);model_s=time.perf_counter()-start
                    with np.load(models/name/'validation-predictions.npz',allow_pickle=False) as stored:expected=stored['probabilities'][index]
                    if result['status']!='OK':raise ValueError(result)
                    np.testing.assert_allclose(result['probabilities_daisee'],expected,rtol=5e-5,atol=1e-6)
                    if result['levels']['engagement']!=int(expected.argmax()):raise ValueError('Direct/cache label mismatch')
                    samples.append({'clip_id':clip,'variant':name,'ROI_preprocessing_seconds':pre_s,'model_seconds':model_s,'direct_cache_label_match':True})
    result={'format':'stage13-verification-v1','variants':evidence,'A_encoder_matches_official':True,
            'roi_detector_asset':{'path':str(DEFAULT_DETECTOR_PATH),'sha256':sha256(DEFAULT_DETECTOR_PATH)},
            'B_frozen_parameters_and_all_BN_unchanged_from_A':True,'B_changed_tail_parameters':changed,
            'B_best_checkpoint_verified':best,'real_validation_parity':samples,'runtime':resources(),
            'test_evaluated':False,'live_enabled':False,'validated_for_attention':False}
    write_json(output,result);print(json.dumps(result,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ['models','train_cache','validation_cache','manifest','cohort_csv','weights','config','archive']:p.add_argument(n)
    p.add_argument('--out',required=True);a=p.parse_args()
    verify(a.models,a.train_cache,a.validation_cache,a.manifest,a.cohort_csv,a.weights,a.config,a.archive,a.out)
