"""P2 resumable ROI audit + lossless frozen-prefix cache, train/validation only."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import tempfile
import time
import zipfile

import numpy as np

from .daisee import sha256,write_json
from .face_roi import RoiConfig,RoiPreprocessor,read_clip
from .stage12_cache import primary_rows

_MODEL=None
_ROI=None
_ZIP=None
_OUT=None


def _initialize(archive,weights,digest,output,roi):
    global _MODEL,_ROI,_ZIP,_OUT
    import torch,cv2
    from ..ai.roi_model import pretrained_model
    torch.set_num_threads(1);torch.set_num_interop_threads(1);torch.use_deterministic_algorithms(True);cv2.setNumThreads(1)
    _MODEL=pretrained_model(weights,digest);_ROI=RoiPreprocessor(RoiConfig(**roi))
    _ZIP=zipfile.ZipFile(archive);_OUT=Path(output)


def _extract(row):
    from ..ai.roi_model import prefix_embeddings
    start=time.perf_counter();result={k:row[k] for k in ['clip_id','participant_id','split']}
    result['engagement']=row['labels']['engagement']
    try:
        raw=_ZIP.read(row['archive_member']);digest=hashlib.sha256(raw).hexdigest()
        if digest!=row['expected_video_sha256']:raise ValueError('Video differs from original primary cohort')
        result['video_sha256']=digest
        with tempfile.TemporaryDirectory(prefix='roi-',dir=_OUT/'temporary') as directory:
            path=Path(directory)/('source'+Path(row['archive_member']).suffix);path.write_bytes(raw)
            prepared=read_clip(path,_ROI)
        result.update(status=prepared.status,observations=prepared.observations,
                      frame_status_counts=dict(Counter(o['status'] for o in prepared.observations)))
        if prepared.sequence is not None:
            prefix,features=prefix_embeddings(_MODEL,prepared.sequence,_ROI.config)
            path=_OUT/(row['clip_id']+'.npz')
            if path.exists():raise FileExistsError('Unjournaled existing ROI cache')
            np.savez_compressed(path,prefix=prefix,features=features,sample_times_s=np.asarray(prepared.sequence.sample_times_s),
                                preprocessing_id=np.array(_ROI.config.preprocessing_id),checkpoint_sha256=np.array(_MODEL.checkpoint_sha256))
            result.update(file=path.name,sha256=sha256(path))
    except Exception as error:result.update(status='EXTRACTION_ERROR',error=type(error).__name__+': '+str(error))
    result['extraction_seconds']=time.perf_counter()-start
    return result


def cache(manifest_path,cohort_csv,archive,weights,config_path,split,output,*,workers=4):
    import torch
    from ..ai.roi_model import pretrained_model
    torch.set_num_threads(1)
    config=json.loads(Path(config_path).read_text());roi=RoiConfig(**config['roi'])
    model=pretrained_model(weights,config['checkpoint_sha256']);del model
    manifest=json.loads(Path(manifest_path).read_text());rows,excluded=primary_rows(manifest,cohort_csv,split)
    if sha256(archive)!=manifest['source']['archive_sha256']:raise ValueError('Dataset integrity failed')
    root=Path(__file__).resolve().parents[1]
    identity={'format':'daisee-roi-prefix-v1','roi_config':asdict(roi),'preprocessing_id':roi.preprocessing_id,
              'checkpoint_sha256':config['checkpoint_sha256'],'dataset_manifest_sha256':sha256(manifest_path),
              'cohort_csv_sha256':sha256(cohort_csv),'training_config_sha256':sha256(config_path),'split':split,
              'primary_expected':len(rows),'prior_exclusions':excluded,'test_extracted':False,
              'prefix_shape':[10,96,7,7],'features_shape':[10,576],'prefix_storage':'lossless float32; no augmentation, frozen eval prefix',
              'source_sha256':{n:sha256(root/n) for n in ['video/stage13_cache.py','video/face_roi.py','ai/roi_model.py']},
              'libraries':{n:version(n) for n in ['torch','torchvision','numpy','opencv-contrib-python']}}
    identity=json.loads(json.dumps(identity));output=Path(output);output.mkdir(parents=True,exist_ok=True)
    for name in ['records','temporary']:(output/name).mkdir(exist_ok=True)
    path=output/'identity.json'
    if path.exists():
        if json.loads(path.read_text())!=identity:raise ValueError('ROI cache identity changed; require a new version')
    else:write_json(path,identity)
    records={};pending=[]
    for row in rows:
        path=output/'records'/(row['clip_id']+'.json')
        if path.exists():
            record=json.loads(path.read_text())
            if (record['clip_id'],record['participant_id'],record['split'],record['engagement'])!=(row['clip_id'],row['participant_id'],split,row['labels']['engagement']):raise ValueError('Journal identity changed')
            if record['status']=='OK' and sha256(output/record['file'])!=record['sha256']:raise ValueError('Cached ROI changed')
            records[row['clip_id']]=record
        else:pending.append(row)
    start=time.perf_counter();resumed=len(records)
    def progress():
        info={'split':split,'done':len(records),'total':len(rows),'resumed':resumed,'elapsed_seconds':time.perf_counter()-start,
              'statuses':dict(Counter(r['status'] for r in records.values()))}
        write_json(output/'progress.json',info);print(json.dumps(info),flush=True)
    progress()
    with ProcessPoolExecutor(max_workers=workers,initializer=_initialize,initargs=(str(archive),str(weights),config['checkpoint_sha256'],str(output),asdict(roi))) as pool:
        for record in pool.map(_extract,pending,chunksize=1):
            write_json(output/'records'/(record['clip_id']+'.json'),record);records[record['clip_id']]=record
            if len(records)%25==0:progress()
    progress()
    ordered=[records[r['clip_id']] for r in rows]
    frame_counts=Counter()
    for row in ordered:frame_counts.update(row.get('frame_status_counts',{}))
    write_json(output/'manifest.json',{**identity,'records':ordered,'complete':True,'workers':workers,
                                     'status_counts':dict(Counter(r['status'] for r in ordered)),
                                     'frame_status_counts':dict(frame_counts),'elapsed_seconds':time.perf_counter()-start})


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ['manifest','cohort_csv','archive','weights','config']:p.add_argument(name)
    p.add_argument('--split',choices=['train','validation'],required=True);p.add_argument('--out',required=True)
    p.add_argument('--workers',type=int,default=4);a=p.parse_args()
    cache(a.manifest,a.cohort_csv,a.archive,a.weights,a.config,a.split,a.out,workers=a.workers)
