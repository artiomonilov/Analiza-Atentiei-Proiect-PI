"""Verify real Stage12 packages, deterministic refit, and CPU video inference.

Uses train/validation only. No test clips, no model selection, no UI.
"""
import argparse
import json
from pathlib import Path
import tempfile
import time
import zipfile

import numpy as np
import torch

from audience_analysis.ai.stage12_training import fit_head,load_primary,resources
from audience_analysis.ai.video_representation import FrozenMobileNet,VideoMeanPredictor,mean_pool
from audience_analysis.ai.predictor import RealPredictor,ModelUnavailableError
from audience_analysis.video.visual_sampling import sample_visual_clip
from audience_analysis.video.daisee import sha256,write_json


def verify(models,train_cache,val_cache,manifest_path,cohort_csv,weights,archive,output):
    output=Path(output)
    if output.exists():raise FileExistsError(output)
    torch.set_num_threads(1)
    import cv2
    cv2.setNumThreads(1)
    models=Path(models);report=json.loads((models/'comparison.json').read_text());config=report['config']
    backbone=FrozenMobileNet(weights,config['checkpoint_sha256'])
    x,y,v,vy,ti,vi,_,_,_,_=load_primary(train_cache,val_cache,manifest_path,cohort_csv,backbone.sha256)
    verified={}
    for variant,item in report['variants'].items():
        directory=models/variant;predictor=VideoMeanPredictor(directory)
        if predictor.model is None:raise ValueError(predictor.reason)
        if sha256(directory/'manifest.json')!=item['package_manifest_sha256']:raise ValueError('Manifest changed')
        if sha256(directory/'weights.pt')!=item['weights_sha256']:raise ValueError('Weights changed')
        state=torch.load(directory/'weights.pt',map_location='cpu',weights_only=True)
        if any(not torch.equal(t,state['encoder'][n]) for n,t in backbone.encoder.state_dict().items()):raise ValueError('Frozen backbone was changed')
        head,p,meta=fit_head(x,y,v,vy,config,variant)
        if any(not torch.equal(t,state['head'][n]) for n,t in head.state_dict().items()):raise ValueError('Refit weights differ')
        with np.load(directory/'validation-predictions.npz',allow_pickle=False) as stored:
            np.testing.assert_array_equal(stored['clip_id'],np.array(vi));np.testing.assert_array_equal(stored['labels'],vy)
            np.testing.assert_array_equal(stored['probabilities'],p)
        with torch.inference_mode():loaded=predictor.model(torch.from_numpy(v)).double().softmax(-1).numpy()
        np.testing.assert_array_equal(loaded,p)
        if predictor.predict(None,live=True)['status']!='LIVE_DISABLED':raise ValueError('Live guard failed')
        try:RealPredictor(directory)
        except ModelUnavailableError:pass
        else:raise ValueError('RealPredictor silently accepted incompatible preprocessing')
        verified[variant]={'deterministic_head_state_exact_match':True,'validation_probabilities_exact_match':True,
                           'frozen_encoder_matches_official_checkpoint':True,'cpu_package_load':True,
                           'real_predictor_compatible':False,'best_epoch_reproduced':meta['best_epoch']}
    # Deterministic, fixed first three validation clips for decoding/inference checks.
    selected=report['selected_offline_variant'];predictor=VideoMeanPredictor(models/selected)
    manifest=json.loads(Path(manifest_path).read_text());rows={r['clip_id']:r for r in manifest['clips'] if r['split']=='validation'}
    timings=[]
    with zipfile.ZipFile(archive) as source:
        for clip in vi[:3]:
            with tempfile.TemporaryDirectory(prefix='verify-clip-',dir=output.parent) as temporary:
                path=Path(temporary)/('source'+Path(rows[clip]['archive_member']).suffix)
                path.write_bytes(source.read(rows[clip]['archive_member']))
                start=time.perf_counter();sequence=sample_visual_clip(path,predictor.config);sampling_s=time.perf_counter()-start
                start=time.perf_counter();result=predictor.predict(sequence);model_s=time.perf_counter()-start
                if result['status']!='OK':raise ValueError('CPU inference unavailable')
                index=vi.index(clip)
                with torch.inference_mode():expected=predictor.model(torch.from_numpy(v[index])).double().softmax(-1).numpy()
                np.testing.assert_allclose(result['probabilities_daisee'],expected,rtol=1e-5,atol=1e-7)
                timings.append({'clip_id':clip,'sampling_preprocessing_s':sampling_s,'encoder_pool_head_s':model_s,
                                'combined_s':sampling_s+model_s,'same_prediction_as_cache':True})
    for relative,digest in json.loads((Path('artifacts/stage12/environment-provenance.json')).read_text())['packages'].items():
        source=Path(digest['source_site_packages'])
        # The offline environment creator never writes to its input distributions.
        records=[p for p in source.glob('*.dist-info/RECORD') if sha256(p)==digest['source_record_sha256']]
        if not records:raise ValueError('Source environment metadata changed for '+relative)
    result={'format':'stage12-model-verification-v1','variants':verified,'runtime':resources(),
            'real_validation_video_checks':timings,'test_extracted_or_evaluated':False,'gru_executed':False,
            'source_environment_records_unchanged':True,'live_enabled':False,'validated_for_attention':False}
    write_json(output,result);print(json.dumps(result,indent=2));return result


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ['models','train_cache','validation_cache','manifest','cohort_csv','weights','archive']:p.add_argument(n)
    p.add_argument('--out',required=True);a=p.parse_args()
    verify(a.models,a.train_cache,a.validation_cache,a.manifest,a.cohort_csv,a.weights,a.archive,a.out)
