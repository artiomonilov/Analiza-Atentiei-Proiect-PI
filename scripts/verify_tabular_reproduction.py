"""Verify a repeated experiment without treating machine latency as deterministic."""
import argparse
import json
from pathlib import Path

from audience_analysis.ai.tabular.dataset import write_json
from audience_analysis.ai.tabular.predictor import inspect_package


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("original")
    parser.add_argument("repeated")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    first, second = Path(args.original), Path(args.repeated)
    a, b = inspect_package(first), inspect_package(second)
    checks = {"source_csv": a["source"]["csv_sha256"] == b["source"]["csv_sha256"],
              "selected_candidate": a["selected_candidate"] == b["selected_candidate"],
              "schema": a["features"] == b["features"], "parameters": a["parameters"] == b["parameters"],
              "library_versions": a["libraries"] == b["libraries"],
              "all_serialized_models_bit_identical": all(a["hashes_sha256"][k] == b["hashes_sha256"].get(k)
                                                         for k in a["hashes_sha256"] if k.endswith(".joblib"))}
    for filename in ["split.json", "selection.json"]:
        checks[filename] = json.loads((first / filename).read_text()) == json.loads((second / filename).read_text())
    reports = [json.loads((p / "metrics-exploratory.json").read_text()) for p in [first, second]]
    checks["selected_test_metrics"] = reports[0]["selected_test_exploratory"] == reports[1]["selected_test_exploratory"]
    checks["all_validation_and_test_metrics"] = all(
        reports[0]["comparison"][name][part] == reports[1]["comparison"][name][part]
        for name in reports[0]["comparison"] for part in ["validation", "test_exploratory"])
    write_json(args.out, {"identical": all(checks.values()), "checks": checks,
                          "excluded": ["fit_seconds", "latency (machine load dependent)"]})
    print(json.dumps(checks, indent=2))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
