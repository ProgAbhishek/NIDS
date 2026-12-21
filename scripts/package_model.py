"""Build an offline prediction bundle from the evaluated pipeline."""
import hashlib
import json
import shutil
from zipfile import ZipFile, ZIP_DEFLATED

import joblib
import pandas as pd

if __package__:
    from .preprocess import CATS, ROOT
else:
    from preprocess import CATS, ROOT

REPORT = ROOT / "docs/project_report"
BUNDLE = ROOT / "dist/NIDS-v1"
FILES = ["nids_model.joblib", "predict.py", "requirements.txt", "LICENSE",
         "schema.json", "example.csv", "README.md", "evaluation.json", "family_recall.csv"]


def main():
    BUNDLE.mkdir(parents=True, exist_ok=True)
    model_path = ROOT / "models/nids_model.joblib"
    evaluation = json.loads((REPORT / "evaluation.json").read_text())
    training = json.loads((REPORT / "training.json").read_text())
    digest = hashlib.sha256(model_path.read_bytes()).hexdigest()
    if digest != evaluation["model_sha256"] or evaluation["threshold"] != training["threshold"]:
        raise ValueError("Run evaluate.py on the current pipeline before packaging it")

    model = joblib.load(model_path)
    features = list(model.feature_names_in_)
    assert features == training["features"] and list(model.classes_) == [0, 1]
    encoder = model.named_steps["prepare"].named_transformers_["cat"]
    numeric = json.loads((ROOT / "data/processed/schema.json").read_text())["numeric"]
    summary = pd.read_csv(ROOT / "data/raw/train.csv", usecols=features)
    schema = dict(
        version="1.0", features=features, threshold=training["threshold"],
        model_sha256=digest, sklearn=training["sklearn"], classes=["Normal", "Attack"],
        categories={k: v.tolist() for k, v in zip(CATS, encoder.categories_)},
        integers=[k for k in numeric if summary[k].dtype.kind in "iu"],
        limits={"sttl":255, "dttl":255, "is_sm_ips_ports":1,
                "stcpb":4294967295, "dtcpb":4294967295},
    )
    (BUNDLE / "schema.json").write_text(json.dumps(schema, indent=2))
    # An invented flow illustrates the format without redistributing dataset rows.
    example = dict.fromkeys(features, 0)
    example.update(proto="udp", service="dns", state="CON", dur=0.02, spkts=1,
                   dpkts=1, sbytes=72, dbytes=124, rate=50, sttl=64, dttl=55,
                   smean=72, dmean=124, ct_src_ltm=1, ct_dst_ltm=1, ct_srv_src=1,
                   ct_srv_dst=1, ct_dst_src_ltm=1, ct_src_dport_ltm=1, ct_dst_sport_ltm=1)
    pd.DataFrame([example]).to_csv(BUNDLE / "example.csv", index=False)

    for source in [model_path, ROOT / "scripts/predict.py", ROOT / "requirements.txt",
                   ROOT / "LICENSE", REPORT / "evaluation.json", REPORT / "family_recall.csv"]:
        shutil.copyfile(source, BUNDLE / source.name)
    shutil.copyfile(ROOT / "docs/model_card.md", BUNDLE / "README.md")
    with ZipFile(BUNDLE.with_suffix(".zip"), "w", ZIP_DEFLATED) as archive:
        for filename in FILES:
            archive.write(BUNDLE / filename, arcname=filename)
    print("Packaged", BUNDLE.with_suffix(".zip"))


if __name__ == "__main__":
    main()
