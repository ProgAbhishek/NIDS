# NIDS · Network intrusion detection with UNSW-NB15

How well can a classifier recognize a network flow it hasn't seen before? In UNSW-NB15, **8,541 of the 82,332 test records** match a training record across all 42 input features. That overlap matters when interpreting a model's performance.

This project explores recorded network traffic and prepares it for binary classification. The current release covers data validation, exploratory analysis and preprocessing. Training and evaluating a classifier are the next steps. There is no live traffic capture or alerting service.

[Explore the data](notebooks/01_data_exploration.ipynb) · [Walk through preprocessing](notebooks/02_preprocessing.ipynb) · [View the statistical reports](docs/project_report)

## What the data shows

Each row summarizes a network flow. Its measurements include duration, protocol, packet counts and bytes sent in each direction. The label tells us whether the flow was recorded as normal (0) or an attack (1).

| Partition | Normal | Attack | Total |
|---|---:|---:|---:|
| Training | 56,000 | 119,341 | 175,341 |
| Test | 37,000 | 45,332 | 82,332 |
| **Total** | **93,000** | **164,673** | **257,673** |

![Training flows by label and attack family, with 40,000 Generic examples and 130 Worms examples](docs/diagrams/balance.png)

Three findings shaped the preprocessing decisions.

- **Rare attacks are easy to overlook.** The training set contains 40,000 Generic flows and only 130 Worms flows. Overall accuracy could mask poor detection of smaller families, so the audit files retain each attack category for later evaluation.
- **An unidentified service carries information.** No cells were empty, yet 94,168 training rows used a dash for the service. The encoders keep that value as a category. We also retained 22 unusual FTP login codes rather than guess what they meant.
- **Identical measurements can describe separate events.** We kept the original partitions and flagged test rows with matching training inputs. That leaves 73,791 test rows for a separate comparison on unseen feature combinations.

The [histograms](docs/diagrams/distributions.png), [box plots](docs/diagrams/outliers.png) and [correlation heatmap](docs/diagrams/correlation.png) show how flow sizes, timing and packet counts vary. Logarithmic scales are used only for visualization.

## How one flow becomes two inputs

The first training record describes a TCP connection lasting 0.121478 seconds. The source sent six packets and received four. We set aside the row ID, attack category and label before preparing the remaining 42 fields.

| | Linear models | Tree models |
|---|---|---|
| Protocol, service and state | One indicator per category | One integer code per field |
| 39 numeric fields | Standardized using training statistics | Original units |
| First flow's protocol | TCP indicator equals 1 | TCP has code 113 |
| First flow's duration | About 0.191 standard deviations below the mean | 0.121478 seconds |
| Output | 194 columns, sparse NPZ | 42 columns, dense NPY |

The linear representation has 133 protocol indicators, 13 service indicators, 9 state indicators and 39 numeric columns. The tree representation uses arbitrary category codes. A higher code doesn't imply greater risk.

Both transformers learn from training records alone. Two connection states, `ACC` and `CLO`, appear only in the test file. The linear version leaves all state indicators at zero for these rows. The tree version assigns them the reserved code `-1`.

## Run locally

The notebooks include saved outputs, so you can read the analysis on GitHub without installing anything. To reproduce it, use Python 3.12 and the two prepared CSVs from [UNSW Canberra's dataset page](https://research.unsw.edu.au/projects/unsw-nb15-dataset). Follow the dataset's terms of use.

### 1. Set up the environment

Run these commands in PowerShell.

```powershell
git clone https://github.com/ProgAbhishek/nids-unsw-nb15.git
cd nids-unsw-nb15
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
New-Item -ItemType Directory -Force data/raw
```

### 2. Place the data files

The repository excludes the raw CSVs and generated training files. Match the prepared partitions by row count, excluding the header. Rename the files without opening and resaving them.

| Local path | Rows | Columns |
|---|---:|---:|
| `data/raw/train.csv` | 175,341 | 45 |
| `data/raw/test.csv` | 82,332 | 45 |

[The preprocessing script](scripts/preprocess.py) checks the SHA-256 digest of each file against the copy used for this analysis. Copies with different line endings, encoding or row order may fail this check. Use `Get-FileHash data/raw/*.csv` to compare versions before proceeding.

### 3. Build and verify

```powershell
.venv\Scripts\python.exe scripts/eda.py
.venv\Scripts\python.exe scripts/preprocess.py
.venv\Scripts\python.exe tests/verify.py
```

[The analysis script](scripts/eda.py) regenerates the exploration notebook, charts and summary tables. Edit the script to keep changes to that notebook across builds.

Preprocessing writes the feature matrices, labels, audit tables, overlap flags and column definitions to `data/processed/`. It saves the fitted transformers in `models/`. Load only trusted Joblib files.

[The verification script](tests/verify.py) checks label alignment and column order, reloads the transformers and compares every saved row against a fresh transformation. A successful run ends with `Phase 4 checks passed`.

## Evaluation plan

The next comparison will pair logistic regression with the linear representation and a random forest with the tree representation. During cross-validation, preprocessing must be fitted separately inside each training fold. The evaluation will include precision, recall by attack family and false positives, with separate results for the full test set and the unseen subset.

An exploratory logistic regression run already consulted the test labels. No classifier was retained. A fully blind evaluation will require fresh, independent data.

## Further reading

The [illustrated guide](docs/theory/NIDS-Illustrated.pdf) follows a flow from packet capture through classification. The [short study guide](docs/theory/NIDS.pdf) covers the same concepts with worked examples and revision questions.
