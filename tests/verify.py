"""Check that the saved inputs and answers still line up with the raw flows."""
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy import sparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.preprocess import CATS, load_data

OUT = ROOT / "data/processed"


def check_rows(matrix, transformer, inputs):
    """Rebuild 20,000 rows at a time to keep memory use manageable."""
    for start in range(0, len(inputs), 20_000):
        rows = slice(start, start + 20_000)
        difference = matrix[rows] - transformer.transform(inputs.iloc[rows])
        if sparse.issparse(difference):
            changes = difference.nnz  # Number of stored nonzero differences.
        else:
            changes = np.count_nonzero(difference)
        assert changes == 0, f"Data mismatch in batch starting at row {start}"


def main():
    train, test, features, numeric = load_data()
    schema = json.loads((OUT / "schema.json").read_text())
    assert schema["inputs"] == features
    assert set(features).isdisjoint(["id", "attack_cat", "label"])

    for split, frame in [("train", train), ("test", test)]:
        # A correct label in the wrong row would teach the model the wrong answer.
        labels = np.load(OUT / f"y_{split}.npy")
        assert np.array_equal(labels, frame.label)
        audit = pd.read_csv(OUT / f"{split}_audit.csv")
        assert audit.equals(frame[["id", "attack_cat", "label"]])

        for name in ["linear", "tree"]:
            transformer = joblib.load(ROOT / "models" / f"{name}.joblib")
            assert transformer.get_feature_names_out().tolist() == schema[name]

            # The test file must never add categories to the fitted encoder.
            encoder = transformer.named_transformers_["cat"]
            for field, codes in zip(CATS, encoder.categories_):
                assert set(codes) == set(train[field])

            if name == "linear":
                scaler = transformer.named_transformers_["num"]
                np.testing.assert_allclose(scaler.mean_, train[numeric].mean())
                matrix = sparse.load_npz(OUT / f"linear_{split}.npz")
                assert np.isfinite(matrix.data).all()
            else:
                matrix = np.load(OUT / f"tree_{split}.npy")
                assert np.isfinite(matrix).all()
                # An unfamiliar state such as ACC should get the reserved code -1.
                state_column = schema["tree"].index("cat__state")
                unknown = ~frame.state.isin(train.state)
                assert np.array_equal(matrix[:, state_column] == -1, unknown)

            assert matrix.shape == (len(frame), len(schema[name]))
            check_rows(matrix, transformer, frame[features])
            print(split, name, matrix.shape, "verified")

    seen = np.load(OUT / "test_seen_inputs.npy")
    assert seen.shape == (len(test),) and seen.sum() == 8541
    for name in ["01_data_exploration", "02_preprocessing"]:
        path = ROOT / "notebooks" / f"{name}.ipynb"
        cells = json.loads(path.read_text(encoding="utf8"))["cells"]
        if name == "01_data_exploration":
            assert len(cells) == 11
        assert cells and any(cell["cell_type"] == "code" for cell in cells)
        for cell in cells:
            if cell["cell_type"] == "code":
                compile("".join(cell["source"]), str(path), "exec")
                assert not any(output["output_type"] == "error" for output in cell["outputs"])
    print("Phase 4 checks passed")


if __name__ == "__main__":
    main()
