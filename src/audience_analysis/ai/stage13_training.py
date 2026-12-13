"""Two new ROI configurations; matched-cohort replication of the existing reference."""
import argparse
from collections import Counter
from dataclasses import asdict
from importlib.metadata import version
import json
from pathlib import Path
import time
import uuid

import numpy as np
import torch
from torch.utils.data import Dataset,DataLoader,Subset

from .feature_engagement.training import metrics,load_features
from .stage11_analysis import acceptance,constant_probabilities,median_level
from .stage12_training import fit_head,resources
from .roi_model import pretrained_model,export_roi
from ..video.face_roi import RoiConfig
from ..video.visual_sampling import VisualConfig
from ..video.preprocessing import DEFAULT_DETECTOR_PATH
from ..video.daisee import sha256,write_json
from ..video.cache_embeddings import verify_rows


def load_roi(directory,split,official,primary,config_path,checkpoint_sha):
    directory=Path(directory);m=json.loads((directory/'manifest.json').read_text())
    config=json.loads(Path(config_path).read_text());roi=RoiConfig(**config['roi'])
    if (m['format']!='daisee-roi-prefix-v1' or not m['complete'] or m['split']!=split
        or m['checkpoint_sha256']!=checkpoint_sha or m['training_config_sha256']!=sha256(config_path)
        or m['preprocessing_id']!=roi.preprocessing_id):raise ValueError('ROI cache/protocol mismatch')
    for name,installed in m['libraries'].items():
        if version(name)!=installed:raise ValueError('Extraction/runtime library mismatch')
    root=Path(__file__).resolve().parents[1]
    if any(sha256(root/n)!=digest for n,digest in m['source_sha256'].items()):raise ValueError('Extraction implementation changed')
    expected={r['clip_id']:r for r in official['clips'] if r['split']==split and r['labels']}
    selected=set(primary[(primary.split==split)&(primary.status=='OK')].clip_id)
    if {r['clip_id'] for r in m['records']}!=selected or len(m['records'])!=len(selected):raise ValueError('Incomplete/duplicate primary ROI audit')
    vectors=[];labels=[];ids=[];people=[];files=[];excluded=[]
    for r in m['records']:
        target=expected[r['clip_id']]
        if (r['participant_id'],r['split'],r['engagement'])!=(target['participant_id'],split,target['labels']['engagement']):raise ValueError('Clip/person/label mismatch')
        if r['status']=='EXTRACTION_ERROR':raise ValueError('Investigate extraction error before training: '+r['clip_id'])
        if r['status']!='OK':excluded.append(r['clip_id']);continue
        path=(directory/r['file']).resolve()
        if not path.is_relative_to(directory.resolve()) or sha256(path)!=r['sha256']:raise ValueError('ROI payload integrity failed')
        with np.load(path,allow_pickle=False) as z:
            prefix=z['prefix'];features=z['features']
            if (prefix.shape!=(10,96,7,7) or prefix.dtype!=np.float32 or features.shape!=(10,576) or features.dtype!=np.float32
                or not np.isfinite(prefix).all() or not np.isfinite(features).all()
                or str(z['preprocessing_id'])!=roi.preprocessing_id or str(z['checkpoint_sha256'])!=checkpoint_sha
                or not np.allclose(z['sample_times_s'],np.arange(10),atol=.1,rtol=0)):raise ValueError('Invalid ROI tensor/time/provenance')
            vectors.append(features.mean(0,dtype=np.float32))
        labels.append(r['engagement']);ids.append(r['clip_id']);people.append(r['participant_id']);files.append(path)
    if not vectors:raise ValueError('No complete ROI clips')
    return np.stack(vectors),np.asarray(labels),ids,set(people),files,excluded,m


def fullframe_mean(directory,ids,labels,digest):
    directory=Path(directory);m=json.loads((directory/'manifest.json').read_text());rows={r['clip_id']:r for r in m['records']}
    if m['backbone_sha256']!=digest or not m['pretrained_verified']:raise ValueError('Full-frame reference checkpoint mismatch')
    vectors=[]
    for clip,label in zip(ids,labels):
        r=rows[clip];path=directory/r['file']
        if r['status']!='OK' or r['engagement']!=int(label) or sha256(path)!=r['sha256']:raise ValueError('Full-frame reference changed')
        with np.load(path,allow_pickle=False) as z:vectors.append(z['features'].mean(0,dtype=np.float32))
    return np.stack(vectors)


