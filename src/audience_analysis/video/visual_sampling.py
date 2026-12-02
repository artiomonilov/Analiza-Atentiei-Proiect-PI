"""P2 preprocessing for the ImageNet MobileNetV3 baseline; distinct from nearest-neighbor P1 v1."""
from dataclasses import asdict,dataclass
import hashlib
import json

import numpy as np

from ..contracts import PreparedSequence


@dataclass(frozen=True)
class VisualConfig:
    frames:int=10
    resize_short_edge:int=256
    crop:int=224
    sample_span_s:float=9.
    tolerance_s:float=.1
    weights_id:str='MobileNet_V3_Small_Weights.IMAGENET1K_V1'
    color:str='RGB'
    interpolation:str='bilinear_antialias_tensor'
    mean:tuple=(.485,.456,.406)
    std:tuple=(.229,.224,.225)

    def __post_init__(self):
        if (type(self.frames) is not int or not 2<=self.frames<=64 or self.resize_short_edge!=256 or self.crop!=224 or self.sample_span_s!=9.
            or self.tolerance_s!=.1 or self.weights_id!='MobileNet_V3_Small_Weights.IMAGENET1K_V1'
            or self.color!='RGB' or self.interpolation!='bilinear_antialias_tensor'
            or tuple(self.mean)!=(.485,.456,.406) or tuple(self.std)!=(.229,.224,.225)):
            raise ValueError('Unsupported pretrained visual preprocessing configuration')

    @property
    def preprocessing_id(self):
        return 'mnv3-imagenet-v1-'+hashlib.sha256(json.dumps(asdict(self),sort_keys=True).encode()).hexdigest()[:16]


def validate_visual_sequence(sequence,config):
    if not isinstance(sequence,PreparedSequence) or sequence.frames.shape!=(config.frames,3,224,224) or sequence.preprocessing_id!=config.preprocessing_id:
        raise ValueError('Visual sequence shape/preprocessing mismatch; do not reuse P1 nearest-neighbor input')
    expected=np.linspace(0,config.sample_span_s,config.frames)
    actual=np.asarray(sequence.sample_times_s)-sequence.sample_times_s[0]
    if not np.allclose(actual,expected,atol=config.tolerance_s,rtol=0):raise ValueError('Incorrect temporal sampling/order')


def prepare_visual_frames(frames_bgr,times,config=VisualConfig()):
    """Invoke the weight-specific torchvision transform exactly once on uint8 RGB tensors."""
    if len(frames_bgr)!=config.frames or len(times)!=config.frames:raise ValueError('Missing frames; padding/repetition forbidden')
    import torch
    from torchvision.models import MobileNet_V3_Small_Weights
    transform=MobileNet_V3_Small_Weights.IMAGENET1K_V1.transforms(antialias=True)
    values=[]
    for bgr in frames_bgr:
        if not isinstance(bgr,np.ndarray) or bgr.dtype!=np.uint8 or bgr.ndim!=3 or bgr.shape[2]!=3:
            raise ValueError('Original BGR uint8 required; normalized PreparedSequence must never be normalized again')
        rgb=torch.from_numpy(np.ascontiguousarray(bgr[:,:,::-1].transpose(2,0,1)))
        values.append(transform(rgb).numpy())
    sequence=PreparedSequence(np.stack(values).astype(np.float32),tuple(map(float,times)),config.preprocessing_id)
    validate_visual_sequence(sequence,config)
    return sequence


def sample_visual_clip(path,config=VisualConfig()):
    """Own source reading in P2; no labels per frame and no forward-filled missing frames."""
    from .sources import FileSource
    reader=FileSource(path)
    try:
        if not reader.duration_s or not 9.5<=reader.duration_s<=10.5 or reader.fps<=0:
            raise ValueError('Invalid fixed-10s clip duration/FPS')
        targets=np.linspace(0,config.sample_span_s,config.frames)
        indices=np.rint(targets*reader.fps).astype(int)
        if (np.diff(indices)<=0).any():raise ValueError('Insufficient distinct frames for sampling')
        images,times=[],[]
        for index,target in zip(indices,targets):
            item=reader.read_at_frame(int(index))
            if item is None:raise ValueError('Missing frame')
            _,timestamp,image=item
            if abs(timestamp-target)>config.tolerance_s:raise ValueError('Incompatible media timestamp; preserve exclusion')
            images.append(image);times.append(timestamp)
        return prepare_visual_frames(images,times,config)
    finally:reader.close()
