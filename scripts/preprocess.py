"""Turn the two UNSW-NB15 tables into numeric inputs for Phase 5."""
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
CATS = ["proto", "service", "state"]
AUDIT = ["id", "attack_cat", "label"]


def partition(stem, size, digest):
    """Check that we're reading the same file used for the original analysis."""
    path = ROOT / "data/raw" / f"{stem}.csv"
    if not path.is_file():
        raise FileNotFoundError(f"Missing dataset file: {path}")

    # Even a change in row order could pair a flow with the wrong saved label.
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected dataset version: {path}")

    df = pd.read_csv(path)
    assert len(df) == size, f"Expected {size} rows in {path}"
    assert not df.isna().any().any(), f"Missing values in {path}"
    return df


def load_training():
    """Training and cross-validation need only the development partition."""
    return partition(
        "train", 175341,
        "0ebd9eb06d53ae223fbe7948737985e851e00e9c20140508d653de4b1655fdd6",
    )


def load_data():
    """Keep the existing split and check that both files use the same columns."""
    train = load_training()
    test = partition(
        "test", 82332,
        "7ec02e7e44d72bd265716b33fda0c7f2188b658e3a4ae1aa2c4b306134cd818c",
    )

    # The ID identifies a row. The other two fields give away the answer.
    features = train.drop(columns=AUDIT).columns.tolist()
    assert len(features) == 42
    numeric = [column for column in features if column not in CATS]

    for frame in [train, test]:
        assert frame.columns.equals(train.columns)
        assert frame.id.is_unique
        assert frame.label.isin([0, 1]).all()
        # Every Normal row should have label 0, and every attack should have label 1.
        assert frame.attack_cat.eq("Normal").equals(frame.label.eq(0))
        assert np.isfinite(frame[numeric]).all().all()

    return train, test, features, numeric


def save_labels_and_audit(df, split, features, out):
    """Save answers separately, in the same order as the network flows."""
    df[AUDIT].to_csv(out / f"{split}_audit.csv", index=False)
    np.save(out / f"y_{split}.npy", df.label.to_numpy(dtype=np.uint8))

    # Two different connections can have identical summaries. Count them and keep both.
    return {
        "shape": list(df.shape),
        "missing": int(df.isna().sum().sum()),
        "classes": df.label.value_counts().to_dict(),
        "repeated_after_id": int(df.drop(columns="id").duplicated().sum()),
        "repeated_inputs": int(df.duplicated(features).sum()),
        "ftp_values": df.is_ftp_login.value_counts().to_dict(),
    }


def make_transformers(numeric):
    """Prepare two ways to represent the same 42 measurements."""
    # For a linear model, each protocol gets its own yes/no column.
    linear = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATS),
        ("num", StandardScaler(), numeric),
    ], sparse_threshold=1.0)

    # Trees can split on the original units. Reserve -1 for unfamiliar categories.
    codes = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
    tree = ColumnTransformer([
        ("cat", codes, CATS),
        ("num", "passthrough", numeric),
    ], sparse_threshold=1.0)
    return {"linear": linear, "tree": tree}


def main():
    train, test, features, numeric = load_data()
    out = ROOT / "data/processed"
    models = ROOT / "models"
    models.mkdir(exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    frames = {"train": train, "test": test}
    meta = {"inputs": features, "categorical": CATS, "numeric": numeric, "partitions": {}}
    for split, df in frames.items():
        meta["partitions"][split] = save_labels_and_audit(df, split, features, out)

    # Compare all 42 inputs together. A True entry marks a test row we've seen before.
    train_keys = pd.MultiIndex.from_frame(train[features])
    test_keys = pd.MultiIndex.from_frame(test[features])
    seen = test_keys.isin(train_keys)
    np.save(out / "test_seen_inputs.npy", seen)
    meta["test_rows_matching_training_inputs"] = int(seen.sum())
    meta["unseen_categories"] = {
        column: sorted(set(test[column]) - set(train[column])) for column in CATS
    }

    for name, transformer in make_transformers(numeric).items():
        # Learn the categories and averages once, using only the training rows.
        transformer.fit(train[features])
        joblib.dump(transformer, models / f"{name}.joblib")
        meta[name] = transformer.get_feature_names_out().tolist()

        for split, df in frames.items():
            matrix = transformer.transform(df[features])
            # Most one-hot entries are zero. Sparse storage saves space here.
            if sparse.issparse(matrix):
                sparse.save_npz(out / f"{name}_{split}.npz", matrix.tocsr())
            else:
                np.save(out / f"{name}_{split}.npy", matrix)
            print(name, split, matrix.shape)

    (out / "schema.json").write_text(json.dumps(meta, indent=2))
    print(int(seen.sum()), "test rows match training features")


if __name__ == "__main__":
    main()
