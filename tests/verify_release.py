"""Check the exported ZIP as a standalone user would, without importing project code."""
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4
from zipfile import ZipFile

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, roc_auc_score, average_precision_score

ROOT = Path(__file__).resolve().parents[1]


def main(folder):
    with ZipFile(ROOT / "dist/NIDS-v1.zip") as archive:
        assert archive.testzip() is None
        archive.extractall(folder)
    schema = json.loads((folder / "schema.json").read_text())
    report = json.loads((folder / "evaluation.json").read_text())
    # Preserve score ties exactly when reading the exported decimals.
    expected = pd.read_csv(ROOT / "data/processed/test_predictions.csv", float_precision="round_trip")
    raw = pd.read_csv(ROOT / "data/raw/test.csv")
    assert raw.id.equals(expected.id) and raw.label.equals(expected.label)
    assert report["model_sha256"] == schema["model_sha256"]
    for key, rows in [("full", expected), ("unseen", expected[~expected.seen])]:
        stats = report[key]
        matrix = confusion_matrix(rows.label, rows.alert).ravel()
        assert matrix.tolist() == [stats[k] for k in ["tn", "fp", "fn", "tp"]]
        assert stats["rows"] == len(rows)
        np.testing.assert_allclose(roc_auc_score(rows.label, rows.score), stats["roc_auc"])
        np.testing.assert_allclose(average_precision_score(rows.label, rows.score), stats["average_precision"])
        families = pd.read_csv(folder / "family_recall.csv")
        subset = "Full test" if key == "full" else "Unseen inputs"
        family = families[families.subset == subset]
        assert len(family) == 9 and family.missed.sum() == stats["fn"]
        assert family.detected.sum() == stats["tp"]

    def run(*args):
        return subprocess.run([sys.executable, "predict.py", *args], cwd=folder,
                              capture_output=True, text=True)

    # Reverse column order and use all test flows to check the packaged CSV interface.
    raw[schema["features"][::-1]].to_csv(folder / "flows.csv", index=False)
    result = run("flows.csv", "--output", "scores.csv")
    assert result.returncode == 0, result.stderr
    actual = pd.read_csv(folder / "scores.csv", float_precision="round_trip")
    np.testing.assert_allclose(actual.attack_score, expected.score, atol=1e-12, rtol=0)
    assert np.array_equal(actual.prediction == "Attack", expected.alert)
    assert np.array_equal(actual.unknown_category, raw.state.isin(["ACC", "CLO"]))
    print("All", len(actual), "packaged scores match the evaluation")
    sample = run("example.csv")
    assert sample.returncode == 0, sample.stderr
    print(sample.stdout)
    example = pd.read_csv(folder / "example.csv")
    for bad in [example.drop(columns="dur"), example.assign(dur=-1), example.assign(spkts=1.5)]:
        bad.to_csv(folder / "bad.csv", index=False)
        assert run("bad.csv").returncode == 2
    print("Phase 6 and 7 checks passed")


if __name__ == "__main__":
    folder = ROOT / "dist" / f"check-{uuid4().hex}"
    folder.mkdir()
    try:
        main(folder)
    finally:
        for file in folder.iterdir():
            if file.is_file():
                file.unlink()
        folder.rmdir()
