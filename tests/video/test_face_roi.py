import numpy as np
import pytest

pytest.importorskip('cv2')

from audience_analysis.video.face_roi import RoiConfig,RoiPreprocessor,validate_roi_sequence
from audience_analysis.video.preprocessing import select_faces


class DetectorFixture:
    def __init__(self,boxes,config):self.boxes=iter(boxes);self.config=config
    def detect(self,image):return select_faces(image,next(self.boxes),min_face_pixels=self.config.min_face_pixels,crop_margin=self.config.margin)


def inputs():
    image=np.zeros((300,400,3),np.uint8);image[:,:,2]=255
    return [image.copy() for _ in range(10)],tuple(range(10))


def test_no_face_multiple_faces_and_track_change_never_substitute_person():
    frames,times=inputs();config=RoiConfig();single=[(80,80,80,100)]
    for wrong,reason in [([], 'NO_FACE'), ([(80,80,80,100),(250,80,60,90)],'MULTIPLE_FACES'), ([(250,80,80,100)],'TRACK_CHANGED')]:
        boxes=[single]*10;boxes[5]=wrong
        out=RoiPreprocessor(config,detector=DetectorFixture(boxes,config)).prepare(frames,times)
        assert out.sequence is None and out.status=='ROI_UNAVAILABLE'
        assert out.observations[5]['status']==reason and out.crops[5] is None


def test_missing_frames_invalid_pixels_and_times_are_rejected():
    frames,times=inputs();config=RoiConfig()
    pre=RoiPreprocessor(config,detector=DetectorFixture([[(80,80,80,100)]]*10,config))
    with pytest.raises(ValueError):pre.prepare(frames[:9],times[:9])
    with pytest.raises(ValueError):pre.prepare(frames,tuple(i*.5 for i in range(10)))
    with pytest.raises(ValueError):pre.prepare([f.astype(np.float32) for f in frames],times)


def test_p2_crop_rgb_imagenet_and_repeated_preprocessing_parity():
    pytest.importorskip('torchvision')
    frames,times=inputs();config=RoiConfig();boxes=[[(2,5,80,100)]]*10
    def run():return RoiPreprocessor(config,detector=DetectorFixture(boxes,config)).prepare(frames,times)
    a=run();b=run();assert a.status=='OK';validate_roi_sequence(a.sequence,config)
    np.testing.assert_array_equal(a.sequence.frames,b.sequence.frames)
    np.testing.assert_allclose(a.sequence.frames[0,:,100,100],[(1-.485)/.229,-.456/.224,-.406/.225],rtol=1e-6)
    x0,y0,x1,y1=a.observations[0]['crop_bounds']
    np.testing.assert_array_equal(a.crops[0],frames[0][y0:y1,x0:x1])
    assert a.crops[0].shape[0]!=a.crops[0].shape[1]
    assert a.sequence.preprocessing_id.startswith('p2-face-roi-imagenet-v1-')
