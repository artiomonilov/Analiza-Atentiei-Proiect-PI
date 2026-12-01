"""Network-free tabular contracts; all training data here are synthetic."""
import json

import numpy as np
import pytest

pytest.importorskip("sklearn")
pd = pytest.importorskip("pandas")

from audience_analysis.ai.tabular import training
from audience_analysis.ai.tabular.dataset import audit_dataset, clean_dataset, feature_keys, read_dataset, sha256
from audience_analysis.ai.tabular.predictor import TabularPredictor, inspect_package
from audience_analysis.ai.tabular.schema import FEATURES, SCHEMA_ID, VARIANTS, labels, normalize


@pytest.fixture
def data():
    rng = np.random.default_rng(21)
    n = 140
    frame = pd.DataFrame({c: rng.normal(size=n) for c in FEATURES})
    for c in ["face_present", "phone_present", "gaze_on_screen", "hand_obj_interaction"]:
        frame[c] = rng.integers(0, 2, n)
    frame["no_of_face"] = frame.face_present
    frame["hand_count"] = rng.integers(0, 3, n)
    frame["head_pose"] = np.where(frame.face_present == 1, "forward", "None")
    frame["gaze_direction"] = np.where(frame.gaze_on_screen == 1, "center", "None")
    frame["label"] = ((frame.head_yaw + frame.phone_present) > .5).astype(int)
    return frame


def test_read_zip_selects_v3_only(tmp_path, data):
    import zipfile
    path = tmp_path / "data.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("x/attention_detection_dataset_v1.csv", "wrong,data")
        archive.writestr("x/attention_detection_dataset_v3.csv", data.to_csv(index=False))
    frame, source = read_dataset(path)
    assert len(frame) == len(data) and "None" in set(frame.head_pose)
    assert source["input_sha256"] == sha256(path) and source["version"] == 3


def test_schema_preserves_structural_none_and_explicit_missing(data):
    data.loc[0, "head_pose"] = "None"
    data.loc[1, "head_pose"] = ""
    data.loc[2, "head_pitch"] = np.nan
    x = normalize(data)
    assert x.loc[0, "head_pose"] == "None" and pd.isna(x.loc[1, "head_pose"])
    assert pd.isna(x.loc[2, "head_pitch"])
    with pytest.raises(ValueError, match="Missing required"):
        normalize(data.drop(columns="head_yaw"))
    with pytest.raises(ValueError):
        normalize(data, ["label"])
    with pytest.raises(ValueError):
        normalize(data.assign(head_yaw=np.inf))
    with pytest.raises(ValueError):
        normalize(data.assign(gaze_direction="mystery"))
    with pytest.raises(ValueError):
        labels(data.assign(label=2))


def test_duplicates_and_conflicting_labels_removed_before_split(data):
    duplicate = data.iloc[[0, 1]].copy()
    duplicate.loc[duplicate.index[1], "label"] = 1 - duplicate.iloc[1].label
    frame = pd.concat([data, duplicate], ignore_index=True)
    report = audit_dataset(frame, {"test": True})
    x, y, keys, policy = clean_dataset(frame)
    assert report["exact_duplicate_rows"] == 1 and report["contradictory_feature_groups"] == 1
    assert policy["conflicting_rows_removed"] == 2 and not keys.duplicated().any()
    split = training.split_dataset(x, y)
    assert not (set(split["train"]) & set(split["test"]))
    assert not (set(keys.loc[split["train"]]) & set(keys.loc[split["validation"]]))
    assert not (set(keys.loc[split["test"]]) & set(keys.loc[split["validation"]]))
    assert training.split_dataset(x, y) == split
    assert len(x) == len(data)-1


def test_split_rejects_duplicates_or_misaligned_labels(data):
    x = normalize(data)
    y = labels(data)
    with pytest.raises(ValueError):
        training.split_dataset(pd.concat([x, x.iloc[[0]]]), pd.concat([y, y.iloc[[0]]]))
    with pytest.raises(ValueError):
        training.split_dataset(x, y.iloc[::-1])


def test_preprocessing_fits_train_only_no_target_leakage(data):
    x = normalize(data)
    x.loc[0, "head_yaw"] = np.nan
    pipeline = training.make_pipeline(FEATURES, "logistic")
    pipeline.fit(x.iloc[:100], labels(data).iloc[:100])
    imputer = pipeline.named_steps["preprocess"].named_transformers_["numeric"].named_steps["impute"]
    numeric = [c for c in FEATURES if c not in ("head_pose", "gaze_direction")]
    assert imputer.statistics_[numeric.index("head_yaw")] == pytest.approx(x.head_yaw.iloc[:100].median())
    before = imputer.statistics_.copy()
    heldout = x.iloc[100:].copy()
    heldout["head_yaw"] = 1e10
    heldout["head_pose"] = "down"  # unseen but legal category
    pipeline.predict_proba(heldout)
    np.testing.assert_array_equal(imputer.statistics_, before)
    assert "label" not in pipeline.feature_names_in_
    with pytest.raises(ValueError):
        training.make_pipeline([*FEATURES, "label"], "dummy")