class PrefixDataset(Dataset):
    def __init__(self,files,labels):self.files=list(files);self.labels=np.asarray(labels)
    def __len__(self):return len(self.files)
    def __getitem__(self,index):
        with np.load(self.files[index],allow_pickle=False) as z:values=z['prefix']
        if values.shape!=(10,96,7,7) or values.dtype!=np.float32 or not np.isfinite(values).all():raise ValueError('Invalid prefix batch')
        return torch.from_numpy(values),int(self.labels[index])


def evaluate_prefix(model,dataset,batch_size):
    model.eval();probabilities=[];loss=0.;count=0
    with torch.inference_mode():
        for values,labels in DataLoader(dataset,batch_size=batch_size,shuffle=False,num_workers=0):
            logits=model.forward_prefix(values)
            loss+=float(torch.nn.functional.cross_entropy(logits,labels,reduction='sum'));count+=len(labels)
            probabilities.append(logits.double().softmax(-1).numpy())
    return np.concatenate(probabilities),loss/count


def validation_gate(score,baseline,ordinal,support,people,protocol,original):
    result=acceptance(score,baseline,ordinal,support,people,protocol)
    original_checks={
        'macro_f1':score['macro_f1']>=original['macro_f1']+protocol['minimum_macro_f1_gain_over_majority'],
        'balanced_accuracy':score['balanced_accuracy']>=original['balanced_accuracy']+protocol['minimum_balanced_accuracy_gain_over_majority'],
        'ordinal_mae':score['ordinal_mae']<=original['ordinal_mae']-protocol['minimum_ordinal_mae_reduction_over_median']}
    result['unchanged_original_absolute_gates']=original_checks
    result['passes_validation_gates']=result['passes_validation_gates'] and all(original_checks.values())
    return result


