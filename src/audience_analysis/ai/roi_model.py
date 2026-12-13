"""Offline ROI model; frozen prefix cache is exactly the stop-gradient boundary."""
from dataclasses import asdict
from importlib.metadata import version
import json
from pathlib import Path

import numpy as np
import torch
from torch import nn

from .predictor import ModelUnavailableError
from .video_representation import FrozenMobileNet
from ..video.daisee import sha256,write_json
from ..video.face_roi import RoiConfig,validate_roi_sequence


class RoiMeanModel(nn.Module):
    def __init__(self,features,*,partial=False):
        super().__init__();blocks=list(features.children())
        if len(blocks)!=13:raise ValueError('Expected torchvision MobileNetV3 Small thirteen blocks')
        self.prefix=nn.Sequential(*blocks[:11]);self.tail=nn.Sequential(*blocks[11:])
        self.pool=nn.AdaptiveAvgPool2d(1);self.head=nn.Linear(576,4);self.partial=partial
        self.requires_grad_(False);self.head.requires_grad_(True)
        if partial:self.tail.requires_grad_(True)
        for module in self.modules():
            if isinstance(module,nn.BatchNorm2d):module.requires_grad_(False)
        self.eval()

    def train(self,mode=True):
        super().train(mode);self.prefix.eval()
        for module in self.modules():
            if isinstance(module,nn.BatchNorm2d):module.eval()
        return self

    def frame_features(self,prefix):
        return self.pool(self.tail(prefix)).flatten(1)

    def forward_prefix(self,prefix):
        if prefix.ndim!=5 or prefix.shape[1:]!=(10,96,7,7):raise ValueError('Expected B,10,96,7,7 frozen prefix')
        batch=prefix.shape[0]
        return self.head(self.frame_features(prefix.reshape(-1,96,7,7)).reshape(batch,10,576).mean(1))

    def forward(self,frames):
        if frames.ndim!=5 or frames.shape[1:]!=(10,3,224,224):raise ValueError('Expected B,10,3,224,224 ROI tensor')
        with torch.no_grad():prefix=self.prefix(frames.reshape(-1,3,224,224))
        return self.forward_prefix(prefix.reshape(-1,10,96,7,7))


def pretrained_model(path,digest,*,partial=False):
    backbone=FrozenMobileNet(path,digest)
    model=RoiMeanModel(backbone.encoder[0],partial=partial)
    model.pretrained_verified=True;model.checkpoint_sha256=digest
    return model


def empty_model(*,partial=False):
    from torchvision.models import mobilenet_v3_small
    return RoiMeanModel(mobilenet_v3_small(weights=None).features,partial=partial)


def prefix_embeddings(model,sequence,config=RoiConfig()):
    validate_roi_sequence(sequence,config);model.eval()
    with torch.inference_mode():
        values=model.prefix(torch.from_numpy(sequence.frames.copy()))
        embeddings=model.frame_features(values)
    p=values.numpy().copy();e=embeddings.numpy().copy()
    if p.shape!=(10,96,7,7) or e.shape!=(10,576) or not np.isfinite(p).all() or not np.isfinite(e).all():raise ValueError('Invalid ROI embeddings')
    return p,e


def export_roi(directory,model,config,evidence):
    if not getattr(model,'pretrained_verified',False) or evidence.get('real_daisee_training') is not True:
        raise ValueError('Actual pretrained/trained experiment required')
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=False)
    torch.save({k:t.detach().cpu() for k,t in model.state_dict().items()},directory/'weights.pt')
    manifest={'format':'daisee-roi-mean-v1','version':'1.0.0','architecture':'mobilenet_v3_small_prefix11_tail2_mean_linear',
              'variant':'B_partial' if model.partial else 'A_frozen','classes':[0,1,2,3],
              'roi_config':asdict(config),'preprocessing_id':config.preprocessing_id,'input_shape':[10,3,224,224],
              'prefix_shape':[10,96,7,7],'weights_sha256':sha256(directory/'weights.pt'),
              'checkpoint_sha256':model.checkpoint_sha256,'evidence':evidence,
              'libraries':{n:version(n) for n in ['torch','torchvision','numpy','opencv-contrib-python']},
              'live_enabled':False,'validated_for_attention':False,'real_predictor_compatible':False,
              'compatibility_reason':'ROI selection, ImageNet interpolation/crop, versioned preprocessing and state format differ from P1 rgb-chw-v1'}
    write_json(directory/'manifest.json',manifest);return manifest


class RoiPredictor:
    def __init__(self,directory):
        self.model=None;self.reason=None
        try:
            directory=Path(directory);m=json.loads((directory/'manifest.json').read_text());self.manifest=m
            if (m.get('format')!='daisee-roi-mean-v1' or m.get('classes')!=[0,1,2,3] or m.get('live_enabled') is not False
                or m.get('variant') not in {'A_frozen','B_partial'} or not m['evidence'].get('real_daisee_training')
                or sha256(directory/'weights.pt')!=m['weights_sha256']):raise ValueError('Incompatible ROI package')
            self.config=RoiConfig(**m['roi_config'])
            if self.config.preprocessing_id!=m['preprocessing_id']:raise ValueError('ROI implementation/assets mismatch')
            if any(version(n)!=v for n,v in m['libraries'].items()):raise ValueError('Native library mismatch')
            model=empty_model(partial=m['variant']=='B_partial')
            model.load_state_dict(torch.load(directory/'weights.pt',map_location='cpu',weights_only=True),strict=True)
            self.model=model.cpu().eval()
        except (OSError,ValueError,KeyError,TypeError,RuntimeError,ImportError) as error:self.reason=str(error)

    def predict(self,sequence,*,live=False):
        result={'status':'MODEL_UNAVAILABLE','levels':None,'reason':self.reason,'validated_for_attention':False}
        if self.model is None:return result
        if live:return {**result,'status':'LIVE_DISABLED'}
        try:validate_roi_sequence(sequence,self.config)
        except (ValueError,TypeError,AttributeError) as error:return {**result,'status':'INCOMPATIBLE_INPUT','reason':str(error)}
        with torch.inference_mode():p=self.model(torch.from_numpy(sequence.frames.copy())[None]).double().softmax(-1)[0].numpy()
        return {**result,'status':'OK','levels':{'engagement':int(p.argmax())},'reason':None,'probabilities_daisee':p.tolist()}
