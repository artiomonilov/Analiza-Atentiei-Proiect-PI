"""Synthetic software tests; never experimental DAiSEE performance evidence."""
import json
from pathlib import Path

import numpy as np
import pytest

pd = pytest.importorskip("pandas")
pytest.importorskip("sklearn")

from audience_analysis.ai.feature_engagement import training
from audience_analysis.ai.feature_engagement.predictor import FeatureEngagementPredictor, EngagementResultGate, inspect_package
from audience_analysis.ai.tabular.dataset import write_json, sha256
from audience_analysis.engine.engagement_features import FEATURES, SCHEMA_VERSION, FeatureWindow


@pytest.fixture
def feature_data(tmp_path):
    rng = np.random.default_rng(15)
    rows, clips = [], []
    for si,s in enumerate(["train","validation","test"]):
        for i in range(48):
            label = i%4; clip = f"{si+1}{i:05d}"; person = f"{si+1}P{i//8}"
            features = {c: float(rng.normal(label, .7)) for c in FEATURES}
            for c in FEATURES:
                if c.endswith("coverage"): features[c] = .9
            if i%5 == 0: features["left_iris_x_mean"] = np.nan
            rows.append({**features, "clip_id":clip, "participant_id":person,"split":s,"engagement":label,
                         "feature_schema_version":SCHEMA_VERSION,"preprocessing_version":"synthetic-pp",
                         "status":"OK","data_kind":"synthetic_software_test","video_sha256": f"hash-{clip}"})
            clips.append({"clip_id":clip,"participant_id":person,"split":s,"labels":{"engagement":label}})
    csv = tmp_path / "features.csv"; pd.DataFrame(rows).to_csv(csv,index=False)
    manifest = tmp_path / "dataset-manifest.json"; write_json(manifest,{"source":{"synthetic":True},"clips":clips})
    extraction = tmp_path / "extraction.json"; write_json(extraction,{"preprocessing_version":"synthetic-pp", "manifest_sha256":sha256(manifest),"native_versions":{}})
    return csv,extraction,manifest


@pytest.fixture
def package(tmp_path, feature_data, monkeypatch):
    original = training.make_pipeline
    def fast(model,seed=42):
        p = original(model,seed)
        if model == "random_forest": p.set_params(classifier__n_estimators=8)
        if model == "hist_gradient_boosting": p.set_params(classifier__max_iter=8)
        return p
    monkeypatch.setattr(training,"make_pipeline",fast)
    output = tmp_path / "package"
    training.train(*feature_data,output,software_test=True)
    return output


def test_feature_ids_labels_splits_and_versions_are_not_predictors(feature_data):
    data = training.load_features(feature_data[0])
    assert len(data) == 144
    assert not {"participant_id","clip_id","engagement","split"} & set(FEATURES)
    for column,value in [("participant_id","same_person"),("feature_schema_version","wrong"),("video_sha256","same_hash"),("engagement",4)]:
        modified = data.copy(); modified[column] = value
        modified.to_csv(feature_data[0],index=False)
        with pytest.raises(ValueError): training.load_features(feature_data[0])
    # DataFrame source retained independently of the mutated CSV.
    data.to_csv(feature_data[0],index=False)


def test_multiclass_metrics_ordinal_errors_and_probabilities():
    y = [0,1,2,3]; p = np.eye(4)[[0,2,1,3]]*.9+.025
    m = training.metrics(y,p)
    assert m["accuracy"] == .5 and m["ordinal_mae"] == .5
    assert m["confusion_matrix"][1][2] == 1 and m["per_class"]["3"]["recall"] == 1
    assert m["multiclass_brier_sum"] > 0


def test_synthetic_data_cannot_become_real_by_renaming_a_flag(feature_data,tmp_path):
    data=pd.read_csv(feature_data[0],dtype={"clip_id":str,"participant_id":str})
    data["data_kind"]="real_daisee";data.to_csv(feature_data[0],index=False)
    with pytest.raises(ValueError,match="provenance required"):
        training.train(*feature_data,tmp_path/'not-a-real-model')


