# Network Intrusion Detection System (NIDS)

**UNSW-NB15 · Python · scikit-learn · FastAPI · React · TypeScript**

NIDS classifies recorded network flows as **normal** or **attack**. It compares logistic regression and random forest on UNSW-NB15, then saves the selected classifier together with its preprocessing steps. It works offline on flow records.

[Explore the dataset](notebooks/01_data_exploration.ipynb) · [Preprocess the flows](notebooks/02_preprocessing.ipynb) · [Compare the models](notebooks/03_model_training.ipynb)

## Start the local API

Use Python 3.12 and PowerShell from the project root. Extract the trusted [v1 model ZIP](https://github.com/ProgAbhishek/NIDS/releases/tag/v1.0.0) into `dist/NIDS-v1/` or build the bundle below. The folder must contain `schema.json`, `nids_model.joblib`, `example.csv` and `evaluation.json` directly.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open [interactive API docs](http://127.0.0.1:8000/docs) or try these commands in a second PowerShell window.

```powershell
$api = "http://127.0.0.1:8000"
$flow = Invoke-RestMethod "$api/sample/example"
Invoke-RestMethod "$api/predict" -Method Post -ContentType "application/json" -Body ($flow | ConvertTo-Json)
```

| Route | Purpose |
|---|---|
| `GET /health` | Check that the model loaded |
| `GET /model/info` | Inspect fields, categories, model version and decision threshold |
| `GET /sample/example` | Get a synthetic flow ready for prediction |
| `GET /sample/random?label=normal` | Return a test flow and its separate label. Accepts normal, attack or any. Requires local test.csv. |
| `POST /predict` | Classify one JSON object with exactly 42 original fields |
| `POST /predict/batch` | Classify a JSON array of 1 to 1,000 flows in order |
| `GET /metrics` | Read the packaged benchmark results |
| `GET /history?limit=20` | Read recent decisions, newest first |

The API flags scores of 0.50 or higher for review. An unfamiliar category sets `unknown_category` to true. Invalid input returns HTTP 422. The service keeps the last 1,000 decisions in `backend/history.sqlite3` without storing raw inputs. It has no authentication and is intended for localhost only. Stop it with Ctrl+C.

Run `.venv\Scripts\python.exe tests/verify_api.py` after the full evaluation workflow to compare the API with 1,000 saved scores. The test uses a temporary database and a separate local port.

## Open the dashboard

Leave FastAPI running on port 8000. In a second terminal at the project root, use Node.js 22.19 or later and run the following commands. Run `npm ci` only on first setup or after dependency changes.

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open [NIDS](http://127.0.0.1:5173). Vite forwards requests to the local API. The overview shows benchmark results for the full test set or unseen inputs. Hover over the chart to inspect other thresholds. The classifier still uses 0.50.

- **Analyze flow** starts with a synthetic example. Load a labeled test sample or edit the fields before submitting.
- **Batch scan** accepts a CSV with the 42 input fields, up to 1,000 rows and 5 MB. Download the template on that page. Results follow input order.
- **History** shows up to 1,000 stored decisions. Filter by class and export results before older entries expire.
- **Model details** lists accepted categories, the model checksum and benchmark metrics.

Run `npm.cmd test` for CSV and chart checks and `npm.cmd run build` to type-check and build. The chart uses aggregated counts from the local evaluation. After evaluating a replacement model, run `python scripts/dashboard_data.py` from the project root before rebuilding. No individual test records are bundled with the dashboard.

## Reproduce training locally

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
backend/     FastAPI routes, validation and local prediction history
frontend/    React dashboard, CSV validation and browser-side exports
notebooks/   Data exploration, preprocessing and model training
scripts/     Reproducible analysis and training code
models/      Fitted transformers and selected classifier (local only)
tests/       Checks for saved arrays, validation groups and predictions
docs/        Charts, statistical reports and study guides
```

## License

The project code is available under the [MIT License](LICENSE). The [UNSW-NB15 dataset](https://research.unsw.edu.au/projects/unsw-nb15-dataset) has separate terms of use.
