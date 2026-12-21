# NIDS v1 | Offline flow classification

This package scores UNSW-NB15-style flow records with a 50-tree Random Forest. It includes the fitted category encoder. Use it for a classroom demonstration or offline review. It cannot capture traffic, identify an attack family or block a connection.

## Run the example

Extract the ZIP into a new directory. Open PowerShell there with Python 3.12 installed. Only use trusted packages because loading a Joblib file can execute code. The checksum in schema.json detects accidental file changes.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe predict.py example.csv
.venv\Scripts\python.exe predict.py example.csv --output predictions.csv
```

Installation may need internet access. Scoring runs locally. The example is synthetic and has no ground truth. Use a new output filename for each run.

## Input and output

Supply one header and one or more flows with exactly the 42 fields in example.csv. Their order can vary. Exclude id, label and attack_cat. Keep the original measurement units and history windows. Leave numeric inputs unscaled. Use the original spelling of proto, service and state. Unknown categories get code -1 and set unknown_category to True. Review such rows carefully. Structural checks cannot detect every inconsistent measurement.

The output record number starts at 1 and follows input order. The attack score is the forest's mean attack-class estimate. At or above 0.50, prediction is Attack. Treat this as a request for review. Scores have not been calibrated for a production network.

## Evidence and limits

The selected forest was fitted on 175,341 UNSW-NB15 training flows after three-fold validation grouped by identical inputs. The threshold was fixed before this evaluation. An earlier logistic regression experiment had used the test labels.

On 82,332 test flows, the model flagged 44,542 of 45,332 attacks and 9,020 of 37,000 normal flows. The false positive rate of 24.38% makes automatic blocking inappropriate. Fuzzers account for 716 of 790 misses. Only 44 Worms examples were available.

On 73,791 test rows with no exact input match in training, F1 fell from 90.08% to 88.87%. Related flows may still occur on both sides. See evaluation.json for both sets of metrics and family_recall.csv for the sample counts. No live-network performance has been established.

The code uses the MIT license. The [UNSW-NB15 dataset](https://research.unsw.edu.au/projects/unsw-nb15-dataset) has separate terms. The raw dataset is excluded.
