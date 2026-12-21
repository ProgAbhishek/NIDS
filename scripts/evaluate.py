"""Evaluate the frozen pipeline. No fitting or threshold selection happens here."""
import hashlib
import json

import joblib
import matplotlib
import numpy as np
import pandas as pd
from sklearn import metrics

matplotlib.use("Agg")
import matplotlib.pyplot as plt

if __package__:
    from .preprocess import ROOT, load_data
else:
    from preprocess import ROOT, load_data

REPORT = ROOT / "docs/project_report"
CHARTS = ROOT / "docs/diagrams"
MODEL = ROOT / "models/nids_model.joblib"
COLORS = ["#006d70", "#b44422"]
NAMES = ["Full test", "Unseen inputs"]


def summarize(y, scores, threshold):
    alerts = scores >= threshold
    tn, fp, fn, tp = metrics.confusion_matrix(y, alerts, labels=[0, 1]).ravel().tolist()
    return dict(
        rows=len(y), tn=tn, fp=fp, fn=fn, tp=tp,
        accuracy=metrics.accuracy_score(y, alerts),
        precision=metrics.precision_score(y, alerts, zero_division=0),
        recall=metrics.recall_score(y, alerts),
        f1=metrics.f1_score(y, alerts),
        false_positive_rate=fp / (fp + tn),
        roc_auc=float(metrics.roc_auc_score(y, scores)),
        average_precision=float(metrics.average_precision_score(y, scores)),
    )


def save(fig, name):
    fig.savefig(CHARTS / name, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_results(groups, threshold):
    fig, axes = plt.subplots(1, 2, figsize=(9, 4), layout="constrained")
    curves, (roc, pr) = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for ax, color, name, (y, scores) in zip(axes, COLORS, NAMES, groups):
        matrix = metrics.confusion_matrix(y, scores >= threshold)
        display = metrics.ConfusionMatrixDisplay(matrix, display_labels=["Normal", "Attack"])
        display.plot(ax=ax, cmap="Blues", colorbar=False, values_format=",d")
        ax.set_title(f"{name}  /  {len(y):,} flows")
        fpr, tpr, _ = metrics.roc_curve(y, scores)
        precision, recall, _ = metrics.precision_recall_curve(y, scores)
        roc.plot(fpr, tpr, color=color, label=f"{name}  {metrics.auc(fpr, tpr):.3f}")
        ap = metrics.average_precision_score(y, scores)
        pr.step(recall, precision, where="post", color=color, label=f"{name}  {ap:.3f}")
        # A dot marks the operating point used in the confusion matrices.
        tn, fp, fn, tp = matrix.ravel()
        roc.scatter(fp/(fp+tn), tp/(tp+fn), color=color, zorder=4)
        pr.scatter(tp/(tp+fn), tp/(tp+fp), color=color, zorder=4)
    roc.plot([0, 1], [0, 1], "--", color="gray", linewidth=1)
    roc.set(title="ROC / area under the curve", xlabel="False positive rate", ylabel="Recall")
    pr.set(title="Precision-recall / average precision", xlabel="Recall", ylabel="Precision")
    for ax in (roc, pr):
        ax.legend(loc="lower right")
        ax.grid(alpha=.15)
    curves.suptitle(f"Random forest   /   Dots mark the {threshold:.2f} threshold")
    save(fig, "confusion_matrix.png")
    save(curves, "validation_curves.png")


def main():
    train, test, features, _ = load_data()
    config = json.loads((REPORT / "training.json").read_text())
    model = joblib.load(MODEL)
    forest = model.named_steps["classifier"]
    assert features == config["features"] == list(model.feature_names_in_)
    assert list(model.classes_) == [0, 1] and forest.get_params() == config["parameters"]
    threshold = config["threshold"]
    # Check row alignment before using the Phase 4 overlap flags.
    seen = np.load(ROOT / "data/processed/test_seen_inputs.npy")
    keys = pd.MultiIndex.from_frame(train[features])
    np.testing.assert_array_equal(seen, pd.MultiIndex.from_frame(test[features]).isin(keys))
    y = test.label.to_numpy()
    scores = model.predict_proba(test[features])[:, 1]
    groups = [(y, scores), (y[~seen], scores[~seen])]
    results = [summarize(labels, values, threshold) for labels, values in groups]
    report = dict(model_sha256=hashlib.sha256(MODEL.read_bytes()).hexdigest(),
                  threshold=threshold, full=results[0], unseen=results[1])
    (REPORT / "evaluation.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)

    # Keep individual scores local. Only aggregate results belong in the report.
    rows = test[["id", "attack_cat", "label"]].copy()
    rows["seen"] = seen
    rows["score"] = scores
    rows["alert"] = (scores >= threshold).astype(int)
    rows.to_csv(ROOT / "data/processed/test_predictions.csv", index=False)
    families = []
    for name, subset in zip(NAMES, [rows, rows.loc[~seen]]):
        attacks = subset.loc[subset.label == 1]
        table = attacks.groupby("attack_cat").alert.agg(total="size", detected="sum")
        table["missed"] = table.total - table.detected
        table["recall"] = table.detected / table.total
        table["subset"] = name
        families.append(table.reset_index())
    family = pd.concat(families, ignore_index=True)
    family.to_csv(REPORT / "family_recall.csv", index=False)
    plot_results(groups, threshold)

    # The transformer puts categories first, so use its output names for the bars.
    names = model.named_steps["prepare"].get_feature_names_out()
    importance = pd.Series(forest.feature_importances_, index=[n.split("__", 1)[1] for n in names])
    importance = importance.sort_values(ascending=False)
    importance.rename_axis("feature").to_csv(REPORT / "feature_importance.csv", header=["importance"])
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 5), layout="constrained")
    pivot = family.pivot(index="attack_cat", columns="subset", values="recall")
    pivot[NAMES].sort_values(NAMES[0]).plot.barh(ax=left, color=COLORS, width=.8)
    left.set(xlim=(0, 1.02), ylabel="", xlabel="Fraction detected", title="Recall by attack family")
    left.legend(loc="lower center", bbox_to_anchor=(.5, -0.31), ncol=2)
    importance.head(10).sort_values().plot.barh(ax=right, color="#183552")
    right.set(title="Top ten forest features", xlabel="Share of impurity reduction")
    save(fig, "family_and_features.png")


if __name__ == "__main__":
    main()
