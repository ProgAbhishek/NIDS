# Network Intrusion Detection System (NIDS)

**UNSW-NB15 · Python · pandas · scikit-learn**

NIDS prepares recorded network flows for machine learning. The goal is to classify each flow as **normal** or **attack**. The current version covers data exploration, preprocessing and verification. Classifier training is the next step.

[Explore the dataset](notebooks/01_data_exploration.ipynb) · [Follow the preprocessing steps](notebooks/02_preprocessing.ipynb)

## Run locally

Use Python 3.12 and PowerShell. From the project root, install the dependencies and create the data folder.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
New-Item -ItemType Directory -Force data/raw
```

Download the prepared training and test CSVs from [UNSW Canberra](https://research.unsw.edu.au/projects/unsw-nb15-dataset). Match the files by row count and rename them as shown below. Keep the file contents unchanged because preprocessing checks their SHA-256 hashes.

| File | Flows | Normal | Attack |
|---|---:|---:|---:|
| `data/raw/train.csv` | 175,341 | 56,000 | 119,341 |
| `data/raw/test.csv` | 82,332 | 37,000 | 45,332 |

```powershell
.venv\Scripts\python.exe scripts/eda.py
.venv\Scripts\python.exe scripts/preprocess.py
.venv\Scripts\python.exe tests/verify.py
```

A successful run ends with `Phase 4 checks passed`.

## Preprocessing results

Both pipelines learn from the training set alone. They exclude the record ID, attack category and target label.

| Pipeline | Categorical features | Numeric features | Output |
|---|---|---|---|
| Logistic regression | One-hot encoding | Standardized | 194 columns |
| Random forest | Ordinal encoding | Original units | 42 columns |

Of the 82,332 test flows, **8,541** match a training flow across all 42 inputs. The pipeline flags these rows so we can evaluate the remaining 73,791 flows separately. An early logistic regression experiment already used the test labels.

## Project structure

```text
data/        Raw CSVs and processed arrays (local only)
notebooks/   Exploratory analysis and preprocessing walkthrough
scripts/     Data analysis and preprocessing scripts
models/      Fitted preprocessing transformers (generated locally)
tests/       Checks for labels, feature order and saved arrays
docs/        Charts, statistical reports and study guides
```

## License

The project code is available under the [MIT License](LICENSE). The [UNSW-NB15 dataset](https://research.unsw.edu.au/projects/unsw-nb15-dataset) has separate terms of use.
