"""Actual frozen MobileNet mean-pooling experiments, with train/validation only."""
import argparse
import ctypes
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import sys
import time

import numpy as np

from .feature_engagement.training import load_features,metrics
from .stage11_analysis import acceptance,constant_probabilities,median_level
from .video_representation import FrozenMobileNet,export_visual_package
from .visual_experiment import load_embedding_rows
from ..video.cache_embeddings import verify_rows
from ..video.daisee import sha256,write_json
from ..video.visual_sampling import VisualConfig


def resources():
    import torch
    result={'python':sys.version,'executable':sys.executable,'platform':platform.platform(),
            'processor':os.environ.get('PROCESSOR_IDENTIFIER',platform.processor()),'logical_cpus':os.cpu_count(),
            'cuda_available':torch.cuda.is_available(),'torch_build':torch.__version__,
            'libraries':{n:version(n) for n in ['torch','torchvision','numpy','pandas','scikit-learn','opencv-contrib-python']}}
    if os.name=='nt':
        class Memory(ctypes.Structure):
            _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in ['total_physical','available_physical','total_page','available_page','total_virtual','available_virtual','extended']]
        m=Memory();m.length=ctypes.sizeof(m)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
            result['ram_total_bytes']=m.total_physical;result['ram_available_bytes']=m.available_physical
    return result


def fit_head(x,y,v,vy,config,variant):
    import torch
    if variant not in config['variants']:raise ValueError('Unregistered variant')
    if set(np.asarray(y))!={0,1,2,3}:raise ValueError('Four train classes required')
    for a,b in [(x,y),(v,vy)]:
        if a.ndim!=2 or a.shape[1]!=576 or len(a)!=len(b) or not len(b) or not np.isfinite(a).all() or not set(b)<={0,1,2,3}:
            raise ValueError('Invalid pooled representation/labels')
    torch.set_num_threads(1);torch.manual_seed(config['seed']);torch.use_deterministic_algorithms(True)
    head=torch.nn.Linear(576,4).cpu();optimizer=torch.optim.Adam(head.parameters(),lr=config['learning_rate'])
    counts=np.bincount(y,minlength=4)
    weights=None if variant=='unweighted' else len(y)/(4*counts)
    loss_fn=torch.nn.CrossEntropyLoss(weight=None if weights is None else torch.tensor(weights,dtype=torch.float32))
    tx=torch.tensor(x,dtype=torch.float32);ty=torch.tensor(y,dtype=torch.long);vx=torch.tensor(v,dtype=torch.float32)
    best=None;best_key=None;best_epoch=None;stale=0;history=[];start=time.perf_counter()
    for epoch in range(1,config['max_epochs']+1):
        head.train();optimizer.zero_grad();loss=loss_fn(head(tx),ty);loss.backward();optimizer.step();head.eval()
        with torch.inference_mode():probability=head(vx).double().softmax(-1).numpy()
        score=metrics(vy,probability);key=(score['macro_f1'],score['balanced_accuracy'],-score['ordinal_mae'])
        history.append({'epoch':epoch,'train_loss':float(loss.detach()),'validation':score})
        if best_key is None or key>best_key:
            best={k:t.detach().clone() for k,t in head.state_dict().items()};best_key=key;best_epoch=epoch;stale=0
        else:stale+=1
        if stale>=config['early_stopping_patience']:break
    head.load_state_dict(best);head.eval()
    with torch.inference_mode():probability=head(vx).double().softmax(-1).numpy()
    return head,probability,{'seed':config['seed'],'variant':variant,'epochs':len(history),'best_epoch':best_epoch,
                            'class_weights':None if weights is None else weights.tolist(),
                            'fit_seconds':time.perf_counter()-start,'history':history,'config':config}


def load_primary(train_cache,val_cache,manifest_path,cohort_csv,digest):
    manifest=json.loads(Path(manifest_path).read_text());data=load_features(cohort_csv)
    verify_rows(manifest,'train');verify_rows(manifest,'validation')
    expected={r['clip_id']:(r['participant_id'],r['split'],r['labels']['engagement'])
              for r in manifest['clips'] if r['split'] in {'train','validation'} and r['labels']}
    tr=data[(data.status=='OK')&(data.split=='train')];va=data[(data.status=='OK')&(data.split=='validation')]
    x,y,tp,ti,tm=load_embedding_rows(train_cache,'train',digest,expected,set(tr.clip_id))
    v,vy,vp,vi,vm=load_embedding_rows(val_cache,'validation',digest,expected,set(va.clip_id))
    if set(ti)!=set(tr.clip_id) or set(vi)!=set(va.clip_id):raise ValueError('Extra attrition; primary comparison blocked')
    if tp&vp or set(ti)&set(vi):raise ValueError('Split leakage')
    for cache in [tm,vm]:
        if cache['dataset_manifest_sha256']!=sha256(manifest_path) or cache['cohort_csv_sha256']!=sha256(cohort_csv):raise ValueError('Dataset/cohort provenance mismatch')
        if cache['preprocessing_id']!=VisualConfig().preprocessing_id:raise ValueError('Wrong preprocessing')
        for name,installed in cache['libraries'].items():
            if version(name)!=installed:raise ValueError('Runtime/extraction library mismatch: '+name)
    if tm['libraries']!=vm['libraries'] or tm['source_sha256']!=vm['source_sha256']:raise ValueError('Mixed extraction implementations')
    return x,y,v,vy,ti,vi,tp,vp,tm,vm