def test_pipeline_imputation_and_reproducibility(feature_data):
    data = training.load_features(feature_data[0]); train = data[data.split == "train"]
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):
        a,b = training.make_pipeline("logistic"),training.make_pipeline("logistic")
        for p in [a,b]: p.fit(train.loc[:,list(FEATURES)],train.engagement)
        np.testing.assert_array_equal(a.predict_proba(train.loc[:,list(FEATURES)]),b.predict_proba(train.loc[:,list(FEATURES)]))
        statistics = a.named_steps["impute"].statistics_.copy()
        a.predict_proba(data[data.split == "test"].loc[:,list(FEATURES)])
        np.testing.assert_array_equal(statistics,a.named_steps["impute"].statistics_)


def test_package_predictor_trust_schema_coverage_and_live_gate(package, feature_data):
    m = inspect_package(package)
    assert not m["real_training"] and not m["live_enabled"]
    assert FeatureEngagementPredictor(package,trusted_local=True).pipeline is None
    assert FeatureEngagementPredictor(package,allow_software_test=True).pipeline is None
    p = FeatureEngagementPredictor(package,trusted_local=True,allow_software_test=True)
    assert p.pipeline is not None,p.reason
    row = training.load_features(feature_data[0]).iloc[0]
    values = {c:None if pd.isna(row[c]) else float(row[c]) for c in FEATURES}
    w = FeatureWindow("S1","R1",1,0,"W0",0,10000,"synthetic-pp",values,"OK",10)
    result = p.predict(w)
    assert result["is_software_test"] and result["training_data_kind"]=="software_fixture_or_unavailable"
    assert result["status"] == "OK" and set(result["class_probabilities_daisee"]) == {"0","1","2","3"}
    assert sum(result["class_probabilities_daisee"].values()) == pytest.approx(1)
    assert p.predict(w,live=True)["status"] == "LIVE_DISABLED"
    assert p.predict(FeatureWindow(**{**w.to_dict(),"preprocessing_version":"wrong"}))["status"] == "INCOMPATIBLE_INPUT"
    assert p.predict(FeatureWindow(**{**w.to_dict(),"status":"INSUFFICIENT_DATA"}))["levels"] is None
    unavailable = {c: v if c.endswith("coverage") else None for c,v in w.features.items()}
    assert p.predict(FeatureWindow(**{**w.to_dict(),"features":unavailable}))["status"] == "INSUFFICIENT_DATA"
    selected_missing = {**w.features, **{c:None for c in m["features"] if not c.endswith("coverage")}}
    assert p.predict(FeatureWindow(**{**w.to_dict(),"features":selected_missing}))["status"] == "INSUFFICIENT_DATA"
    report = json.loads((package / "evaluation.json").read_text())
    assert report["scope"] == "synthetic_software_test_only" and not report["selection"]["test_used"]
    (package / "model.joblib").write_bytes(b"corrupt")
    assert FeatureEngagementPredictor(package,trusted_local=True,allow_software_test=True).pipeline is None


def test_stop_restart_track_epoch_and_duplicate_results():
    gate = EngagementResultGate(); gate.activate("S1","R1",1)
    result = {"source_id":"S1","run_id":"R1","track_id":1,"capture_epoch":0,"end_ms":10000}
    assert gate.accept(result) and not gate.accept(result)
    gate.invalidate("S1"); assert not gate.accept({**result,"end_ms":20000})
    gate.activate("S1","R2",1)
    assert not gate.accept(result)
    assert not gate.accept({**result,"run_id":"R2","track_id":2})
    assert not gate.accept({**result,"run_id":"R2","capture_epoch":1})
    assert gate.accept({**result,"run_id":"R2"})


def test_window_csv_export_keeps_absent_predictions_blank(tmp_path):
    import csv
    from audience_analysis.engine.engagement_export import export_predictions
    path=tmp_path/'engagement.csv'
    export_predictions(path,[{"source_id":"S1","run_id":"R1","status":"MODEL_UNAVAILABLE","levels":None,
                              "class_probabilities_daisee":None,"start_ms":0,"end_ms":10000}])
    row=list(csv.DictReader(path.open()))[0]
    assert row["engagement_level"]=="" and row["p_daisee_0"]=="" and row["validated_for_attention"]=="False"