def fit_partial(model,train_data,val_data,config,directory,run_identity):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    b=config['B_partial'];torch.set_num_threads(b['threads']);torch.manual_seed(config['seed']);torch.use_deterministic_algorithms(True)
    optimizer=torch.optim.Adam([{'params':[p for p in model.tail.parameters() if p.requires_grad],'lr':b['backbone_learning_rate']},
                                {'params':list(model.head.parameters()),'lr':b['head_learning_rate']}])
    frozen_names={n for n,p in model.named_parameters() if not p.requires_grad}
    protected={n:t.detach().clone() for n,t in model.state_dict().items() if n in frozen_names or 'running_' in n or 'num_batches_tracked' in n}
    initial_tail={n:t.detach().clone() for n,t in model.tail.state_dict().items()}
    history=[];start_epoch=1;best_key=None;best_epoch=None;stale=0;cpu_previous=0.
    completed=sorted(directory.glob('epoch-*.pt'))
    if completed:
        last=torch.load(completed[-1],map_location='cpu',weights_only=True)
        if last['run_identity']!=run_identity:raise ValueError('Cannot resume a changed training run')
        model.load_state_dict(last['model']);optimizer.load_state_dict(last['optimizer']);torch.set_rng_state(last['rng'])
        history=last['history'];start_epoch=last['epoch']+1;best_key=tuple(last['best_key']);best_epoch=last['best_epoch'];stale=last['stale'];cpu_previous=last['cpu_seconds']
    start=time.perf_counter();cpu_start=time.process_time()
    for epoch in range(start_epoch,b['max_epochs']+1):
        if stale>=b['early_stopping_patience'] or cpu_previous+time.process_time()-cpu_start>=b['active_training_budget_minutes']*60:break
        generator=torch.Generator().manual_seed(config['seed']+epoch)
        indices=torch.randperm(len(train_data),generator=generator).tolist()
        loader=DataLoader(Subset(train_data,indices),batch_size=b['batch_size'],shuffle=False,num_workers=0)
        model.train();loss_sum=0.;seen=0;gradient_max=0.;epoch_start=time.perf_counter()
        for values,labels in loader:
            optimizer.zero_grad();logits=model.forward_prefix(values);loss=torch.nn.functional.cross_entropy(logits,labels)
            if not torch.isfinite(loss):raise ValueError('Nonfinite training loss')
            loss.backward();norm=torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad],b['gradient_clip_norm'],error_if_nonfinite=True)
            gradient_max=max(gradient_max,float(norm));optimizer.step();loss_sum+=float(loss.detach())*len(labels);seen+=len(labels)
        p,val_loss=evaluate_prefix(model,val_data,b['batch_size']);score=metrics(val_data.labels,p)
        key=(score['macro_f1'],score['balanced_accuracy'],-score['ordinal_mae'])
        if best_key is None or key>best_key:best_key=key;best_epoch=epoch;stale=0
        else:stale+=1
        current=model.state_dict()
        if any(not torch.equal(t,current[n]) for n,t in protected.items()):raise ValueError('Frozen prefix/BatchNorm changed')
        row={'epoch':epoch,'train_loss_during_updates':loss_sum/seen,'validation_loss':val_loss,'validation':score,
             'wall_seconds':time.perf_counter()-epoch_start,'cpu_seconds':cpu_previous+time.process_time()-cpu_start,
             'maximum_gradient_norm_before_clipping':gradient_max,'optimizer_steps':len(loader),'best_epoch_so_far':best_epoch}
        history.append(row)
        checkpoint={'epoch':epoch,'model':model.state_dict(),'optimizer':optimizer.state_dict(),'rng':torch.get_rng_state(),
                    'history':history,'best_key':list(best_key),'best_epoch':best_epoch,'stale':stale,
                    'cpu_seconds':cpu_previous+time.process_time()-cpu_start,'run_identity':run_identity}
        path=directory/f'epoch-{epoch:03d}.pt'
        temporary=path.with_suffix('.partial-'+uuid.uuid4().hex)
        with temporary.open('xb') as stream:torch.save(checkpoint,stream)
        if path.exists():raise FileExistsError(path)
        temporary.replace(path)
        write_json(directory/f'epoch-{epoch:03d}.json',row)
        print(json.dumps({'B_epoch':epoch,'train_loss':row['train_loss_during_updates'],'val_loss':val_loss,
                          'macro_f1':score['macro_f1'],'balanced_accuracy':score['balanced_accuracy'],'mae':score['ordinal_mae'],
                          'best_epoch':best_epoch,'wall_seconds':row['wall_seconds']}),flush=True)
    if best_epoch is None:raise ValueError('No fine-tuning epoch completed')
    best=torch.load(directory/f'epoch-{best_epoch:03d}.pt',map_location='cpu',weights_only=True)
    model.load_state_dict(best['model']);model.eval()
    if any(not torch.equal(t,model.state_dict()[n]) for n,t in protected.items()):raise ValueError('Best checkpoint changed frozen parameters/state')
    p,val_loss=evaluate_prefix(model,val_data,b['batch_size'])
    changed=any(not torch.equal(t,model.tail.state_dict()[n]) for n,t in initial_tail.items())
    if not changed:raise ValueError('Fine-tuning did not change tail weights')
    stop_reason='early_stopping' if stale>=b['early_stopping_patience'] else ('cpu_budget' if cpu_previous+time.process_time()-cpu_start>=b['active_training_budget_minutes']*60 else 'maximum_epochs')
    return model,p,{'history':history,'best_epoch':best_epoch,'epochs':len(history),'stop_reason':stop_reason,'tail_changed_from_A':changed,
                    'prefix_and_batchnorm_unchanged':True,'cpu_seconds':cpu_previous+time.process_time()-cpu_start,
                    'wall_seconds_this_run':time.perf_counter()-start,'validation_loss':val_loss,
                    'trainable_parameters':sum(p.numel() for p in model.parameters() if p.requires_grad),
                    'total_parameters':sum(p.numel() for p in model.parameters()),'configuration':b}


