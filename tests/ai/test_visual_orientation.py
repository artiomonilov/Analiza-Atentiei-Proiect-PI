"""Geometrie/timpi sintetici; niciun model antrenat sau rezultat cognitiv."""
from dataclasses import replace
import json
import math

import pytest

from audience_analysis.ai.visual_orientation import (OrientationConfig, OrientationObservation,
                                                     VisualOrientationEstimator)


def config(**kwargs):
    return replace(OrientationConfig(window_seconds=2, min_valid_seconds=.5, min_coverage=.5,
                                     min_samples=4, max_gap_ms=300, calibration_seconds=.5,
                                     calibration_min_samples=6, calibration_timeout_seconds=3), **kwargs)


def observation(t, **kwargs):
    return replace(OrientationObservation("S01", "run1", t, t, 1, 0, 0., 0., (.5, .5), (.5, .5), True), **kwargs)


def calibrated(**kwargs):
    estimator = VisualOrientationEstimator(config(**kwargs))
    estimator.calibrate([observation(t) for t in range(0, 1000, 100)])
    return estimator


def window(estimator, **kwargs):
    for t in range(1000, 3100, 100): result = estimator.update(observation(t, **kwargs))
    return result


@pytest.mark.parametrize("yaw,pitch,iris,head,eye,score", [
    (0., 0., (.5, .5), 1., 1., 100.),
    (30., 0., (.5, .5), 0., 1., 40.),
    (0., 20., (.5, .5), 0., 1., 40.),
    (0., 0., (.7, .5), 1., 0., 60.),
    (15., 0., (.6, .5), .5, .5, 50.),
    (30., 20., (.9, .9), 0., 0., 0.),
])
def test_fixed_formula_and_numeric_bounds(yaw, pitch, iris, head, eye, score):
    result = window(calibrated(), yaw=yaw, pitch=pitch, left_iris=iris, right_iris=iris)
    assert result.status == "OK"
    assert result.head_alignment == pytest.approx(head)
    assert result.eye_alignment == pytest.approx(eye, abs=1e-14)
    assert result.visual_orientation_score == pytest.approx(score)
    assert 0 <= result.visual_orientation_score <= 100
    assert result.coverage == 1 and result.window_seconds == 2
    assert result.validated_for_attention is False
    assert "attention_probability" in result.to_dict()["interpretation"]


def test_components_are_time_weighted_not_frame_averaged():
    estimator = calibrated(max_gap_ms=1000)
    for t, yaw in [(1000, 0), (1100, 30), (2000, 30), (3000, 30)]:
        result = estimator.update(observation(t, yaw=yaw))
    assert result.head_alignment == pytest.approx(.025)
    assert result.visual_orientation_score == pytest.approx(41.5)


def test_clipped_window_integrates_boundary_and_tolerances_change_only_scales():
    first = window(calibrated(), yaw=15.)
    second = window(calibrated(yaw_tolerance_deg=60), yaw=15.)
    assert first.visual_orientation_score == pytest.approx(70)
    assert second.visual_orientation_score == pytest.approx(85)
    result = calibrated(max_gap_ms=1000)
    for t in [1000, 1600, 2200, 2800, 3400]: r = result.update(observation(t))
    assert r.coverage == 1 and r.valid_seconds == 2


def test_calibration_required_and_calibration_frames_excluded():
    estimator = VisualOrientationEstimator(config())
    assert estimator.update(observation(0)).status == "CALIBRATION_REQUIRED"
    estimator.request_calibration()
    for t in range(100, 701, 100): result = estimator.update(observation(t))
    assert estimator.reference is not None
    assert result.visual_orientation_score is None
    assert estimator.update(observation(800)).visual_orientation_score is None
    estimator.request_calibration()
    again = estimator.update(observation(900))
    assert again.calibration_generation == 2 and again.calibration_started_ms == 900
    assert again.visual_orientation_score is None


def test_calibration_rejects_insufficient_invalid_unstable_and_cross_target():
    samples = [observation(t) for t in range(0, 1000, 100)]
    for rows in [samples[:3], [replace(r, available=False) for r in samples],
                 [*samples[:-1], replace(samples[-1], yaw=8)],
                 [*samples[:-1], replace(samples[-1], track_id=2)],
                 [*samples[:-1], replace(samples[-1], left_iris=(.8, .5))]]:
        with pytest.raises(ValueError): VisualOrientationEstimator(config()).calibrate(rows)


