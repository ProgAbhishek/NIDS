"""Run real HTTP requests on a temporary local port with an isolated history."""
import json
import socket
import sys
import time
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, build_opener, ProxyHandler
from uuid import uuid4

import numpy as np
import pandas as pd
import uvicorn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.main import BUNDLE, create_app
from scripts.predict import predict


def check(url):
    client = build_opener(ProxyHandler({}))

    def call(path, body=None, status=200):
        data = json.dumps(body).encode() if body is not None else None
        req = Request(url + path, data, {"Content-Type": "application/json"})
        try:
            response = client.open(req, timeout=30)
        except HTTPError as error:
            response = error
        with response:
            assert response.status == status, (path, response.status, response.read()[:250])
            return json.load(response)

    assert call("/health")["model_loaded"]
    assert len(call("/model/info")["features"]) == 42
    assert call("/metrics") == json.loads((BUNDLE / "evaluation.json").read_text())
    assert len(call("/openapi.json")["components"]["schemas"]["Flow"]["required"]) == 42
    flow = call("/sample/example")
    assert call("/history") == []
    for invalid in [dict(flow, dur=-1), dict(flow, dur=float("nan")), dict(flow, proto=" "),
                    dict(flow, sttl=256), dict(flow, label=1), dict(flow, spkts=1.5),
                    dict(flow, spkts=True), {"dur": 0.1}]:
        call("/predict", invalid, 422)
    for invalid in [[], [flow, {}], [flow] * 1001]:
        call("/predict/batch", invalid, 422)
    assert call("/history") == []

    expected = predict(BUNDLE / "example.csv", BUNDLE).to_dict("records")[0]
    assert call("/predict", flow) == expected
    batch = call("/predict/batch", [dict(flow, state="NEW"), flow])
    assert batch[0]["unknown_category"] and batch[1] == dict(expected, record=2)
    history = call("/history?limit=2")
    assert len(history) == 2 and history[1]["unknown_category"] and "proto" not in history[0]
    call("/history?limit=0", status=422)
    print("Validation, sample prediction and history passed", flush=True)

    for label, value in [("normal", 0), ("attack", 1)]:
        sample = call("/sample/random?label=" + label)
        assert sample["actual_label"] == value and len(sample["flow"]) == 42
        call("/predict", sample["flow"])

    # Check both input order and numerical parity against the Phase 6 results.
    fields = call("/model/info")["features"]
    raw = pd.read_csv(ROOT / "data/raw/test.csv")
    scores = pd.read_csv(ROOT / "data/processed/test_predictions.csv")
    indices = raw.sample(1000, random_state=42).index
    records = raw.loc[indices, fields[::-1]].to_dict("records")
    predictions = call("/predict/batch", records)
    assert [p["record"] for p in predictions] == list(range(1, 1001))
    np.testing.assert_allclose([p["attack_score"] for p in predictions],
                               scores.loc[indices, "score"], atol=1e-12, rtol=0)
    assert len(call("/history?limit=1000")) == 1000
    print("Phase 8 checks passed. All 1,000 batch scores match.")


if __name__ == "__main__":
    database = ROOT / "backend" / f"check-{uuid4().hex}.sqlite3"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(create_app(database=database), log_level="error"))
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 15
            while not server.started:
                if time.monotonic() > deadline or not thread.is_alive():
                    raise RuntimeError("Test server failed to start")
                time.sleep(.05)
            check(f"http://127.0.0.1:{sock.getsockname()[1]}")
        finally:
            server.should_exit = True
            thread.join(10)
            database.unlink(missing_ok=True)
