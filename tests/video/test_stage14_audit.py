"""Audit safeguards only: no training, checkpoint loading or video decoding."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

_path = Path(__file__).resolve().parents[2] / "scripts/audit_stage14.py"
_spec = importlib.util.spec_from_file_location("stage14_audit", _path)
audit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(audit)


def test_unavailable_roi_keeps_class_and_participant_denominator():
    rows = [
        dict(split="train", participant_id="a", engagement=0, status="ROI_UNAVAILABLE"),
        dict(split="train", participant_id="a", engagement=0, status="OK"),
        dict(split="train", participant_id="a", engagement=1, status="OK"),
        dict(split="validation", participant_id="b", engagement=0, status="OK"),
    ]
    coverage = audit.roi_coverage(rows)
    assert coverage[0] == dict(split="train", participant_id="a", **{"class": 0},
                               attempted=2, eligible=1, excluded=1, coverage=0.5)
    assert sum(r["attempted"] for r in coverage) == 4
    assert {r["split"] for r in coverage} == {"train", "validation"}


def test_many_clips_do_not_become_independent_participants():
    rows = [dict(participant_id="a", engagement=0)] * 20
    rows += [dict(participant_id="b", engagement=0)]
    summary = audit.participant_summary(rows, lambda r: r["engagement"])
    assert summary[0]["clips"] == 21
    assert summary[0]["people"] == 2
    assert summary[0]["maximum_person_fraction"] == 20 / 21
    assert summary[1]["people"] == 0


def test_present_rare_labels_can_have_no_predictions():
    p = np.array([[.1, .1, .7, .1], [.1, .2, .1, .6], [.1, .1, .6, .2]])
    summary = audit.probability_summary([0, 1, 2], p)
    assert [r["support"] for r in summary] == [1, 1, 1, 0]
    assert [r["predicted_count"] for r in summary] == [0, 0, 2, 1]
    assert summary[3]["mean_true_class_probability"] is None


@pytest.mark.parametrize("p", [np.zeros((1, 4)), np.full((1, 4), np.nan),
                                np.array([[1.1, -.1, 0., 0.]])])
def test_corrupt_saved_probabilities_are_rejected(p):
    with pytest.raises(ValueError):
        audit.probability_summary([0], p)
