"""Resumable local-only DAiSEE visual cache on the unchanged P2 primary cohort.

P2 owns video IO. No test clips are extracted by this command. Each worker has
one frozen CPU encoder and at most one temporary clip; no raw frames persist.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import tempfile
import time
import zipfile

import numpy as np

from .cache_embeddings import verify_rows
from .daisee import sha256,write_json
from .visual_sampling import VisualConfig,sample_visual_clip

_ENCODER=None
_ARCHIVE=None
_OUTPUT=None


def primary_rows(manifest,cohort_csv,split):
    if split not in {'train','validation'}:raise ValueError('Stage12 does not extract test')
    rows=verify_rows(manifest,split)
    with Path(cohort_csv).open(newline='',encoding='utf-8-sig') as stream:
        cohort=list(csv.DictReader(stream))
    ids=[r['clip_id'] for r in cohort]
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate cohort clip')
    selected={r['clip_id']:r for r in cohort if r['split']==split}
    if set(selected)!={r['clip_id'] for r in rows}:raise ValueError('Cohort does not match official labeled split')
    eligible=[];excluded=[]
    for row in rows:
        prior=selected[row['clip_id']]
        if prior['participant_id']!=row['participant_id'] or int(prior['engagement'])!=row['labels']['engagement']:
            raise ValueError('Cohort identity/label mismatch')
        if prior['status']=='OK':eligible.append({**row,'expected_video_sha256':prior['video_sha256']})
        else:excluded.append({'clip_id':row['clip_id'],'prior_status':prior['status']})
    return eligible,excluded


def _initialize(archive,weights,digest,output):
    global _ENCODER,_ARCHIVE,_OUTPUT
    import torch
    import cv2
    from ..ai.video_representation import FrozenMobileNet
    torch.set_num_threads(1);torch.set_num_interop_threads(1);torch.use_deterministic_algorithms(True)
    cv2.setNumThreads(1)
    _ENCODER=FrozenMobileNet(weights,digest);_ARCHIVE=zipfile.ZipFile(archive);_OUTPUT=Path(output)


def _extract(row):
    start=time.perf_counter();config=VisualConfig()
    result={k:row[k] for k in ['clip_id','participant_id','split']}
    result['engagement']=row['labels']['engagement']
    try:
        raw=_ARCHIVE.read(row['archive_member']);digest=hashlib.sha256(raw).hexdigest()
        if digest!=row['expected_video_sha256']:raise ValueError('Video differs from preserved primary cohort')
        result['video_sha256']=digest
        with tempfile.TemporaryDirectory(prefix='clip-',dir=_OUTPUT/'temporary') as directory:
            path=Path(directory)/('source'+Path(row['archive_member']).suffix);path.write_bytes(raw)
            sequence=sample_visual_clip(path,config)
            features=_ENCODER.encode(sequence,config)
        path=_OUTPUT/(row['clip_id']+'.npz')
        if path.exists():raise FileExistsError('Unjournaled existing embedding: '+str(path))
        np.savez_compressed(path,features=features,sample_times_s=np.asarray(sequence.sample_times_s),
                            preprocessing_id=np.array(config.preprocessing_id),backbone_sha256=np.array(_ENCODER.sha256))
        result.update(status='OK',file=path.name,sha256=sha256(path))
    except Exception as error:
        result.update(status='UNAVAILABLE',error=type(error).__name__+': '+str(error))
    result['extraction_seconds']=time.perf_counter()-start
    return result


def extract(manifest_path,cohort_csv,archive,weights,digest,split,output,*,workers=4):
    if workers not in range(1,9):raise ValueError('Workers must be 1..8')
    from ..ai.video_representation import FrozenMobileNet
    # Verify native loading before creating a cache or reading video.
    import torch
    torch.set_num_threads(1)
    encoder=FrozenMobileNet(weights,digest);del encoder
    manifest=json.loads(Path(manifest_path).read_text());rows,excluded=primary_rows(manifest,cohort_csv,split)
    if sha256(archive)!=manifest['source']['archive_sha256']:raise ValueError('Dataset archive hash mismatch')
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    (output/'temporary').mkdir(exist_ok=True);(output/'records').mkdir(exist_ok=True)
    config=VisualConfig();source_root=Path(__file__).resolve().parents[1]
    source_files=['video/stage12_cache.py','video/visual_sampling.py','video/sources.py','video_processor.py','ai/video_representation.py']
    provenance={'format':'daisee-visual-embeddings-v1','config':config.__dict__,
                'preprocessing_id':config.preprocessing_id,'backbone_sha256':digest,'pretrained_verified':True,
                'dataset_manifest_sha256':sha256(manifest_path),'cohort_csv_sha256':sha256(cohort_csv),
                'split':split,'previously_seen_test':False,'archive_sha256':manifest['source']['archive_sha256'],
                'libraries':{n:version(n) for n in ['torch','torchvision','numpy','opencv-contrib-python']},
                'source_sha256':{n:sha256(source_root/n) for n in source_files},
                'cohort':'unchanged P2 eligible primary cohort','primary_expected':len(rows),'prior_exclusions':excluded}
    # JSON canonicalizes tuples from the dataclass to lists before comparison.
    provenance=json.loads(json.dumps(provenance))
    identity=output/'identity.json'
    if identity.exists():
        if json.loads(identity.read_text())!=provenance:raise ValueError('Cache identity changed; use a new versioned directory')
    else:write_json(identity,provenance)
    records={};pending=[]
    for row in rows:
        path=output/'records'/(row['clip_id']+'.json')
        if path.exists():
            record=json.loads(path.read_text())
            if (record['clip_id'],record['participant_id'],record['split'],record['engagement'])!=(row['clip_id'],row['participant_id'],split,row['labels']['engagement']):
                raise ValueError('Journal identity mismatch')
            if record['status']=='OK' and sha256(output/record['file'])!=record['sha256']:raise ValueError('Changed cached embedding')
            records[row['clip_id']]=record
        else:pending.append(row)
    start=time.perf_counter();resumed=len(records)
    def progress():
        info={'split':split,'done':len(records),'total':len(rows),'resumed':resumed,
              'elapsed_seconds_this_run':time.perf_counter()-start,'statuses':dict(Counter(r['status'] for r in records.values()))}
        write_json(output/'progress.json',info);print(json.dumps(info),flush=True)
    progress()
    with ProcessPoolExecutor(max_workers=workers,initializer=_initialize,initargs=(str(archive),str(weights),digest,str(output))) as pool:
        for record in pool.map(_extract,pending,chunksize=1):
            write_json(output/'records'/(record['clip_id']+'.json'),record);records[record['clip_id']]=record
            if len(records)%25==0:progress()
    progress()
    write_json(output/'manifest.json',{**provenance,'records':[records[r['clip_id']] for r in rows],
                                     'complete':True,'workers':workers,'elapsed_seconds_this_run':time.perf_counter()-start})
    return records


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ['manifest','cohort_csv','archive','weights','sha256']:p.add_argument(name)
    p.add_argument('--split',choices=['train','validation'],required=True);p.add_argument('--out',required=True)
    p.add_argument('--workers',type=int,default=4);a=p.parse_args()
    extract(a.manifest,a.cohort_csv,a.archive,a.weights,a.sha256,a.split,a.out,workers=a.workers)
