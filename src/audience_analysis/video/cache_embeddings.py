"""Explicit local DAiSEE → frame embeddings. P2 owns all archive/video IO."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import tempfile
import zipfile

import numpy as np

from .daisee import sha256,write_json
from .visual_sampling import VisualConfig,sample_visual_clip


def verify_rows(manifest,split,*,allow_seen_test=False):
    if manifest.get('format')!='daisee-p2-manifest-v1' or not manifest['source'].get('research_authorized'):
        raise ValueError('Authorized official manifest required')
    if split not in {'train','validation','test'} or (split=='test' and not allow_seen_test):raise ValueError('Previously seen test is disabled by default')
    people=defaultdict(set);ids=set()
    for row in manifest['clips']:
        if row['clip_id'] in ids:raise ValueError('Duplicate clip ID')
        ids.add(row['clip_id']);people[row['participant_id']].add(row['split'])
    if any(len(v)>1 for v in people.values()):raise ValueError('Participant leakage')
    return [r for r in manifest['clips'] if r['split']==split and r.get('labels') is not None]


def cache(manifest_path,archive,weights,expected_sha256,split,output,*,allow_seen_test=False):
    from ..ai.video_representation import FrozenMobileNet
    # Missing weights fail here, BEFORE reading any video or writing a cache.
    backbone=FrozenMobileNet(weights,expected_sha256)
    manifest=json.loads(Path(manifest_path).read_text());rows=verify_rows(manifest,split,allow_seen_test=allow_seen_test)
    if sha256(archive)!=manifest['source']['archive_sha256']:raise ValueError('Archive changed')
    output=Path(output);output.mkdir(parents=True,exist_ok=False);config=VisualConfig();index=[]
    with zipfile.ZipFile(archive) as z:
        for row in rows:
            result={k:row[k] for k in ['clip_id','participant_id','split']};result['engagement']=row['labels']['engagement']
            try:
                raw=z.read(row['archive_member'])
                import hashlib
                result['video_sha256']=hashlib.sha256(raw).hexdigest()
                with tempfile.TemporaryDirectory(prefix='visual-',dir=output) as temporary:
                    name=Path(temporary)/('clip'+Path(row['archive_member']).suffix);name.write_bytes(raw)
                    sequence=sample_visual_clip(name,config)
                    values=backbone.encode(sequence,config)
                file=output/(row['clip_id']+'.npz')
                np.savez_compressed(file,features=values,sample_times_s=np.array(sequence.sample_times_s),
                                    preprocessing_id=np.array(config.preprocessing_id),backbone_sha256=np.array(backbone.sha256))
                result.update(status='OK',file=file.name,sha256=sha256(file))
            except (OSError,ValueError,RuntimeError,zipfile.BadZipFile) as e:result.update(status='UNAVAILABLE',error=str(e))
            index.append(result)
    from importlib.metadata import version
    write_json(output/'manifest.json',{'format':'daisee-visual-embeddings-v1','config':config.__dict__,
        'preprocessing_id':config.preprocessing_id,'backbone_sha256':backbone.sha256,'pretrained_verified':True,
        'dataset_manifest_sha256':sha256(manifest_path),'split':split,'previously_seen_test':split=='test',
        'libraries':{n:version(n) for n in ['torch','torchvision','numpy']},'records':index})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('manifest');p.add_argument('archive');p.add_argument('weights');p.add_argument('sha256')
    p.add_argument('--split',choices=['train','validation','test'],required=True);p.add_argument('--out',required=True)
    p.add_argument('--allow-previously-seen-test',action='store_true');a=p.parse_args()
    cache(a.manifest,a.archive,a.weights,a.sha256,a.split,a.out,allow_seen_test=a.allow_previously_seen_test)
