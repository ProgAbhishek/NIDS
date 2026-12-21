"""Compare classifiers using only train.csv. Run with python scripts/train.py."""
import json
import warnings

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline

if __package__:
    from .preprocess import AUDIT, CATS, ROOT, load_training, make_transformers
else:
    from preprocess import AUDIT, CATS, ROOT, load_training, make_transformers

SEED = 42
FOLDS = 3
THRESHOLD = 0.5
# Small search so the experiment can run on a laptop.
OPTIONS = {"linear": [{"C": 0.1}, {"C": 1.0}],
           "tree": [{"min_samples_leaf": 2}, {"min_samples_leaf": 8}]}


def build(kind, numeric, settings):
    """Bundle the encoder and classifier so new flows use the same rules."""
    if kind == "linear":
        classifier = LogisticRegression(
            solver="liblinear", max_iter=1000, class_weight="balanced",
            random_state=SEED, **settings
        )
    else:
        classifier = RandomForestClassifier(
            n_estimators=50, n_jobs=1, class_weight="balanced",
            random_state=SEED, **settings
        )
    return Pipeline([("prepare", make_transformers(numeric)[kind]),
                     ("classifier", classifier)])


def grouped_folds(inputs):
    # Repeated measurements should never occur on both sides of a fold.
    groups = inputs.groupby(list(inputs.columns), sort=False, dropna=False).ngroup()
    splitter = GroupKFold(n_splits=FOLDS)
    return list(splitter.split(inputs, groups=groups))


def measure(actual, scores):
    predicted = scores >= THRESHOLD
    return {
        "accuracy": float(accuracy_score(actual, predicted)),
        "precision": float(precision_score(actual, predicted, zero_division=0)),
        "recall": float(recall_score(actual, predicted, zero_division=0)),
        "f1": float(f1_score(actual, predicted, zero_division=0)),
    }


def compare(inputs, labels, numeric, folds):
    results = []
    for kind, options in OPTIONS.items():
        for settings in options:
            # Every row receives one prediction from a model that never saw its group.
            scores = np.full(len(labels), np.nan)
            fold_scores = []
            for number, (train, valid) in enumerate(folds, 1):
                print(kind, settings, "fold", number, flush=True)
                model = build(kind, numeric, settings)
                model.fit(inputs.iloc[train], labels.iloc[train])
                scores[valid] = model.predict_proba(inputs.iloc[valid])[:, 1]
                fold_scores.append(measure(labels.iloc[valid], scores[valid]))
            assert np.isfinite(scores).all()
            result = dict(kind=kind, settings=settings, folds=fold_scores,
                          mean_f1=float(np.mean([row["f1"] for row in fold_scores])),
                          pooled=measure(labels, scores))
            results.append(result)
            print(result["pooled"], flush=True)
    return results


def main():
    warnings.simplefilter("error", ConvergenceWarning)
    frame = load_training()
    inputs = frame.drop(columns=AUDIT)
    assert inputs.shape[1] == 42 and set(frame.label) == {0, 1}
    numeric = [field for field in inputs if field not in CATS]
    folds = grouped_folds(inputs)
    results = compare(inputs, frame.label, numeric, folds)
    best = max(results, key=lambda row: row["mean_f1"])
    print("Refitting", best["kind"], best["settings"], flush=True)

    # After choosing the settings, use all training rows for the saved pipeline.
    model = build(best["kind"], numeric, best["settings"])
    model.fit(inputs, frame.label)
    models = ROOT / "models"
    models.mkdir(exist_ok=True)
    joblib.dump(model, models / "nids_model.joblib", compress=2)

    report = dict(
        training_rows=len(inputs), features=list(inputs), threshold=THRESHOLD,
        sklearn=sklearn.__version__, seed=SEED, selection="Highest mean grouped fold F1",
        validation_rows=[len(valid) for _, valid in folds], candidates=results,
        selected=best["kind"], parameters=model.named_steps["classifier"].get_params()
    )
    folder = ROOT / "docs/project_report"
    folder.mkdir(exist_ok=True, parents=True)
    (folder / "training.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
