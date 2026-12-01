"""Refit only the frozen selected model on its original train IDs, never retune."""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
from threadpoolctl import threadpool_limits

from audience_analysis.ai.feature_engagement.predictor import FeatureEngagementPredictor
from audience_analysis.ai.feature_engagement.training import load_features, make_pipeline
from audience_analysis.ai.tabular.dataset import sha256, write_json


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("package"); parser.add_argument("features")
    parser.add_argument("--trusted-local", action="store_true"); parser.add_argument("--out", required=True)
    args = parser.parse_args()
    if not args.trusted_local: parser.error("Only locally generated trusted joblib packages may be loaded")
    original = FeatureEngagementPredictor(args.package, trusted_local=True)
    if original.pipeline is None: parser.error(str(original.reason))
    m = original.manifest
    if sha256(args.features) != m["feature_csv_sha256"]: parser.error("Frozen input changed")
    data = load_features(args.features).set_index("clip_id")
    train, test = data.loc[m["train_clip_ids"]], data.loc[m["test_clip_ids"]]
    model = m["selected"].split("__",1)[1]
    repeated = make_pipeline(model,m["seed"])
    if repeated.named_steps["classifier"].get_params() != m["parameters"][m["selected"]]:
        parser.error("Factory parameters changed; not an exact replay")
    with threadpool_limits(limits=1):
        repeated.fit(train.loc[:,m["features"]],train.engagement)
        expected = original.pipeline.predict_proba(test.loc[:,m["features"]])
        actual = repeated.predict_proba(test.loc[:,m["features"]])
    output = Path(args.out); output.parent.mkdir(parents=True,exist_ok=True)
    weights = output.parent / "reproduced-selected.joblib"
    joblib.dump(repeated,weights,compress=3)
    result = {"scope":"selected_model_train_only_refit_not_new_model_selection", "seed":m["seed"],
              "selected":m["selected"], "feature_csv_sha256":m["feature_csv_sha256"],
              "probabilities_bit_identical": bool(np.array_equal(expected,actual)),
              "model_bytes_identical": sha256(weights)==m["hashes_sha256"]["model.joblib"],
              "original_model_sha256":m["hashes_sha256"]["model.joblib"],"repeated_model_sha256":sha256(weights)}
    write_json(output,result); print(json.dumps(result,indent=2))
    return 0 if result["probabilities_bit_identical"] else 1


if __name__=="__main__": raise SystemExit(main())
