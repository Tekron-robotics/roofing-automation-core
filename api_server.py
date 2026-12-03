"""HTTP API for the Tekron roofing calculation engine."""
from typing import Any
from fastapi import FastAPI
from pydantic import BaseModel, Field
import uvicorn

from src.automation_engine import engine

app = FastAPI(
    title="Tekron Robotics Roofing Automation API",
    description="Roof measurement, material estimation, damage scoring, and proposal calculations.",
    version="1.1.0",
)


class Payload(BaseModel):
    task: str = Field(min_length=1)
    input: dict[str, Any] = Field(default_factory=dict)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "tekron-roofing-automation"}


@app.post("/run")
def run_engine(payload: Payload) -> dict[str, Any]:
    data = payload.model_dump() if hasattr(payload, "model_dump") else payload.dict()
    return engine.run(data)


if __name__ == "__main__":
    uvicorn.run("api_server:app", host="0.0.0.0", port=8000)
