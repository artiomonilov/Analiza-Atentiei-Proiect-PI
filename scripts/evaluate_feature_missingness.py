"""Post-selection sensor-dropout stress test, distinct from natural missing-data validation."""
import argparse
import json

import numpy as np
from threadpoolctl import threadpool_limits

from audience_analysis.ai.feature_engagement.predictor import FeatureEngagementPredictor
from audience_analysis.ai.feature_engagement.training import load_features,metrics
from audience_analysis.ai.tabular.dataset import sha256,write_json
from audience_analysis.engine.engagement_features import FEATURES


def main():
    parser=argparse.ArgumentParser();parser.add_argument("package");parser.add_argument("features")
    parser.add_argument("--trusted-local",action="store_true");parser.add_argument("--out",required=True);args=parser.parse_args()
    if not args.trusted_local:parser.error("Only trusted locally generated packages")
    predictor=FeatureEngagementPredictor(args.package,trusted_local=True)
    if predictor.pipeline is None:parser.error(str(predictor.reason))
    m=predictor.manifest
    if sha256(args.features)!=m["feature_csv_sha256"]:parser.error("Frozen feature CSV changed")
    test=load_features(args.features).set_index("clip_id").loc[m["test_clip_ids"]]
    result={"scope":"synthetic_sensor_dropout_on_frozen_real_test_not_natural_missingness_validation",
            "model_version":m["model_version"],"model_selection_changed":False,"scenarios":{}}
    for scenario,prefixes in {"left_eye_removed":("left_ear","left_iris"),
                              "both_iris_removed":("left_iris","right_iris"),
                              "both_eyes_removed":("left_ear","right_ear","left_iris","right_iris")}.items():
        x=test.loc[:,list(FEATURES)].copy()
        for c in FEATURES:
            if c.startswith(prefixes):x[c]=0. if c.endswith("coverage") else np.nan
        measurements=[c for c in m["features"] if not c.endswith("coverage")]
        available=x.loc[:,measurements].notna().any(axis=1)
        with threadpool_limits(limits=1):
            q=metrics(test.engagement.loc[available],predictor.pipeline.predict_proba(x.loc[available,m["features"]])) if available.any() else None
        result["scenarios"][scenario]={"n":len(test),"abstained_all_selected_measurements_absent":int((~available).sum()),"metrics_answered_subset":q}
    write_json(args.out,result);print(json.dumps(result,indent=2))


if __name__=="__main__":main()
