"""Rebuild the exploration notebook, charts and tables from train.csv."""
import base64
import contextlib
import io
import json
from pathlib import Path

import matplotlib

# Save charts even when we run this script without a notebook window.
matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parents[1]
charts = ROOT / "docs/diagrams"
charts.mkdir(exist_ok=True, parents=True)
(ROOT / "notebooks").mkdir(exist_ok=True)
cells = []
scope = {"root": ROOT}


def note(text):
    cells.append(dict(cell_type="markdown", metadata={}, source=text))


def code(source, chart=None):
    """Run a lesson below and keep the printed results with its code."""
    # Share variables across cells, just as Jupyter does when we run them in order.
    log = io.StringIO()
    with contextlib.redirect_stdout(log):
        exec(source.replace("plt.show()", ""), scope)

    outputs = []
    if log.getvalue():
        outputs.append(dict(output_type="stream", name="stdout", text=log.getvalue()))
    if chart:
        image = charts / f"{chart}.png"
        scope["fig"].savefig(image, dpi=150, bbox_inches="tight")
        # Embed the chart so the notebook can display it without rerunning the cell.
        encoded = base64.b64encode(image.read_bytes()).decode()
        outputs.append(dict(output_type="display_data", metadata={}, data={"image/png": encoded}))

    number = 1 + sum(cell["cell_type"] == "code" for cell in cells)
    cells.append(dict(cell_type="code", source=source, metadata={},
                      outputs=outputs, execution_count=number))


note("""# What does a network flow look like?

When you download a timetable, your laptop sends a request and the server sends data back. A flow is a summary of related packets. One row can tell us how long the exchange lasted, how many packets travelled each way and how many bytes they carried.

We'll explore the training file. Start in the project folder or notebooks folder. Look for the difference between the 45 columns we read and the 42 measurements we keep.""")
code("""from pathlib import Path

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

root = globals().get("root", Path.cwd())
if root.name == "notebooks":
    root = root.parent
report = root / "docs/project_report"
report.mkdir(exist_ok=True, parents=True)

df = pd.read_csv(root / "data/raw/train.csv")
# Keep the answers in df for our charts. X only contains measurements.
X = df.drop(columns=["label", "id", "attack_cat"])
num = X.select_dtypes("number")

print("Raw rows and columns", df.shape)
print("Rows and input features", X.shape)
print(df.dtypes.to_string())
print("Missing cells", df.isna().sum().sum())
# Every ID is unique, so including it would hide repeated summaries.
print("Repeated rows excluding ID", df.drop(columns="id").duplicated().sum())
print("FTP login codes", df.is_ftp_login.value_counts().to_dict())
print("Unidentified services", (df.service == "-").sum())

# Transpose the summary so each feature gets its own row.
num.describe().T.to_csv(report / "summary.csv")
pd.crosstab(df.attack_cat, df.label).to_csv(report / "families.csv")""")

note("""## Why keep a dash in the service column?

A dash means the service could not be identified. Pandas counts it as text, which explains why we can have 94,168 unidentified services and zero empty cells. We also kept the 22 unusual FTP login values above one. We don't know why they were recorded that way.

Now look at how often each label appears. The chart on the right breaks the attack group down by family.""")
code("""teal, navy, orange = "#008478", "#183552", "#c45531"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlecolor": navy})

# Sorting by label puts Normal (0) first, matching the order of the pie labels.
counts = df.label.value_counts().sort_index()
families = df.loc[df.label == 1, "attack_cat"].value_counts().sort_values()
fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
axes[0].pie(counts, labels=["Normal", "Attack"], autopct="%.1f%%",
            colors=[teal, orange], textprops={"fontsize": 11})
axes[0].set_title("Training labels")
bars = axes[1].barh(families.index, families, color=navy)
axes[1].bar_label(bars, padding=3)
axes[1].set_xlim(0, 50000)
axes[1].set_title("Attack families / records")
print(counts.to_dict())
plt.show()""", "balance")