def test_rejected_live_reference_and_timeout_never_produce_score():
    estimator = VisualOrientationEstimator(config())
    estimator.request_calibration()
    for t in range(0, 600, 100): result = estimator.update(observation(t, yaw=20 if t == 500 else 0))
    assert result.status == "CALIBRATION_REJECTED" and estimator.reference is None
    estimator.request_calibration()
    for t in range(600, 3800, 100): result = estimator.update(observation(t, available=False, track_id=None))
    assert estimator.reference is None and estimator.calibration_status == "REJECTED"
    assert result.visual_orientation_score is None


def test_calibration_waits_through_a_missing_blink_interval():
    estimator = VisualOrientationEstimator(config())
    estimator.request_calibration()
    for t in range(0, 800, 100):
        result = estimator.update(observation(t, available=t != 200))
        assert result.status != "CALIBRATION_REJECTED"
    assert estimator.reference is not None and estimator.reference.valid_duration_ms == 500
    assert result.visual_orientation_score is None


def test_both_eyes_contribute_and_invalidated_target_requires_new_calibration():
    estimator = calibrated()
    result = window(estimator, left_iris=(.9, .5))
    assert result.eye_alignment == pytest.approx(.5) and result.visual_orientation_score == pytest.approx(80)
    assert estimator.update(observation(3100, valid_for_target=False)).visual_orientation_score is None
    assert estimator.reference is None and estimator.calibration_status == "INVALIDATED"


def test_missing_face_or_blink_is_missing_coverage_not_zero_score():
    estimator = calibrated()
    assert window(estimator).visual_orientation_score == 100
    missing = estimator.update(observation(3100, track_id=None, available=False))
    assert missing.status == "PARTIAL" and missing.visual_orientation_score == pytest.approx(100)
    assert missing.coverage == pytest.approx(.95)
    returned = estimator.update(observation(3200))
    assert returned.visual_orientation_score == pytest.approx(100)
    for t in range(3300, 5500, 100): lost = estimator.update(observation(t, available=False))
    assert lost.visual_orientation_score is None and lost.coverage == 0


@pytest.mark.parametrize("changes", [dict(yaw=float('nan')), dict(pitch=float('inf')), dict(left_iris=None),
                                     dict(right_iris=(1.1, .5)), dict(available=False)])
def test_invalid_measurements_are_na(changes):
    result = window(calibrated(), **changes)
    assert result.visual_orientation_score is None and result.coverage == 0
    json.dumps(result.to_dict(), allow_nan=False)


def test_irregular_gap_is_not_filled_and_stale_timestamp_does_not_mutate_history():
    estimator = calibrated()
    estimator.update(observation(1000))
    assert estimator.update(observation(2000)).coverage == 0
    before = list(estimator.history)
    assert estimator.update(observation(1900)).status == "INVALID_TIMESTAMP"
    assert list(estimator.history) == before
    result = estimator.update(observation(2200, timestamp_ms=float('nan')))
    assert result.status == "INVALID_TIMESTAMP" and result.timestamp_ms is None
    json.dumps(result.to_dict(), allow_nan=False)


@pytest.mark.parametrize("changes", [dict(track_id=2), dict(run_id="run2"), dict(source_id="S02"),
                                     dict(capture_epoch=1), dict(coordinate_frame="neutral")])
def test_context_changes_invalidate_reference(changes):
    estimator = calibrated(); window(estimator)
    result = estimator.update(observation(3100, **changes))
    assert result.status == "CONTEXT_CHANGED" and result.visual_orientation_score is None
    assert estimator.reference is None


def test_multisource_instances_are_independent_and_results_reproducible():
    first, second = calibrated(), VisualOrientationEstimator(config())
    second.calibrate([observation(t, source_id="S02") for t in range(0, 1000, 100)])
    a, b = window(first), window(second, source_id="S02", yaw=30)
    assert a.visual_orientation_score == 100 and b.visual_orientation_score == 40
    assert first.reference.scope[0] == "S01" and second.reference.scope[0] == "S02"
    replica = window(calibrated())
    assert json.dumps(a.to_dict(), sort_keys=True) == json.dumps(replica.to_dict(), sort_keys=True)


def test_capacity_limit_and_config_validation():
    estimator = calibrated(max_samples=16)
    result = window(estimator)
    assert result.status == "CAPACITY_LIMIT" and result.visual_orientation_score is None
    for params in [dict(yaw_tolerance_deg=0), dict(min_coverage=1.1), dict(window_seconds=-1),
                   dict(calibration_min_samples=1), dict(max_gap_ms=-1)]:
        with pytest.raises(ValueError): config(**params)
