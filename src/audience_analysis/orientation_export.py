"""Sidecar experimental; nu schimbă CSV-ul geometric folosit de dashboard."""
from contextlib import ExitStack
import csv
import json
from .ai.visual_orientation import ALGORITHM_VERSION


class OrientationExport:
    def __init__(self, directory, parameters):
        from dataclasses import asdict
        self.directory, self.parameters = directory, asdict(parameters)
        self.stack = ExitStack()
        self.count = 0
        self.latest = None
        self.closed = False
        try:
            self.csv = self.stack.enter_context((directory / "visual_orientation.csv").open("x", newline="", encoding="utf-8"))
            self.jsonl = self.stack.enter_context((directory / "visual_orientation.jsonl").open("x", encoding="utf-8"))
            self.writer = None
        except BaseException:
            self.stack.close(); raise

    def write(self, result):
        data = result.to_dict()
        row = {key: value for key, value in data.items() if key not in {"reference", "parameters"}}
        row["parameters_json"] = json.dumps(data["parameters"], sort_keys=True, allow_nan=False)
        row["reference_json"] = json.dumps(data["reference"], sort_keys=True, allow_nan=False)
        if self.writer is None:
            self.writer = csv.DictWriter(self.csv, fieldnames=list(row))
            self.writer.writeheader()
        self.writer.writerow(row)
        self.jsonl.write(json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n")
        self.csv.flush(); self.jsonl.flush()
        self.latest = data; self.count += 1

    def close(self):
        if self.closed: return
        self.closed = True
        self.stack.close()
        payload = {"schema_version": 1, "kind": "experimental_visual_orientation", "validated_for_attention": False,
                   "stream_closed": True,
                   "algorithm_version": ALGORITHM_VERSION, "formula": "100 * (0.60 * head_alignment + 0.40 * eye_alignment)",
                   "geometric_receipt": "measurements.csv.experiment.json",
                   "parameters": self.parameters, "frames": self.count, "latest": self.latest,
                   "replay": "JSONL retains per-frame reference and parameters; geometry CSV retains calibration observations"}
        with (self.directory / "visual_orientation.json").open("x", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=False, allow_nan=False)
