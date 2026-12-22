# Network Intrusion Detection System (NIDS)

**[Open the live NIDS dashboard](https://nids-progabhishek.onrender.com)** · Made by Abhishek

NIDS uses machine learning to flag possible attacks in recorded network traffic. You can use it online or run it locally. It does not monitor live traffic.

Try the built-in example on the public dashboard. Use only non-sensitive test data there. Your prediction history stays in the current browser tab.

A network flow is a summary of a connection between two devices. For example, when you download a file, the flow can show how long the transfer took and how many bytes each device sent. NIDS uses 42 details like these to classify each flow as **Normal** or **Attack**.

## What you can do

- Try the built-in example or enter the details of a single flow.
- Download the CSV template and check up to 1,000 flows at once.
- Review past predictions and export them as a CSV file.

## Run on Windows

Install Python 3.12 and Node.js 22.19 or later. Download `NIDS-v1.zip` from [Releases](https://github.com/ProgAbhishek/NIDS/releases/tag/v1.0.0) and extract it into `dist/NIDS-v1/`. Check that `dist/NIDS-v1/nids_model.joblib` exists.

Open two PowerShell terminals in the project folder.

**1. Start the backend** in the first terminal.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

**2. Start the dashboard** in the second terminal.

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open the [dashboard](http://127.0.0.1:5173), select **Analyze flow**, and run the example. You can also explore the [API documentation](http://127.0.0.1:8000/docs).

## How the project works

The [notebooks](notebooks/) show how we explored the [UNSW-NB15 dataset](https://research.unsw.edu.au/projects/unsw-nb15-dataset), prepared the data, trained a Random Forest model with scikit-learn, and tested it.

The [React dashboard](frontend/) sends flow details to the [FastAPI backend](backend/). The backend runs the model and returns the prediction. When you run NIDS locally, SQLite saves your prediction history.

## Test results

The model correctly classified **88.08%** of 82,332 test flows. It detected **98.26%** of attacks, but it also flagged 9,020 of 37,000 normal flows. Review each alert before taking action.

Some test flows had the same input values as training flows. On the 73,791 flows with new inputs, accuracy was **87.27%**. See the [model guide](docs/model_card.md) for more details.

## Testing

The [integration tests](docs/testing.md) check predictions, CSV uploads, history and exports using a temporary database.

## License

The code is available under the [MIT License](LICENSE). The UNSW-NB15 dataset has its own terms of use.
