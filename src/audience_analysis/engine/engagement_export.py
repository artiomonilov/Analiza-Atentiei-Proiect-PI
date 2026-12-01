"""Explicit window-result sidecar; never appends clip labels to frame measurements."""
import csv
from pathlib import Path

FIELDS = ("source_id", "run_id", "track_id", "capture_epoch", "window_id", "start_ms", "end_ms",
          "status", "engagement_level", "p_daisee_0", "p_daisee_1", "p_daisee_2", "p_daisee_3",
          "model_version", "feature_schema_version", "preprocessing_version", "face_coverage", "validated_for_attention")


def export_predictions(path, results):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS); writer.writeheader()
        for result in results:
            row = {k: result.get(k) for k in FIELDS}
            row["engagement_level"] = (result.get("levels") or {}).get("engagement")
            for i in range(4): row[f"p_daisee_{i}"] = (result.get("class_probabilities_daisee") or {}).get(str(i))
            row["validated_for_attention"] = False
            writer.writerow(row)
