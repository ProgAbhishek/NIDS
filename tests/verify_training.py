"""Check the training split, model selection and saved estimator without test.csv."""
import json
import sys
from pathlib import Path

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.preprocess import AUDIT, load_training
from scripts.train import FOLDS, OPTIONS, THRESHOLD, grouped_folds


def main():
    report = json.loads((ROOT / "docs/project_report/training.json").read_text())
    inputs = load_training().drop(columns=AUDIT)
    assert list(inputs) == report["features"]
    assert report["training_rows"] == len(inputs)
    assert report["threshold"] == THRESHOLD

    # Independently check membership with a different grouping mechanism.
    from pandas import MultiIndex
    keys = MultiIndex.from_frame(inputs)
    visits = np.zeros(len(inputs), dtype=int)
    for i, (fit, valid) in enumerate(grouped_folds(inputs)):
        assert len(valid) == report["validation_rows"][i]
        assert len(fit) + len(valid) == len(inputs)
        assert not keys[valid].isin(keys[fit]).any()
        visits[valid] += 1
    assert (visits == 1).all()

    candidates = report["candidates"]
    assert [(c["kind"], c["settings"]) for c in candidates] == [
        (kind, params) for kind, options in OPTIONS.items() for params in options
    ]
    for candidate in candidates:
        assert len(candidate["folds"]) == FOLDS
        scores = [fold["f1"] for fold in candidate["folds"]]
        np.testing.assert_allclose(candidate["mean_f1"], np.mean(scores))
        assert all(0 <= number <= 1 for number in candidate["pooled"].values())

    best = max(candidates, key=lambda c: c["mean_f1"])
    assert best["kind"] == report["selected"]
    model = joblib.load(ROOT / "models/nids_model.joblib")
    assert list(model.feature_names_in_) == list(inputs)
    assert model.named_steps["classifier"].get_params() == report["parameters"]
    assert best["settings"].items() <= report["parameters"].items()
    assert list(model.classes_) == [0, 1]

    # A synthetic unknown state tests encoding without accessing the test partition.
    sample = inputs.sample(20, random_state=42).copy()
    sample.loc[sample.index[0], "state"] = "UNKNOWN"
    probabilities = model.predict_proba(sample)
    assert probabilities.shape == (20, 2)
    assert np.isfinite(probabilities).all()
    np.testing.assert_allclose(probabilities.sum(axis=1), 1)
    print("Phase 5 checks passed")


if __name__ == "__main__":
    main()
