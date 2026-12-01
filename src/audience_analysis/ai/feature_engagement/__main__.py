import argparse
import json
from pathlib import Path

from .predictor import inspect_package, FeatureEngagementPredictor
from .training import train, load_features, metrics
from ..tabular.dataset import write_json, sha256


def main():
    parser = argparse.ArgumentParser(description="DAiSEE engagement ML on P2 features; offline only")
    sub = parser.add_subparsers(dest="command", required=True)
    t = sub.add_parser("train")
    for name in ["features", "extraction", "manifest"]: t.add_argument(name)
    t.add_argument("--out", required=True); t.add_argument("--seed", type=int, default=42)
    i = sub.add_parser("inspect"); i.add_argument("package")
    w = sub.add_parser("predict-window"); w.add_argument("package"); w.add_argument("window")
    w.add_argument("--trusted-local",action="store_true"); w.add_argument("--out",required=True)
    for command in ["predict", "evaluate"]:
        p = sub.add_parser(command); p.add_argument("package"); p.add_argument("features")
        p.add_argument("--trusted-local", action="store_true"); p.add_argument("--out", required=True)
        if command == "predict": p.add_argument("--clip-id", required=True)
    args = parser.parse_args()
    if args.command == "train":
        result = train(args.features, args.extraction, args.manifest, args.out, seed=args.seed)
        print(json.dumps({"selected": result["selection"], "test": result["selected_test"]}, indent=2))
    elif args.command == "inspect":
        m = inspect_package(args.package)
        print(json.dumps({k:m[k] for k in ["model_version","selected","features","preprocessing_version","real_training","independent_participant_evaluation","live_enabled"]}, indent=2))
    elif args.command == "predict-window":
        from ...engine.engagement_features import FeatureWindow
        predictor = FeatureEngagementPredictor(args.package,trusted_local=args.trusted_local)
        window = FeatureWindow(**json.loads(Path(args.window).read_text(encoding="utf-8")))
        report = predictor.predict(window)
        write_json(args.out,report)
        print(json.dumps(report,indent=2))
    else:
        predictor = FeatureEngagementPredictor(args.package, trusted_local=args.trusted_local)
        if predictor.pipeline is None: parser.error("MODEL_UNAVAILABLE: "+str(predictor.reason))
        data = load_features(args.features)
        if set(data.preprocessing_version) != {predictor.manifest["preprocessing_version"]}: parser.error("Preprocessing mismatch")
        if args.command == "evaluate":
            if sha256(args.features) != predictor.manifest["feature_csv_sha256"]: parser.error("Frozen evaluation requires original feature CSV")
            test = data.set_index("clip_id").loc[predictor.manifest["test_clip_ids"]]
            from threadpoolctl import threadpool_limits
            with threadpool_limits(limits=1):
                report = metrics(test.engagement, predictor.pipeline.predict_proba(test.loc[:,predictor.manifest["features"]]))
            write_json(args.out, {"scope":"frozen_official_test_replay", "metrics":report})
        else:
            selected = data[data.clip_id == args.clip_id]
            if len(selected) != 1: parser.error("Unknown/nonunique clip ID")
            row = selected.iloc[0]
            if row.status not in {"OK","NO_FACE","TRACK_CHANGED","INSUFFICIENT_DATA"}: parser.error("Clip extraction unavailable")
            from ...engine.engagement_features import FeatureWindow, FEATURES
            import pandas as pd
            window = FeatureWindow("C"+row.clip_id,"R"+row.clip_id,None if pd.isna(row.track_id) else int(row.track_id),
                         0,"W0",0,10000,row.preprocessing_version,
                         {c:None if pd.isna(row[c]) else float(row[c]) for c in FEATURES}, row.status,int(row.sample_count))
            report = predictor.predict(window)
            write_json(args.out, report)
        print(json.dumps(report, indent=2))


if __name__ == "__main__": main()
