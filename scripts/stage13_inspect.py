"""Local-only representative ROI QA and native resource/partial-tail benchmark."""
import json
from pathlib import Path
import tempfile
import time
import zipfile

import cv2
import numpy as np
import torch

from audience_analysis.ai.roi_model import pretrained_model,prefix_embeddings
from audience_analysis.ai.stage12_training import resources
from audience_analysis.video.face_roi import RoiConfig,RoiPreprocessor,read_clip
from audience_analysis.video.stage12_cache import primary_rows
from audience_analysis.video.daisee import write_json


def tile(image,label):
    canvas=np.full((240,280,3),30,np.uint8)
    if image is not None:
        h,w=image.shape[:2];scale=min(260/w,205/h)
        resized=cv2.resize(image,(max(1,round(w*scale)),max(1,round(h*scale))))
        y=(210-resized.shape[0])//2;x=(280-resized.shape[1])//2
        canvas[y:y+resized.shape[0],x:x+resized.shape[1]]=resized
    cv2.putText(canvas,label,(5,228),cv2.FONT_HERSHEY_SIMPLEX,.4,(240,240,240),1)
    return canvas


def main():
    torch.set_num_threads(1);cv2.setNumThreads(1)
    root=Path.cwd();stage=root/'artifacts/stage13';qa=stage/'local-qa';qa.mkdir(exist_ok=True)
    if (qa/'representative-roi-inputs.png').exists():raise FileExistsError('Keep previous successful local QA')
    config=json.loads((root/'configs/stage13-training.json').read_text());roi=RoiConfig(**config['roi'])
    model=pretrained_model(root/'artifacts/pretrained/mobilenet_v3_small-047dcff4.pth',config['checkpoint_sha256'])
    pre=RoiPreprocessor(roi);manifest=json.loads((root/'artifacts/daisee/manifest.json').read_text())
    selected=[]
    for split in ['train','validation']:
        rows,_=primary_rows(manifest,root/'artifacts/daisee/p2-features-final-v1/features.csv',split)
        for c in range(4):selected.append(next(r for r in rows if r['labels']['engagement']==c))
    image_rows=[];audit=[];last_prefix=None
    with zipfile.ZipFile('C:/Users/artio/Downloads/DAiSEE.zip') as z:
        for row in selected:
            start=time.perf_counter()
            with tempfile.TemporaryDirectory(prefix='qa-',dir=stage) as directory:
                path=Path(directory)/('clip'+Path(row['archive_member']).suffix);path.write_bytes(z.read(row['archive_member']))
                out=read_clip(path,pre)
            if out.sequence is not None:last_prefix,_=prefix_embeddings(model,out.sequence,roi)
            panels=[]
            for index in [0,9]:
                panels.append(tile(out.crops[index],row['clip_id']+f' ROI t={index}'))
                normalized=None
                if out.sequence is not None:
                    rgb=np.clip((out.sequence.frames[index].transpose(1,2,0)*np.array([.229,.224,.225])+np.array([.485,.456,.406]))*255,0,255).round().astype(np.uint8)
                    normalized=rgb[:,:,::-1]
                panels.append(tile(normalized,'actual model input' if normalized is not None else 'UNAVAILABLE - no model input'))
            image_rows.append(np.concatenate(panels,axis=1))
            audit.append({'clip_id':row['clip_id'],'split':row['split'],'engagement':row['labels']['engagement'],
                          'status':out.status,'observations':out.observations,'wall_seconds':time.perf_counter()-start})
    cv2.imwrite(str(qa/'representative-roi-inputs.png'),np.concatenate(image_rows,axis=0))
    (qa/'LOCAL-ONLY.txt').write_text('Authorized local research QA only. No redistribution/public report/bundle of participant images.\n')
    if last_prefix is None:raise ValueError('No valid ROI in smoke sample')
    partial=pretrained_model(root/'artifacts/pretrained/mobilenet_v3_small-047dcff4.pth',config['checkpoint_sha256'],partial=True)
    batch=torch.from_numpy(np.stack([last_prefix]*4));optimizer=torch.optim.Adam([p for p in partial.parameters() if p.requires_grad],lr=1e-4)
    start=time.perf_counter();partial.train();loss=torch.nn.functional.cross_entropy(partial.forward_prefix(batch),torch.tensor([0,1,2,3]))
    loss.backward();torch.nn.utils.clip_grad_norm_(partial.parameters(),1.);optimizer.step()
    write_json(stage/'visual-preflight.json',{'samples':audit,'resources':resources(),'roi_config':config['roi'],
        'preprocessing_id':roi.preprocessing_id,'partial_step_4_clips_seconds':time.perf_counter()-start,
        'trainable_parameters_B':sum(p.numel() for p in partial.parameters() if p.requires_grad),
        'all_parameters':sum(p.numel() for p in partial.parameters()),'local_qa_image':'local-qa/representative-roi-inputs.png',
        'qa_images_publishable':False,'test_used':False,'benchmark_is_software_step_not_a_trained_experiment':True})
    print(json.dumps({'smoke_statuses':[r['status'] for r in audit],'partial_step_4_seconds':time.perf_counter()-start},indent=2))


if __name__=='__main__':main()
