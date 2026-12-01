"""Offline audit/train/evaluate/inspect/predict commands; inputs always explicit."""
import argparse
import json
from pathlib import Path

import pandas as pd

from .dataset import audit_dataset, audit_measurements, clean_dataset, read_dataset, write_json
from .predictor import TabularPredictor, inspect_package
from .schema import SCHEMA_ID


def main(argv=None):
    parser = argparse.ArgumentParser(description="Mendeley V3 dataset-label classifier, not cognitive attention measurement")
    commands = parser.add_subparsers(dest="command", required=True)
    audit = commands.add_parser("audit")
    audit.add_argument("dataset")
    audit.add_argument("--out", required=True)
    audit.add_argument("--measurements")
    train = commands.add_parser("train")
    train.add_argument("dataset")
    train.add_argument("--out", required=True)
    train.add_argument("--seed", type=int, default=42)
    inspect = commands.add_parser("inspect")
    inspect.add_argument("package")
    evaluate = commands.add_parser("evaluate")
    evaluate.add_argument("package")
    evaluate.add_argument("dataset")
    evaluate.add_argument("--trusted-local", action="store_true")
    evaluate.add_argument("--out", required=True)
    predict = commands.add_parser("predict")
    predict.add_argument("package")
    predict.add_argument("csv")
    predict.add_argument("--trusted-local", action="store_true")
    predict.add_argument("--input-kind", choices=["mendeley-v3", "p2-measurements"], required=True)
    predict.add_argument("--row", type=int)
    predict.add_argument("--limit", type=int)
    predict.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "audit":
            frame, source = read_dataset(args.dataset)
            result = audit_dataset(frame, source)
            if args.measurements:
                result["application_export"] = audit_measurements(args.measurements)
            write_json(args.out, result)
            print(json.dumps({k: result[k] for k in ("rows", "columns_count", "class_counts", "cleaning")}, indent=2))
        elif args.command == "train":
            from .training import run_experiment
            frame, source = read_dataset(args.dataset)
            result = run_experiment(frame, source, args.out, seed=args.seed)
            print(json.dumps({"selected": result["selected"]["selected_candidate"], "test": result["selected_test_exploratory"]}, indent=2))
        elif args.command == "inspect":
            manifest = inspect_package(args.package)
            print(json.dumps({k: manifest[k] for k in ("model_version", "selected_candidate", "features", "p2_compatible", "validated_for_attention", "libraries")}, indent=2))
        elif args.command == "evaluate":
            from .training import metrics
            predictor = TabularPredictor(args.package, trusted_local=args.trusted_local)
            if predictor.pipeline is None:
                raise ValueError(f"MODEL_UNAVAILABLE: {predictor.reason}")
            frame, source = read_dataset(args.dataset)
            if source["csv_sha256"] != predictor.manifest["source"]["csv_sha256"]:
                raise ValueError("This command replays frozen exploratory test only; external independent evaluation needs a separate participant protocol")
            x, y, _, _ = clean_dataset(frame)
            split = json.loads((Path(args.package) / "split.json").read_text())["row_ids_zero_based"]
            rows = split["test"]
            columns = predictor.manifest["features"]
            from threadpoolctl import threadpool_limits
            with threadpool_limits(limits=1):
                result = metrics(y.loc[rows], predictor.pipeline.predict_proba(x.loc[rows, columns]))
            write_json(args.out, {"scope": "frozen_exploratory_test_replay", "metrics": result})
            print(json.dumps(result, indent=2))
        elif args.command == "predict":
            frame = pd.read_csv(args.csv, keep_default_na=False)
            if args.row is not None:
                if args.row < 0 or args.row >= len(frame):
                    raise ValueError("Row outside CSV")
                frame = frame.iloc[[args.row]]
            if args.limit is not None:
                if args.limit < 1:
                    raise ValueError("Limit must be positive")
                frame = frame.head(args.limit)
            predictor = TabularPredictor(args.package, trusted_local=args.trusted_local)
            if args.input_kind == "p2-measurements":
                outputs = [predictor.predict_p2(row) for row in frame.to_dict("records")]
            elif predictor.manifest is None:
                outputs = predictor.predict(frame, schema_id=SCHEMA_ID)
            else:
                # Select ONLY existing required columns; missing ones remain absent and fail validation.
                allowed = set(predictor.manifest["features"])
                outputs = predictor.predict(frame.loc[:, [c for c in frame if c in allowed]], schema_id=SCHEMA_ID)
            write_json(args.out, {"input_kind": args.input_kind, "predictions": [dict(row_index=int(i), **o) for i, o in zip(frame.index, outputs)]})
            print(json.dumps({"rows": len(outputs), "statuses": sorted({o["status"] for o in outputs})}))
        return 0
    except (OSError, ValueError, KeyError, TypeError, ImportError) as error:
        parser.exit(2, f"tabular: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