note("""## How long do connections last?

Generic has 40,000 examples and Worms has only 130. When we evaluate a model later, we'll need to check how many attacks it catches in each family. An overall result can hide poor performance on small groups.

Each bar below counts flows within a range. A few large transfers would squeeze most of the smaller values together on a normal axis, so we use a logarithmic scale for these plots only.""")
code("""fields = ["dur", "spkts", "sbytes", "dbytes"]
fig, axes = plt.subplots(2, 2, figsize=(10, 6), layout="constrained")
for axis, field in zip(axes.flat, fields):
    # Adding 1 keeps zero-byte flows visible because log10(1) is zero.
    axis.hist(np.log10(1 + df[field]), bins=40, color=teal)
    axis.set_title(field)
    axis.set_xlabel("log10(1 + measurement)")
    axis.set_ylabel("Flows")
plt.show()""", "distributions")

note("""## Should we delete unusually large values?

A large download might be an ordinary lecture recording. The box in each plot covers the middle half of the observations. The dots beyond the whiskers are worth checking, but size alone cannot tell us whether a flow was malicious.

We count unusual values on the original scale for the CSV report. Since the plots use a log scale, the dots and the CSV counts can differ.""")
code("""fig, axes = plt.subplots(1, 3, figsize=(10, 3.6), layout="constrained")
for axis, field in zip(axes, ["dur", "sbytes", "rate"]):
    groups = [np.log10(1 + df.loc[df.label == label, field]) for label in (0, 1)]
    axis.boxplot(groups, tick_labels=["Normal", "Attack"],
                 flierprops={"markersize": 1, "alpha": .15})
    axis.set_title(field)
    axis.set_ylabel("log10(1 + measurement)")

# The interquartile range (IQR) is the distance between the 25th and 75th percentiles.
q1 = num.quantile(0.25)
q3 = num.quantile(0.75)
iqr = q3 - q1
outside = ((num < q1 - 1.5 * iqr) | (num > q3 + 1.5 * iqr)).sum()
outside.to_csv(report / "iqr_flags.csv")
print(outside.nlargest(6))
plt.show()""", "outliers")

note("""## Which measurements move together?

A download with more packets often carries more bytes. Pearson correlation tells us how closely two measurements follow a straight-line relationship. Red means they tend to rise together. Blue means one tends to fall as the other rises. The diagonal is always red because we compare each field with itself.""")
code("""corr = num.corr()
corr.to_csv(report / "correlations.csv")
# Show ten fields here so the labels stay readable. The CSV includes all 39.
subset = ["dur", "spkts", "dpkts", "sbytes", "dbytes",
          "smean", "dmean", "tcprtt", "synack", "ackdat"]
fig, axis = plt.subplots(figsize=(8, 6), layout="constrained")
heat = axis.imshow(corr.loc[subset, subset], vmin=-1, vmax=1, cmap="RdBu_r")
axis.set_xticks(range(len(subset)), subset, rotation=45, ha="right")
axis.set_yticks(range(len(subset)), subset)
axis.set_title("Pearson correlation / selected flow measurements")
fig.colorbar(heat, ax=axis)

# Count each pair once by looking only above the diagonal.
upper_half = np.triu(np.ones(corr.shape), 1).astype(bool)
print(corr.where(upper_half).stack().abs().nlargest(6))
plt.show()""", "correlation")

note("""## What do we take into preprocessing?

The handshake time (tcprtt) combines two intervals (synack and ackdat), so some overlap is expected. We kept all 42 inputs for our first comparison. In the next notebook we'll see how the same TCP flow can occupy either 42 or 194 columns.""")

for index, cell in enumerate(cells):
    cell["id"] = f"flow-{index}"

notebook = {
    "cells": cells,
    "nbformat": 4,
    "nbformat_minor": 5,
    "metadata": {"kernelspec": {"name": "python3", "language": "python", "display_name": "Python 3"}},
}
path = ROOT / "notebooks/01_data_exploration.ipynb"
path.write_text(json.dumps(notebook, indent=1), encoding="utf8")
