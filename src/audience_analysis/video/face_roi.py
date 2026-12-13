"""P2 face-ROI v1: unique face, stable track, ten genuine crops, ImageNet transform.

This is a batch preprocessor usable on already-captured frames; only read_clip
opens an offline source. It does not modify the application worker or UI.
"""
from dataclasses import asdict,dataclass
from functools import lru_cache
import hashlib
import json
from pathlib import Path

import numpy as np

from ..contracts import PreparedSequence
from .preprocessing import FaceDetector,DEFAULT_DETECTOR_PATH
from .tracking import FaceTracker
from .visual_sampling import VisualConfig,prepare_visual_frames


@dataclass(frozen=True)
class RoiConfig:
    version:str='p2-face-roi-imagenet-v1'
    frames:int=10
    margin:float=.15
    min_face_pixels:int=40
    score_threshold:float=.8
    tracker_iou:float=.3
    tracker_max_missed_s:float=1.5

    def __post_init__(self):
        if (self.version!='p2-face-roi-imagenet-v1' or self.frames!=10 or type(self.frames) is not int
            or not 0<=self.margin<=.5 or self.min_face_pixels<1 or not 0<self.score_threshold<=1
            or self.tracker_iou!=.3 or self.tracker_max_missed_s!=1.5):raise ValueError('Unsupported ROI configuration')

    @property
    def preprocessing_id(self):return _identity(self)


@lru_cache(maxsize=8)
def _identity(config):
    from .daisee import sha256
    root=Path(__file__).resolve().parents[1]
    sources=['video/face_roi.py','video/preprocessing.py','video/tracking.py','video/visual_sampling.py','video/sources.py','video_processor.py']
    parameters={'roi':asdict(config),'imagenet':asdict(VisualConfig()),'policy':'reject clip if any absent/ambiguous/changed/low-quality ROI; no padding',
                'detector_sha256':sha256(DEFAULT_DETECTOR_PATH),'source_sha256':{n:sha256(root/n) for n in sources}}
    # PreparedSequence identifiers have an 80-character limit; retain 192 hash bits.
    return config.version+'-'+hashlib.sha256(json.dumps(parameters,sort_keys=True).encode()).hexdigest()[:48]


def crop_bounds(box,shape,margin):
    """Audit coordinates matching P2 select_faces; crops themselves come from P2."""
    height,width=shape[:2];x,y,w,h=map(int,box);pad=int(max(w,h)*margin)
    return max(0,x-pad),max(0,y-pad),min(width,x+w+pad),min(height,y+h+pad)


def validate_roi_sequence(sequence,config=RoiConfig()):
    if (not isinstance(sequence,PreparedSequence) or sequence.frames.shape!=(10,3,224,224)
        or sequence.preprocessing_id!=config.preprocessing_id):raise ValueError('ROI sequence shape/provenance mismatch')
    times=np.asarray(sequence.sample_times_s)
    if not np.allclose(times-times[0],np.arange(10),atol=.1,rtol=0):raise ValueError('ROI timestamps/order mismatch')


@dataclass
class RoiPreparation:
    sequence:PreparedSequence|None
    status:str
    observations:list
    crops:list


class RoiPreprocessor:
    def __init__(self,config=RoiConfig(),*,detector=None):
        self.config=config
        self.detector=detector or FaceDetector(min_face_pixels=config.min_face_pixels,crop_margin=config.margin,score_threshold=config.score_threshold)

    def prepare(self,frames_bgr,times):
        if len(frames_bgr)!=10 or len(times)!=10:raise ValueError('Ten actual frames required; no padding')
        if not np.allclose(np.asarray(times)-times[0],np.arange(10),atol=.1,rtol=0):raise ValueError('Incorrect sampling times')
        tracker=FaceTracker(iou_threshold=.3,max_missed_s=1.5);target=None;observations=[];crops=[]
        import cv2
        for image,timestamp in zip(frames_bgr,times):
            if not isinstance(image,np.ndarray) or image.dtype!=np.uint8 or image.ndim!=3 or image.shape[2]!=3:
                raise ValueError('Original BGR uint8 frames required')
            detection=self.detector.detect(image)
            ids,_=tracker.update(detection.boxes,float(timestamp))
            item={'timestamp_s':float(timestamp),'face_count':len(detection.boxes),'boxes':[list(b) for b in detection.boxes],
                  'frame_shape':list(image.shape),'status':'OK','crop_bounds':None,'track_id':None}
            crop=None
            if not detection.boxes:item['status']='NO_FACE'
            elif len(detection.boxes)!=1:item['status']='MULTIPLE_FACES'
            elif not detection.crops or detection.crops[0] is None:item['status']='LOW_QUALITY'
            else:
                item['track_id']=int(ids[0])
                if target is None:target=ids[0]
                if ids[0]!=target:item['status']='TRACK_CHANGED'
                else:
                    crop=detection.crops[0]
                    bounds=crop_bounds(detection.boxes[0],image.shape,self.config.margin)
                    x0,y0,x1,y1=bounds
                    if not np.array_equal(crop,image[y0:y1,x0:x1]):raise ValueError('P2 crop/audit parity failure')
                    item.update(crop_bounds=list(bounds),crop_shape=list(crop.shape),
                                crop_aspect_ratio=crop.shape[1]/crop.shape[0],
                                laplacian_variance=float(cv2.Laplacian(cv2.cvtColor(crop,cv2.COLOR_BGR2GRAY),cv2.CV_64F).var()))
            observations.append(item);crops.append(crop)
        failures=[r['status'] for r in observations if r['status']!='OK']
        if failures:return RoiPreparation(None,'ROI_UNAVAILABLE',observations,crops)
        # The official transform preserves aspect ratio up to the prescribed central crop.
        prepared=prepare_visual_frames(crops,times,VisualConfig())
        sequence=PreparedSequence(prepared.frames,prepared.sample_times_s,self.config.preprocessing_id)
        validate_roi_sequence(sequence,self.config)
        return RoiPreparation(sequence,'OK',observations,crops)


def read_clip(path,preprocessor):
    from .sources import FileSource
    reader=FileSource(path)
    try:
        if not reader.duration_s or not 9.5<=reader.duration_s<=10.5 or reader.fps<=0:raise ValueError('Invalid duration/FPS')
        indices=np.rint(np.arange(10)*reader.fps).astype(int)
        if (np.diff(indices)<=0).any():raise ValueError('Not enough distinct frames')
        frames=[];times=[]
        for index,target in zip(indices,range(10)):
            item=reader.read_at_frame(int(index))
            if item is None:raise ValueError('Missing video frame')
            _,timestamp,image=item
            if abs(timestamp-target)>.1:raise ValueError('Incompatible timestamp')
            frames.append(image);times.append(timestamp)
        return preprocessor.prepare(frames,times)
    finally:reader.close()
