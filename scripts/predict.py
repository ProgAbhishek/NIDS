"""Score a CSV with the trusted model bundle in this folder."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn

HERE = Path(__file__).resolve().parent


def read_flows(path, schema):
    fields = schema["features"]
    # Check the original header before pandas can rename duplicate columns.
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, [])
        if len(header) != len(fields) or set(header) != set(fields):
            raise ValueError("Expected the 42 unique columns listed in schema.json")
        for line, values in enumerate(reader, 2):
            if len(values) != len(fields):
                raise ValueError(f"Wrong number of values at record {line}")

    flows = pd.read_csv(path, keep_default_na=False, dtype=str, encoding="utf-8-sig")
    if flows.empty:
        raise ValueError("No flows found")
    for field in fields:
        if field in schema["categories"]:
            flows[field] = flows[field].str.strip()
            if flows[field].eq("").any():
                raise ValueError(f"Blank category in {field}")
            continue
        values = pd.to_numeric(flows[field], errors="coerce")
        if not np.isfinite(values).all() or (values < 0).any() or (values > np.finfo(np.float32).max).any():
            raise ValueError(f"Invalid measurement in {field}")
        if field in schema["integers"] and (values % 1 != 0).any():
            raise ValueError(f"Expected whole numbers in {field}")
        if field in schema["limits"] and (values > schema["limits"][field]).any():
            raise ValueError(f"Value out of range in {field}")
        flows[field] = values
    return flows[fields]


def load_pipeline(folder):
    """Check the bundle once when the CLI or API starts."""
    schema = json.loads((folder / "schema.json").read_text())
    model_path = folder / "nids_model.joblib"
    # This catches accidental file changes. Only load bundles from a trusted source.
    if hashlib.sha256(model_path.read_bytes()).hexdigest() != schema["model_sha256"]:
        raise ValueError("Model checksum mismatch")
    if sklearn.__version__ != schema["sklearn"]:
        raise ValueError("Install the versions in requirements.txt before loading the model")
    model = joblib.load(model_path)
    if list(model.feature_names_in_) != schema["features"] or list(model.classes_) != [0, 1]:
        raise ValueError("The input schema or labels do not match the saved pipeline")
    return model, schema


def score_flows(flows, model, schema):
    """Use the same decision rule and category warnings in both interfaces."""
    scores = model.predict_proba(flows)[:, 1]
    unknown = np.zeros(len(flows), dtype=bool)
    for field, known in schema["categories"].items():
        unknown |= ~flows[field].isin(known)
    return pd.DataFrame({
        "record": np.arange(1, len(flows) + 1),
        "attack_score": scores,
        "prediction": np.where(scores >= schema["threshold"], "Attack", "Normal"),
        "unknown_category": unknown,
    })


def predict(path, folder=HERE):
    model, schema = load_pipeline(folder)
    return score_flows(read_flows(path, schema), model, schema)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, help="New CSV file. Existing files are protected.")
    args = parser.parse_args()
    try:
        result = predict(args.input)
        if args.output:
            result.to_csv(args.output, mode="x", index=False)
        else:
            print(result.to_csv(index=False), end="")
    except (ValueError, OSError, csv.Error) as error:
        parser.error(str(error))
