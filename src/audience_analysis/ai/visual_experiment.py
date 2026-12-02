"""Future real frozen-embedding experiment. Missing pretrained resource fails before any training."""
import argparse
import json
from pathlib import Path

import numpy as np

from .video_representation import FrozenMobileNet,mean_pool,fit_linear_head,export_visual_package
from .stage11_analysis import constant_probabilities,median_level,acceptance
from .feature_engagement.training import metrics,load_features
from ..video.visual_sampling import VisualConfig
from ..video.cache_embeddings import verify_rows
from ..video.daisee import sha256,write_json


def load_embedding_rows(directory,split,backbone_sha,expected,cohort,*,software_test=False):
    directory=Path(directory);m=json.loads((directory/'manifest.json').read_text())
    config=VisualConfig(**m['config'])
    verified=m.get('pretrained_verified') is True if not software_test else m.get('is_software_fixture') is True and m.get('pretrained_verified') is False
    if (m.get('format')!='daisee-visual-embeddings-v1' or not verified
        or m['split']!=split or m['backbone_sha256']!=backbone_sha or m['preprocessing_id']!=config.preprocessing_id):
        raise ValueError('Unverified or incompatible embedding cache')
    vectors=[];labels=[];people=[];ids=[]
    seen=set()
    for row in m['records']:
        clip=row['clip_id']
        if clip in seen:raise ValueError('Duplicate clip in embedding cache')
        seen.add(clip)
        if row['split']!=split or clip not in expected or (row['participant_id'],row['split'],row['engagement'])!=expected[clip]:raise ValueError('Label/participant/split mismatch')
        if row['status']!='OK' or clip not in cohort:continue
        path=(directory/row['file']).resolve()
        if not path.is_relative_to(directory.resolve()) or sha256(path)!=row['sha256']:raise ValueError('Embedding integrity/path failure')
        with np.load(path,allow_pickle=False) as cache:
            f=cache['features'];t=cache['sample_times_s']
            if (f.shape!=(config.frames,576) or t.shape!=(config.frames,) or not np.isfinite(f).all()
                or not np.allclose(t-t[0],np.linspace(0,9,config.frames),atol=.1,rtol=0)
                or str(cache['backbone_sha256'])!=backbone_sha or str(cache['preprocessing_id'])!=config.preprocessing_id):raise ValueError('Embedding dimensions/time/preprocessing mismatch')
            vectors.append(mean_pool(f))
        labels.append(row['engagement']);people.append(row['participant_id']);ids.append(clip)
    if not vectors:raise ValueError('No matched eligible clips')
    return np.stack(vectors),np.array(labels),set(people),ids,m


def train_cached(train_cache,val_cache,manifest_path,cohort_csv,weights,weights_sha,protocol_path,output):
    # No surrogate random encoder is permitted when the genuine pretrained asset is absent.
    backbone=FrozenMobileNet(weights,weights_sha)
    manifest=json.loads(Path(manifest_path).read_text());cohort=load_features(cohort_csv)
    verify_rows(manifest,'train');verify_rows(manifest,'validation')
    expected={r['clip_id']:(r['participant_id'],r['split'],r['labels']['engagement']) for r in manifest['clips'] if r['labels']}
    train_cohort=set(cohort[(cohort.status=='OK')&(cohort.split=='train')].clip_id)
    val_cohort=set(cohort[(cohort.status=='OK')&(cohort.split=='validation')].clip_id)
    x,y,tp,train_ids,tm=load_embedding_rows(train_cache,'train',backbone.sha256,expected,train_cohort)
    v,vy,vp,val_ids,vm=load_embedding_rows(val_cache,'validation',backbone.sha256,expected,val_cohort)
    if set(train_ids)!=train_cohort or set(val_ids)!=val_cohort:
        raise ValueError('Primary cohort incomplete; record attrition and define a separate protocol before comparing subsets')
    if tp&vp or set(train_ids)&set(val_ids):raise ValueError('Participant/clip leakage')
    if tm['dataset_manifest_sha256']!=sha256(manifest_path) or vm['dataset_manifest_sha256']!=sha256(manifest_path):raise ValueError('Dataset provenance mismatch')
    if tm['libraries']!=vm['libraries']:raise ValueError('Mixed extraction libraries')
    if tm['preprocessing_id']!=vm['preprocessing_id'] or tm['preprocessing_id']!=VisualConfig().preprocessing_id:
        raise ValueError('Mixed or non-protocol frame sampling/preprocessing')
    protocol=json.loads(Path(protocol_path).read_text());head,training=fit_linear_head(x,y,v,vy,seed=protocol['seed'])
    import torch
    with torch.inference_mode():p=head(torch.from_numpy(v)).to(torch.float64).softmax(-1).numpy()
    majority=int(np.bincount(y,minlength=4).argmax());ordinal=median_level(y)
    scores=metrics(vy,p);majority_score=metrics(vy,constant_probabilities(majority,len(vy)));ordinal_score=metrics(vy,constant_probabilities(ordinal,len(vy)))
    gate=acceptance(scores,majority_score,ordinal_score,{str(c):int((vy==c).sum()) for c in range(4)},len(vp),protocol)
    evidence={'real_daisee_embeddings':True,'head_trained':True,'split':'validation','test_evaluated':False,
              'train_samples':len(y),'validation_samples':len(vy),'train_clip_ids':train_ids,'validation_clip_ids':val_ids,
              'training':training,'validation':scores,'dummy_validation':majority_score,'ordinal_validation':ordinal_score,
              'embedding_libraries':tm['libraries'],'cohort_csv_sha256':sha256(cohort_csv),
              'train_cache_manifest_sha256':sha256(Path(train_cache)/'manifest.json'),
              'validation_cache_manifest_sha256':sha256(Path(val_cache)/'manifest.json'),
              'acceptance':gate,'protocol_sha256':sha256(protocol_path),'dataset_manifest_sha256':sha256(manifest_path),
              'temporal_experiment':'not executed here; eligible for a separate GRU run only after mean baseline passes validation'}
    export_visual_package(output,backbone,head,VisualConfig(**tm['config']),evidence)
    write_json(Path(output)/'validation-report.json',evidence)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ['train_cache','validation_cache','manifest','cohort_csv','weights','weights_sha','protocol']:p.add_argument(n)
    p.add_argument('--out',required=True);a=p.parse_args()
    train_cached(a.train_cache,a.validation_cache,a.manifest,a.cohort_csv,a.weights,a.weights_sha,a.protocol,a.out)
