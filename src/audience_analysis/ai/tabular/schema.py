"""Dataset schema, deliberately separate from P1 sequence/ordinal contracts."""
import numpy as np
import pandas as pd

SCHEMA_ID = "mendeley-smzggbnkd2-v3-raw-v1"
VERSION = "mendeley-v3-tabular-1.0.0"
CATEGORICAL = ("head_pose", "gaze_direction")
FACE = ("face_present", "no_of_face", "face_x", "face_y", "face_w", "face_h",
        "left_eye_x", "left_eye_y", "right_eye_x", "right_eye_y", "nose_tip_x", "nose_tip_y",
        "mouth_x", "mouth_y", "face_conf")
HANDS = ("hand_count", "left_hand_x", "left_hand_y", "right_hand_x", "right_hand_y", "hand_obj_interaction")
HEAD = ("head_pose", "head_pitch", "head_yaw", "head_roll")
PHONE = ("phone_present", "phone_loc_x", "phone_loc_y", "phone_conf")
GAZE = ("gaze_on_screen", "gaze_direction", "gazePoint_x", "gazePoint_y",
        "pupil_left_x", "pupil_left_y", "pupil_right_x", "pupil_right_y")
FEATURES = (*FACE, *HANDS, *HEAD, *PHONE, *GAZE)
VARIANTS = {
    "A_all": FEATURES,
    "B_no_gaze_phone_hands": (*FACE, *HEAD),
    "C_presence_head": ("face_present", "no_of_face", *HEAD),
    # Candidate proxy only. Detector equivalence is NOT established on paired data.
    "D_presence_proxy_unvalidated": ("face_present",),
}
CLASSES = {"0": "Attentive (dataset label)", "1": "Inattentive (dataset label)"}
BINARY = {"face_present", "phone_present", "gaze_on_screen", "hand_obj_interaction"}
COUNTS = {"no_of_face", "hand_count"}
ENUMS = {"head_pose": {"forward", "left", "right", "down", "None"},
         "gaze_direction": {"center", "top_left", "top_right", "bottom_left", "bottom_right", "None"}}


def normalize(frame, columns=FEATURES, *, exact=False):
    """Reject missing fields/invalid values; blanks alone are missing, not literal None.

    Explicit null cells are supported by train-fitted imputers. Missing columns are
    a schema error and must never be synthesized for an application adapter.
    """
    columns = tuple(columns)
    if not frame.columns.is_unique or set(columns) - set(FEATURES) or "label" in columns:
        raise ValueError("Invalid feature schema or duplicate columns")
    if set(columns) - set(frame.columns):
        raise ValueError(f"Missing required features: {sorted(set(columns) - set(frame.columns))}")
    if exact and set(frame.columns) != set(columns):
        raise ValueError("Unexpected columns; target and metadata are not prediction features")
    result = frame.loc[:, list(columns)].copy()
    for c in columns:
        values = result[c].replace(r"^\s*$", np.nan, regex=True)
        if c in CATEGORICAL:
            values = values.map(lambda v: np.nan if pd.isna(v) else str(v).strip())
            if set(values.dropna()) - ENUMS[c]:
                raise ValueError(f"Unknown category in {c}")
        else:
            values = pd.to_numeric(values, errors="raise").astype(float)
            if np.isinf(values).any():
                raise ValueError(f"Non-finite {c}")
            if c in BINARY and not values.dropna().isin([0, 1]).all():
                raise ValueError(f"Expected binary {c}")
            if c in COUNTS and ((values.dropna() < 0).any() or (values.dropna() % 1 != 0).any()):
                raise ValueError(f"Expected nonnegative integral {c}")
        result[c] = values
    return result


def labels(frame):
    y = pd.to_numeric(frame["label"], errors="raise")
    if y.isna().any() or not y.isin([0, 1]).all():
        raise ValueError("Labels must be 0=Attentive or 1=Inattentive")
    return y.astype(int)


def feature_schema(columns):
    return [{"name": c, "dtype": "category" if c in CATEGORICAL else "number",
             "unit": ("source_pose_units_unverified" if c in HEAD[1:] else
                      "source_image_coordinates_unverified" if c.endswith(("_x", "_y", "_w", "_h")) else
                      "source_confidence_scale" if c.endswith("_conf") else
                      "category" if c in CATEGORICAL else "binary_or_count"),
             "nullable_cell": True} for c in columns]
