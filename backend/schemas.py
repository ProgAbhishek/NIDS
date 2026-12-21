"""Use the bundle's feature list to keep Swagger and input validation in sync."""
from typing import Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, create_model


def flow_schema(schema, example):
    fields = {}
    for name in schema["features"]:
        if name in schema["categories"]:
            fields[name] = (str, Field(min_length=1, max_length=64))
        elif name in schema["integers"]:
            fields[name] = (int, Field(ge=0, le=schema["limits"].get(name, 2**63 - 1)))
        else:
            fields[name] = (float, Field(ge=0, le=float(np.finfo(np.float32).max)))

    # Reject typos and answer columns such as label rather than silently ignoring them.
    config = ConfigDict(strict=True, extra="forbid", str_strip_whitespace=True,
                        allow_inf_nan=False, json_schema_extra={"examples": [example]})
    return create_model("Flow", __config__=config, **fields)


class Prediction(BaseModel):
    record: int
    attack_score: float
    prediction: Literal["Normal", "Attack"]
    unknown_category: bool
