"""Export only aggregate benchmark counts for the frontend threshold chart."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

root = Path(__file__).resolve().parents[1]
report = json.loads((root / "docs/project_report/evaluation.json").read_text())
rows = pd.read_csv(root / "data/processed/test_predictions.csv", float_precision="round_trip")
output = {"hash": report["model_sha256"]}
for key, data in [("full", rows), ("unseen", rows[~rows.seen])]:
    points = []
    # Scores equal to the threshold count as alerts, just like the API.
    for step in range(101):
        alerts = data.score >= step / 100
        tp = int((alerts & data.label.eq(1)).sum())
        fp = int(alerts.sum()) - tp
        points.append([tp, fp])
    assert points[50] == [report[key]["tp"], report[key]["fp"]]
    output[key] = points
    print(key, points[::10])
path = root / "frontend/src/benchmark.json"
path.write_text(json.dumps(output) + "\n")
