"""Run from the project root with python -m uvicorn backend.main:app."""
import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

import pandas as pd
from fastapi import Body, FastAPI, HTTPException, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse

from scripts.predict import load_pipeline, read_flows, score_flows
from .database import History
from .schemas import Prediction, flow_schema

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "dist/NIDS-v1"


def create_app(bundle=BUNDLE, database=ROOT / "backend/history.sqlite3", samples=ROOT / "data/raw/test.csv"):
    if not (bundle / "schema.json").exists():
        raise RuntimeError("Extract NIDS-v1.zip into dist/NIDS-v1 or run scripts/package_model.py")

    model, schema = load_pipeline(bundle)
    metrics = json.loads((bundle / "evaluation.json").read_text())
    if (metrics["model_sha256"] != schema["model_sha256"]
            or metrics["threshold"] != schema["threshold"]):
        raise ValueError("The evaluation report belongs to a different model or threshold")

    fields = schema["features"]
    example = read_flows(bundle / "example.csv", schema).to_dict("records")[0]
    Flow = flow_schema(schema, example)
    history = History(database) if database is not None else None
    api = FastAPI(
        title="NIDS | Network flow classification", version=schema["version"],
        description="Score recorded UNSW-NB15 flows. An Attack decision is a flag for review.",
    )

    @api.exception_handler(RequestValidationError)
    async def invalid_input(request, error):
        # Report field locations without echoing raw values or non-finite numbers.
        details = [{"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in error.errors()]
        return JSONResponse(status_code=422, content={"detail": details})

    @api.get("/", include_in_schema=False)
    def index():
        return RedirectResponse("/docs")

    @api.get("/health")
    def health():
        return {"status": "ok", "model_loaded": True, "version": schema["version"]}

    @api.get("/model/info")
    def info():
        return {"classifier": type(model.named_steps["classifier"]).__name__,
                "samples_available": samples is not None and samples.is_file(),
                "tab_history": history is None, **schema}

    @api.get("/metrics")
    def evaluation():
        """Return the saved benchmark results, independent of requests to this service."""
        return metrics

    @api.get("/sample/example", response_model=Flow)
    def synthetic_example():
        """Return an invented flow for trying the API without a dataset."""
        return example

    @lru_cache(maxsize=1)
    def load_samples():
        if samples is None or not samples.is_file():
            raise HTTPException(503, "Local test.csv is missing. Use /sample/example instead.")
        return pd.read_csv(samples, usecols=fields + ["label"])

    @api.get("/sample/random")
    def random_flow(label: Literal["any", "normal", "attack"] = "any"):
        """Keep the known label outside the flow submitted to /predict."""
        rows = load_samples()
        if label != "any":
            rows = rows.loc[rows.label == int(label == "attack")]
        if rows.empty:
            raise HTTPException(404, "No matching samples")
        sample = rows.sample(1)
        return {"flow": sample[fields].to_dict("records")[0],
                "actual_label": int(sample.label.iloc[0])}

    def classify(flows):
        frame = pd.DataFrame([flow.model_dump() for flow in flows], columns=fields)
        results = score_flows(frame, model, schema).to_dict("records")
        if history is not None:
            history.append(results, schema["model_sha256"])
        return results

    @api.post("/predict", response_model=Prediction)
    def predict(flow: Flow):
        """Score one flow with all 42 original fields."""
        return classify([flow])[0]

    @api.post("/predict/batch", response_model=list[Prediction])
    def batch(flows: Annotated[list[Flow], Body(min_length=1, max_length=1000)]):
        """Return one decision per flow in input order."""
        return classify(flows)

    @api.get("/history")
    def recent(limit: int = Query(20, ge=1, le=1000)):
        return history.recent(limit) if history is not None else []

    return api


if os.getenv("NIDS_HOSTED") == "1":
    from .hosted import dashboard

    app = dashboard(create_app(bundle=ROOT / "deploy/model", database=None, samples=None),
                    ROOT / "frontend/dist")
else:
    app = create_app(database=Path(os.environ.get("NIDS_HISTORY_DB", ROOT / "backend/history.sqlite3")))