def run(train_cache,val_cache,official_path,cohort_csv,weights,config_path,protocol_path,stage12,output):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    config=json.loads(Path(config_path).read_text());protocol=json.loads(Path(protocol_path).read_text())
    if sha256(protocol_path)!=config['acceptance_protocol_sha256']:raise ValueError('Acceptance protocol changed')
    official=json.loads(Path(official_path).read_text());verify_rows(official,'train');verify_rows(official,'validation');primary=load_features(cohort_csv)
    x,y,ti,tp,tf,te,tm=load_roi(train_cache,'train',official,primary,config_path,config['checkpoint_sha256'])
    v,vy,vi,vp,vf,ve,vm=load_roi(val_cache,'validation',official,primary,config_path,config['checkpoint_sha256'])
    if tp&vp or set(ti)&set(vi):raise ValueError('Participant/clip leakage')
    if tm['libraries']!=vm['libraries'] or tm['source_sha256']!=vm['source_sha256']:raise ValueError('Mixed ROI extraction')
    for m in [tm,vm]:
        if m['dataset_manifest_sha256']!=sha256(official_path) or m['cohort_csv_sha256']!=sha256(cohort_csv):raise ValueError('Dataset provenance mismatch')
    identity={'config_sha256':sha256(config_path),'source_sha256':sha256(__file__),
              'train_manifest_sha256':sha256(Path(train_cache)/'manifest.json'),'val_manifest_sha256':sha256(Path(val_cache)/'manifest.json')}
    identity_path=output/'run-identity.json'
    if identity_path.exists():
        if json.loads(identity_path.read_text())!=identity:raise ValueError('Changed Stage13 run; choose new output')
    else:write_json(identity_path,identity)
    roi=RoiConfig(**config['roi']);old=json.loads((Path(stage12)/'mean-models-v1/comparison.json').read_text())
    head_config={'seed':config['seed'],'variants':['unweighted'],'learning_rate':config['A_frozen']['learning_rate'],
                 'max_epochs':config['A_frozen']['max_epochs'],'early_stopping_patience':config['A_frozen']['early_stopping_patience']}
    if (head_config['learning_rate'],head_config['max_epochs'],head_config['early_stopping_patience'])!=(old['config']['learning_rate'],old['config']['max_epochs'],old['config']['early_stopping_patience']):raise ValueError('Reference is not the existing Stage12 head configuration')
    torch.set_num_threads(1)
    majority=metrics(vy,constant_probabilities(int(np.bincount(y).argmax()),len(vy)));ordinal=metrics(vy,constant_probabilities(median_level(y),len(vy)))
    full_x=fullframe_mean(Path(stage12)/'visual-train-v1',ti,y,config['checkpoint_sha256'])
    full_v=fullframe_mean(Path(stage12)/'visual-validation-v1',vi,vy,config['checkpoint_sha256'])
    reference,refp,reftraining=fit_head(full_x,y,full_v,vy,head_config,'unweighted')
    reference_path=output/'reference-head.pt'
    if reference_path.exists():
        stored=torch.load(reference_path,map_location='cpu',weights_only=True)
        if any(not torch.equal(t,stored[n]) for n,t in reference.state_dict().items()):raise ValueError('Reference replication changed')
    else:
        with reference_path.open('xb') as stream:torch.save(reference.state_dict(),stream)
    ref_history=output/'reference-training.json'
    if ref_history.exists():reftraining=json.loads(ref_history.read_text())
    else:write_json(ref_history,reftraining)
    reference_score=metrics(vy,refp)
    common_old={}
    for name in old['variants']:
        with np.load(Path(stage12)/'mean-models-v1'/name/'validation-predictions.npz',allow_pickle=False) as z:
            index={clip:i for i,clip in enumerate(z['clip_id'])};indices=[index[clip] for clip in vi]
            if not np.array_equal(z['labels'][indices],vy):raise ValueError('Old validation label mismatch')
            common_old[name]=metrics(vy,z['probabilities'][indices])
    summary={'scope':'two new configurations A/B; train/validation only; no test scoring',
             'configuration':config,'identity':identity,'runtime':resources(),'roi_preprocessing_id':roi.preprocessing_id,
             'train_n':len(y),'validation_n':len(vy),'train_people':len(tp),'validation_people':len(vp),
             'train_clip_ids':ti,'validation_clip_ids':vi,'new_train_exclusions':te,'new_validation_exclusions':ve,
             'train_class_counts':np.bincount(y,minlength=4).tolist(),'validation_class_counts':np.bincount(vy,minlength=4).tolist(),
             'baseline_majority_common':majority,'baseline_ordinal_common':ordinal,'matched_fullframe_reference':reference_score,
             'reference_replication_training':reftraining,'original_stage12_published':{n:r['validation'] for n,r in old['variants'].items()},
             'original_stage12_on_common_validation':common_old,'variants':{},'test_evaluated':False,'gru_executed':False,'live_enabled':False}
    support={str(c):int((vy==c).sum()) for c in range(4)}
    def finish(name,model,p,training):
        score=metrics(vy,p);gate=validation_gate(score,majority,ordinal,support,len(vp),protocol,old['baselines']['majority'])
        evidence={'real_daisee_training':True,'configuration':name,'identity':identity,'training':training,'validation':score,
                  'acceptance':gate,'train_clip_ids':ti,'validation_clip_ids':vi,'dataset_manifest_sha256':sha256(official_path),
                  'checkpoint_source':'official ImageNet checkpoint supplied locally','test_evaluated':False,'gru_executed':False}
        directory=output/name
        if directory.exists():
            manifest=json.loads((directory/'manifest.json').read_text())
            if manifest['evidence']['identity']!=identity or sha256(directory/'weights.pt')!=manifest['weights_sha256']:raise ValueError('Existing model identity changed')
            stored=torch.load(directory/'weights.pt',map_location='cpu',weights_only=True)
            if any(not torch.equal(t,stored[n]) for n,t in model.state_dict().items()):raise ValueError('Resumed model differs')
            with np.load(directory/'validation-predictions.npz',allow_pickle=False) as z:
                np.testing.assert_array_equal(z['probabilities'],p);np.testing.assert_array_equal(z['labels'],vy)
                np.testing.assert_array_equal(z['clip_id'],np.asarray(vi))
            training=json.loads((directory/'training-history.json').read_text())
        else:
            manifest=export_roi(directory,model,roi,evidence)
            np.savez_compressed(directory/'validation-predictions.npz',clip_id=np.asarray(vi),labels=vy,probabilities=p)
            write_json(directory/'training-history.json',training)
            manifest['imagenet_preprocessing']=asdict(VisualConfig())
            manifest['roi_detector_asset']={'package_asset':'audience_analysis/assets/'+DEFAULT_DETECTOR_PATH.name,'sha256':sha256(DEFAULT_DETECTOR_PATH)}
            manifest['model_version']='stage13-'+name+'-'+manifest['weights_sha256'][:12]
            manifest['payload_sha256']={n:sha256(directory/n) for n in ['weights.pt','validation-predictions.npz','training-history.json']}
            write_json(directory/'manifest.json',manifest)
        summary['variants'][name]={'validation':score,'acceptance':gate,'training':training,
                                   'weights_sha256':manifest['weights_sha256'],'manifest_sha256':sha256(output/name/'manifest.json')}
        write_json(output/'comparison.json',summary)
    a=pretrained_model(weights,config['checkpoint_sha256']);head,ap,atraining=fit_head(x,y,v,vy,head_config,'unweighted');a.head.load_state_dict(head.state_dict())
    finish('A_frozen',a,ap,atraining)
    b=pretrained_model(weights,config['checkpoint_sha256'],partial=True);b.load_state_dict(a.state_dict())
    b,bp,btraining=fit_partial(b,PrefixDataset(tf,y),PrefixDataset(vf,vy),config,output/'B-epochs',identity)
    finish('B_partial',b,bp,btraining)
    def rank(name):
        r=summary['variants'][name];s=r['validation']
        return r['acceptance']['passes_validation_gates'],s['macro_f1'],s['balanced_accuracy'],-s['ordinal_mae']
    summary['selected_offline_variant']=max(summary['variants'],key=rank);summary['ready_for_live']=False
    write_json(output/'comparison.json',summary);print(json.dumps({'selected_offline':summary['selected_offline_variant'],'complete':True}),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ['train_cache','validation_cache','manifest','cohort_csv','weights','config','protocol','stage12']:p.add_argument(n)
    p.add_argument('--out',required=True);a=p.parse_args()
    run(a.train_cache,a.validation_cache,a.manifest,a.cohort_csv,a.weights,a.config,a.protocol,a.stage12,a.out)