def train(train_cache,val_cache,manifest_path,cohort_csv,weights,config_path,protocol_path,previous_geometry,output):
    config=json.loads(Path(config_path).read_text());protocol=json.loads(Path(protocol_path).read_text())
    if sha256(protocol_path)!=config['acceptance_protocol_sha256']:raise ValueError('Acceptance protocol changed')
    output=Path(output)
    if output.exists():raise FileExistsError(output)
    backbone=FrozenMobileNet(weights,config['checkpoint_sha256'])
    x,y,v,vy,ti,vi,tp,vp,tm,vm=load_primary(train_cache,val_cache,manifest_path,cohort_csv,backbone.sha256)
    output.mkdir(parents=True)
    baseline={'majority':metrics(vy,constant_probabilities(int(np.bincount(y).argmax()),len(vy))),
              'ordinal_median':metrics(vy,constant_probabilities(median_level(y),len(vy)))}
    from .feature_engagement.predictor import FeatureEngagementPredictor
    previous=FeatureEngagementPredictor(previous_geometry,trusted_local=True)
    if previous.pipeline is None:raise ValueError(previous.reason)
    data=load_features(cohort_csv).set_index('clip_id')
    baseline['previous_geometry']=metrics(vy,previous.pipeline.predict_proba(data.loc[vi,previous.manifest['features']]))
    report={'scope':'actual DAiSEE training, train/validation primary cohort; no test extraction/scoring',
            'backbone_frozen':True,'backbone_sha256':backbone.sha256,'train_n':len(y),'validation_n':len(vy),
            'train_people':len(tp),'validation_people':len(vp),'train_class_counts':np.bincount(y,minlength=4).tolist(),
            'validation_class_counts':np.bincount(vy,minlength=4).tolist(),'baselines':baseline,'variants':{},
            'config':config,'config_sha256':sha256(config_path),'protocol_sha256':sha256(protocol_path),
            'runtime':resources(),'test_evaluated':False,'gru_executed':False,'live_enabled':False}
    for variant in config['variants']:
        head,p,training=fit_head(x,y,v,vy,config,variant);score=metrics(vy,p)
        gate=acceptance(score,baseline['majority'],baseline['ordinal_median'],{str(c):int((vy==c).sum()) for c in range(4)},len(vp),protocol)
        evidence={'real_daisee_embeddings':True,'head_trained':True,'split':'validation','test_evaluated':False,
                  'train_samples':len(y),'validation_samples':len(vy),'train_clip_ids':ti,'validation_clip_ids':vi,
                  'validation':score,'training':training,'acceptance':gate,'config_sha256':sha256(config_path),
                  'dataset_manifest_sha256':sha256(manifest_path),'cohort_csv_sha256':sha256(cohort_csv),
                  'train_cache_manifest_sha256':sha256(Path(train_cache)/'manifest.json'),
                  'validation_cache_manifest_sha256':sha256(Path(val_cache)/'manifest.json'),
                  'checkpoint_source':'official ImageNet1K V1 file supplied locally by user; no download',
                  'checkpoint_official_url':'https://download.pytorch.org/models/mobilenet_v3_small-047dcff4.pth',
                  'sampling_source_sha256':tm['source_sha256'],'embedding_libraries':tm['libraries'],
                  'training_source_sha256':sha256(__file__),'validated_for_attention':False}
        package=output/variant
        manifest=export_visual_package(package,backbone,head,VisualConfig(),evidence)
        write_json(package/'training-history.json',training)
        np.savez_compressed(package/'validation-predictions.npz',clip_id=np.array(vi),labels=vy,probabilities=p)
        report['variants'][variant]={'validation':score,'acceptance':gate,'best_epoch':training['best_epoch'],
                                     'epochs':training['epochs'],'fit_seconds':training['fit_seconds'],
                                     'package_manifest_sha256':sha256(package/'manifest.json'),'weights_sha256':manifest['weights_sha256']}
    def key(name):
        item=report['variants'][name];s=item['validation']
        return (item['acceptance']['passes_validation_gates'],s['macro_f1'],s['balanced_accuracy'],-s['ordinal_mae'])
    report['selected_offline_variant']=max(report['variants'],key=key)
    report['ready_for_live']=False
    write_json(output/'comparison.json',report);write_json(output/'training-config.json',config);write_json(output/'acceptance-protocol.json',protocol)
    print(json.dumps({n:item['validation'] for n,item in report['variants'].items()},indent=2))
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ['train_cache','validation_cache','manifest','cohort_csv','weights','config','protocol','previous_geometry']:p.add_argument(n)
    p.add_argument('--out',required=True);a=p.parse_args()
    train(a.train_cache,a.validation_cache,a.manifest,a.cohort_csv,a.weights,a.config,a.protocol,a.previous_geometry,a.out)
