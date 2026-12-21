# Network Intrusion Detection System (NIDS)

**UNSW-NB15 · Python · pandas · scikit-learn**

NIDS classifies recorded network flows as **normal** or **attack**. It compares logistic regression and random forest on UNSW-NB15, then saves the selected classifier together with its preprocessing steps. It works offline on flow records.

[Explore the dataset](notebooks/01_data_exploration.ipynb) · [Preprocess the flows](notebooks/02_preprocessing.ipynb) · [Compare the models](notebooks/03_model_training.ipynb)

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
.venv\Scripts\python.exe scripts/train.py
.venv\Scripts\python.exe tests/verify_training.py
```

Training writes a local pipeline to `models/nids_model.joblib` and a [validation report](docs/project_report/training.json). Load only trusted Joblib files.

## Evaluate and package

```powershell
.venv\Scripts\python.exe scripts/evaluate.py
.venv\Scripts\python.exe scripts/package_model.py
.venv\Scripts\python.exe tests/verify_release.py
.venv\Scripts\python.exe dist/NIDS-v1/predict.py dist/NIDS-v1/example.csv
```

The [evaluation notebook](notebooks/04_model_evaluation.ipynb) walks through the results. The [model guide](docs/model_card.md) explains the input format and how to use the standalone `dist/NIDS-v1.zip` package. Building it requires the files generated above. The ZIP contains a synthetic example and excludes the dataset.

### Test results at a 0.50 threshold

| Test flows | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| All 82,332 | 88.08% | 83.16% | 98.26% | 90.08% | 0.9827 |
| 73,791 unseen inputs | 87.27% | 81.31% | 97.98% | 88.87% | 0.9799 |

The model flagged 9,020 of 37,000 normal flows. That false alarm rate makes it unsuitable for automatic blocking. Fuzzers accounted for 716 of the 790 missed attacks. See the [confusion matrices](docs/diagrams/confusion_matrix.png), [ROC and precision-recall curves](docs/diagrams/validation_curves.png) and [family recall and feature importance](docs/diagrams/family_and_features.png).

## Preprocessing results

Both pipelines learn from the training set alone. They exclude the record ID, attack category and target label.

| Pipeline | Categorical features | Numeric features | Output |
|---|---|---|---|
| Logistic regression | One-hot encoding | Standardized | 194 columns |
| Random forest | Ordinal encoding | Original units | 42 columns |

Of the 82,332 test flows, **8,541** match a training flow across all 42 inputs. The pipeline flags these rows so we can evaluate the remaining 73,791 flows separately. An early logistic regression experiment already used the test labels.

## Model selection

The training script groups identical 42-feature records into the same fold. Each of the three folds takes a turn as validation data. Preprocessing is fitted again inside each fold using only the remaining rows. Both classifiers use balanced class weights and a 0.50 attack score threshold.

We selected the highest mean validation F1 and refitted that pipeline on all 175,341 training flows. The test partition played no part in this selection.

| Best setting per model | Mean fold F1 | Pooled precision | Pooled recall |
|---|---:|---:|---:|
| Logistic regression, C = 1 | 95.04% | 94.93% | 95.15% |
| Random forest, 50 trees, minimum leaf size 2 | **96.67%** | 96.28% | 97.08% |

The forest scored higher on all three validation folds. These figures describe model selection on the training partition. They do not estimate performance on live traffic.

## Project structure

```text
data/        Raw CSVs and processed arrays (local only)
notebooks/   Data exploration, preprocessing and model training
scripts/     Reproducible analysis and training code
models/      Fitted transformers and selected classifier (local only)
tests/       Checks for saved arrays, validation groups and predictions
docs/        Charts, statistical reports and study guides
```

## License

The project code is available under the [MIT License](LICENSE). The [UNSW-NB15 dataset](https://research.unsw.edu.au/projects/unsw-nb15-dataset) has separate terms of use.