def test_estimators_reproducible(data):
    x, y = normalize(data), labels(data)
    for name in ["dummy", "logistic", "random_forest", "hist_gradient_boosting"]:
        a, b = training.make_pipeline(VARIANTS["C_presence_head"], name), training.make_pipeline(VARIANTS["C_presence_head"], name)
        from threadpoolctl import threadpool_limits
        with threadpool_limits(limits=1):
            a.fit(x, y)
            b.fit(x, y)
            np.testing.assert_array_equal(a.predict_proba(x), b.predict_proba(x))


@pytest.fixture
def package(tmp_path, data, monkeypatch):
    original = training.make_pipeline
    def fast(*args, **kwargs):
        pipeline = original(*args, **kwargs)
        estimator = pipeline.named_steps["classifier"]
        if hasattr(estimator, "n_estimators"):
            estimator.set_params(n_estimators=8)
        if hasattr(estimator, "max_leaf_nodes") and "max_iter" in estimator.get_params():
            estimator.set_params(max_iter=8)
        return pipeline
    monkeypatch.setattr(training, "make_pipeline", fast)
    output = tmp_path / "package"
    training.run_experiment(data, {"csv_sha256": "synthetic", "version": 3}, output)
    return output


def test_package_roundtrip_schema_probabilities_and_frozen_test(package, data):
    manifest = inspect_package(package)
    assert not manifest["p2_compatible"] and not manifest["validated_for_attention"]
    predictor = TabularPredictor(package, trusted_local=True)
    assert predictor.pipeline is not None, predictor.reason
    x = normalize(data, manifest["features"]).iloc[:3]
    result = predictor.predict(x, schema_id=SCHEMA_ID)
    assert all(r["status"] == "OK" for r in result)
    assert all(r["p_dataset_attentive"] + r["p_dataset_inattentive"] == pytest.approx(1) for r in result)
    assert predictor.predict(x)[0]["status"] == "INCOMPATIBLE_INPUT"
    assert predictor.predict(x.drop(columns=x.columns[0]), schema_id=SCHEMA_ID)[0]["label"] is None
    assert predictor.predict(x.assign(label=0), schema_id=SCHEMA_ID)[0]["status"] == "INCOMPATIBLE_INPUT"
    report = json.loads((package / "metrics-exploratory.json").read_text())
    assert report["selected"]["test_used_for_selection"] is False
    split = json.loads((package / "split.json").read_text())["row_ids_zero_based"]
    assert report["selected_test_exploratory"]["n"] == len(split["test"])
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):
        expected = training.metrics(labels(data).loc[split["test"]], predictor.pipeline.predict_proba(normalize(data).loc[split["test"], manifest["features"]]))
    assert expected == report["selected_test_exploratory"]


def test_untrusted_missing_and_corrupt_packages_never_load(package, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("joblib.load must not run")
    monkeypatch.setattr("audience_analysis.ai.tabular.predictor.joblib.load", forbidden)
    assert TabularPredictor(package).predict([{}])[0]["status"] == "MODEL_UNAVAILABLE"
    assert TabularPredictor(package / "missing", trusted_local=True).predict([{}])[0]["p_dataset_attentive"] is None
    with (package / "selected.joblib").open("ab") as stream:
        stream.write(b"corruption")
    assert TabularPredictor(package, trusted_local=True).pipeline is None


def test_p2_adapter_preserves_context_and_blocks_incompatible_values(tmp_path):
    predictor = TabularPredictor(tmp_path / "absent")
    row = {"source_id": "S1", "run_id": "run1", "frame_index": 4, "timestamp_ms": 120, "capture_epoch": 0,
           "track_id": 3, "association_status": "matched", "face_detected": True, "yaw": 30, "left_iris_x": .5}
    result = predictor.predict_p2(row)
    assert result["status"] == "INCOMPATIBLE_INPUT" and result["context"]["track_id"] == 3
    assert result["p_dataset_attentive"] is None
    assert predictor.predict_p2(dict(row, face_detected=False))["status"] == "NO_FACE"
    assert predictor.predict_p2(dict(row, measurement={"frame_index": 5, "timestamp_ms": 120}))["status"] == "INCOMPATIBLE_INPUT"
    assert predictor.predict_p2({"face_detected": True})["status"] == "INCOMPATIBLE_INPUT"


def test_import_has_no_training_or_model_loading_side_effects(monkeypatch):
    import importlib
    import audience_analysis.ai.tabular as module
    monkeypatch.setattr(__import__("joblib"), "load", lambda *a, **k: pytest.fail("loaded at import"))
    importlib.reload(module)
