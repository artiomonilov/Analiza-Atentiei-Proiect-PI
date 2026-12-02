"""Offline frozen ImageNet encoder + mean pooling + trainable head. Never downloads weights."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import time

import numpy as np

from .predictor import ModelUnavailableError
from ..video.daisee import sha256,write_json
from ..video.visual_sampling import VisualConfig,validate_visual_sequence

WEIGHTS_URL='https://download.pytorch.org/models/mobilenet_v3_small-047dcff4.pth'
WEIGHTS_NAME='mobilenet_v3_small-047dcff4.pth'


def resource_status(path=None):
    """Inventory only, without importing torchvision or triggering a download."""
    if path is None:
        import torch
        path=Path(torch.hub.get_dir())/'checkpoints'/WEIGHTS_NAME
    path=Path(path)
    return {'status':'LOCAL_CANDIDATE' if path.is_file() else 'MODEL_UNAVAILABLE',
            'resource':WEIGHTS_NAME,'official_url':WEIGHTS_URL,'exists':path.is_file(),
            'sha256':sha256(path) if path.is_file() else None,'downloaded':False}


class FrozenMobileNet:
    def __init__(self,path,expected_sha256):
        path=Path(path)
        if not path.is_file():raise ModelUnavailableError('MODEL_UNAVAILABLE: local pretrained MobileNetV3 Small weights missing; no random substitute')
        if (not isinstance(expected_sha256,str) or len(expected_sha256)!=64 or not expected_sha256.startswith('047dcff4')
                or sha256(path)!=expected_sha256):
            raise ModelUnavailableError('MODEL_UNAVAILABLE: require full trusted checksum matching official ImageNet checkpoint identity')
        try:
            import torch
            from torch import nn
            from torchvision.models import mobilenet_v3_small
            # weights=None is deliberate: network-backed weight loading is never called.
            base=mobilenet_v3_small(weights=None)
            base.load_state_dict(torch.load(path,map_location='cpu',weights_only=True),strict=True)
            self.encoder=nn.Sequential(base.features,base.avgpool,nn.Flatten()).cpu().eval()
            self.encoder.requires_grad_(False)
            self.sha256=expected_sha256;self.pretrained_verified=True
        except (ImportError,RuntimeError,ValueError,OSError) as error:
            raise ModelUnavailableError('MODEL_UNAVAILABLE: incompatible local torch/torchvision/checkpoint') from error

    def encode(self,sequence,config=VisualConfig()):
        return encode_prepared(sequence,self.encoder,config)


def encode_prepared(sequence,encoder,config=VisualConfig()):
    """Encoder consumes already-normalized RGB TCHW; no second transform."""
    validate_visual_sequence(sequence,config)
    import torch
    encoder.cpu().eval()
    with torch.inference_mode():features=encoder(torch.from_numpy(sequence.frames.copy())).detach().cpu().numpy()
    if features.shape!=(config.frames,576) or not np.isfinite(features).all():raise ValueError('Invalid frame embeddings')
    return features.astype(np.float32)


def mean_pool(features):
    x=np.asarray(features)
    if x.ndim!=2 or x.shape[1]!=576 or len(x)<2 or not np.isfinite(x).all():raise ValueError('Invalid ordered embedding sequence')
    return x.mean(axis=0,dtype=np.float32)


def fit_linear_head(train_x,train_y,val_x,val_y,*,seed=42,max_epochs=100,patience=10,lr=.001):
    """Small head only; validation early stopping, no test argument or encoder gradients."""
    import torch
    from torch import nn
    from .feature_engagement.training import metrics
    if max_epochs<1 or patience<1 or lr<=0:raise ValueError('Invalid optimization budget')
    if set(np.asarray(train_y))!={0,1,2,3}:raise ValueError('All four training classes required')
    for x,y in [(train_x,train_y),(val_x,val_y)]:
        if np.asarray(x).ndim!=2 or np.asarray(x).shape[1]!=576 or len(x)!=len(y) or not len(y) or not np.isfinite(x).all():raise ValueError('Bad pooled features')
        if not set(np.asarray(y))<={0,1,2,3}:raise ValueError('Bad engagement label mapping')
    torch.manual_seed(seed);torch.use_deterministic_algorithms(True)
    head=nn.Linear(576,4).cpu();optimizer=torch.optim.Adam(head.parameters(),lr=lr)
    loss_fn=nn.CrossEntropyLoss();x=torch.as_tensor(train_x,dtype=torch.float32);y=torch.as_tensor(train_y,dtype=torch.long)
    v=torch.as_tensor(val_x,dtype=torch.float32)
    best=None;best_key=None;stale=0;history=[];start=time.perf_counter()
    for epoch in range(max_epochs):
        head.train();optimizer.zero_grad();loss=loss_fn(head(x),y);loss.backward();optimizer.step();head.eval()
        with torch.inference_mode():p=head(v).to(torch.float64).softmax(-1).numpy()
        score=metrics(val_y,p);key=(score['macro_f1'],score['balanced_accuracy'],-score['ordinal_mae'])
        history.append({'epoch':epoch+1,'train_loss':float(loss.detach()),'validation_macro_f1':score['macro_f1']})
        if best_key is None or key>best_key:
            best_key=key;best={k:t.detach().clone() for k,t in head.state_dict().items()};stale=0
        else:stale+=1
        if stale>=patience:break
    head.load_state_dict(best);head.eval()
    return head,{'epochs':len(history),'history':history,'fit_seconds':time.perf_counter()-start,'seed':seed,
                 'parameters':{'max_epochs':max_epochs,'patience':patience,'learning_rate':lr,'optimizer':'Adam','loss':'unweighted cross entropy'},
                 'early_stopping':'validation macro-F1, balanced accuracy, lower ordinal MAE; patience='+str(patience)}


def export_visual_package(directory,backbone,head,config,evidence):
    """Export only a genuinely pretrained/trained run; fixtures cannot become a real package."""
    if not getattr(backbone,'pretrained_verified',False) or evidence.get('real_daisee_embeddings') is not True or evidence.get('head_trained') is not True:
        raise ValueError('Real pretrained encoder and real trained-head evidence required; no fixture package')
    import torch
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=False)
    torch.save({'encoder':backbone.encoder.state_dict(),'head':head.state_dict()},directory/'weights.pt')
    from importlib.metadata import version
    m={'format':'frozen-mnv3-mean-v1','version':'1.0.0','architecture':'mobilenet_v3_small_frozen_mean_linear','classes':[0,1,2,3],
       'preprocessing':asdict(config),'preprocessing_id':config.preprocessing_id,'weights_sha256':sha256(directory/'weights.pt'),
       'backbone_sha256':backbone.sha256,'evidence':evidence,'live_enabled':False,'validated_for_attention':False,
       'libraries':{n:version(n) for n in ['torch','torchvision','numpy']},
       'real_predictor_compatible':False,'compatibility_reason':'P1 v1 nearest-neighbor resize does not implement ImageNet bilinear resize+center-crop'}
    write_json(directory/'manifest.json',m);return m


class VideoMeanPredictor:
    def __init__(self,directory):
        self.model=None;self.reason=None
        try:
            p=Path(directory);self.manifest=json.loads((p/'manifest.json').read_text())
            m=self.manifest
            if (m.get('format')!='frozen-mnv3-mean-v1' or m.get('live_enabled') is not False
                or m.get('classes')!=[0,1,2,3] or not m.get('evidence',{}).get('head_trained')
                or not m['evidence'].get('real_daisee_embeddings') or sha256(p/'weights.pt')!=m['weights_sha256']):raise ValueError('Incompatible visual package')
            import torch
            from torch import nn
            from torchvision.models import mobilenet_v3_small
            b=mobilenet_v3_small(weights=None);self.encoder=nn.Sequential(b.features,b.avgpool,nn.Flatten()).eval()
            self.model=nn.Linear(576,4).eval();state=torch.load(p/'weights.pt',map_location='cpu',weights_only=True)
            self.encoder.load_state_dict(state['encoder'],strict=True);self.model.load_state_dict(state['head'],strict=True)
            self.config=VisualConfig(**m['preprocessing'])
            if self.config.preprocessing_id!=m['preprocessing_id']:raise ValueError('Preprocessing hash mismatch')
        except (OSError,ImportError,ValueError,KeyError,RuntimeError) as e:self.model=None;self.reason=str(e)

    def predict(self,sequence,*,live=False):
        result={'status':'MODEL_UNAVAILABLE','reason':self.reason,'levels':None,'validated_for_attention':False}
        if self.model is None:return result
        if live:return {**result,'status':'LIVE_DISABLED'}
        import torch
        x=mean_pool(encode_prepared(sequence,self.encoder,self.config))
        with torch.inference_mode():p=self.model(torch.from_numpy(x)).to(torch.float64).softmax(-1).numpy()
        return {**result,'status':'OK','reason':None,'levels':{'engagement':int(p.argmax())},'probabilities_daisee':p.tolist()}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--weights');p.add_argument('--sha256');p.add_argument('--out',required=True)
    a=p.parse_args();status=resource_status(a.weights)
    if status['exists']:
        FrozenMobileNet(a.weights,a.sha256);status['status']='VERIFIED_LOCAL_RESOURCE'
    write_json(a.out,status);print(json.dumps(status,indent=2))
