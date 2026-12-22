# Phase 10 — Integration testing

These checks follow a network flow from the dashboard through FastAPI to the trained model. They also check what appears in history and what gets exported.

## Run on Windows

Start in the project folder with Python 3.12, Node.js 22.19 or later and Microsoft Edge installed. Follow the [README](../README.md) to extract the model first. Create the virtual environment if you haven't already.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r tests/requirements.txt
cd frontend
npm.cmd ci
npm.cmd test
npm.cmd run build
cd ..
.\.venv\Scripts\python.exe tests/verify_dashboard.py
~~~

Build again after editing the frontend. The browser test uses the latest build in `frontend/dist`. It starts Vite and FastAPI on local ports and launches Edge in the background. You can leave your normal dashboard running.

If Edge is unavailable, install Chromium for Playwright and run the test with it.

~~~powershell
.\.venv\Scripts\python.exe -m playwright install chromium
$env:NIDS_BROWSER = "chromium"
.\.venv\Scripts\python.exe tests/verify_dashboard.py
~~~

## What the browser checks

1. The dashboard connects to the API with an empty test history.
2. The example flow produces a prediction that matches the API response.
3. A CSV with incorrect columns shows an error and cannot be scanned.
4. The test downloads the 42-column template and uploads two copies of its example row. Both scores in the exported CSV must match the single prediction.
5. After a reload, the history export must contain three decisions in newest-first order. It must exclude the original flow fields.
6. When a request fails, the dashboard warns the user and keeps the last results visible. Refreshing after the connection returns clears the warning.

The test sets `NIDS_HISTORY_DB` only inside its own process. Its temporary history is removed on exit. Normal runs still use `backend/history.sqlite3`.

## Compare predictions with the evaluation results

This additional check needs `data/raw/test.csv` and `data/processed/test_predictions.csv` from the local evaluation workflow. The model release alone is enough for the browser test.

~~~powershell
.\.venv\Scripts\python.exe tests/verify_api.py
~~~

The API test checks input validation, sample flows, batch limits and history. It compares 1,000 predictions against saved scores with an absolute tolerance of 0.000000000001. A mismatch can indicate that the model, input data and evaluation files come from different runs.
