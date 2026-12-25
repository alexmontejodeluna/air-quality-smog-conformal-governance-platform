"""FastAPI endpoints and CLI artifact verification tests."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from air_quality_ai.api.app import app

ROOT = Path(__file__).resolve().parents[1]
client = TestClient(app)


def test_health_and_read_endpoints() -> None:
    assert client.get("/health").status_code == 200
    assert client.get("/dataset/summary").json()["bronze_rows"] == 420_768
    assert len(client.get("/dataset/assertions").json()) == 8
    assert client.get("/ledger/verify").json()["valid"] is True
    assert client.get("/equity/stations").status_code == 200
    assert client.get("/models/spatial-shift").status_code == 200


def test_predict_red_alert_with_real_winter_sample() -> None:
    payload = json.loads((ROOT / "examples" / "sample_winter_smog_hour.json").read_text(encoding="utf-8"))
    r = client.post(
        "/predict/red-alert",
        json={"station": payload["station"], "features": payload["features"]},
    )
    assert r.status_code == 200
    body = r.json()
    assert 0.0 <= body["red_alert_prob_t6"] <= 1.0
    assert body["decision"] in {"NO_ALERT", "HITL_DUTY_OFFICER_REVIEW", "DIRECT_RED_ALERT"}


def test_predict_red_alert_rejects_missing_feature() -> None:
    r = client.post("/predict/red-alert", json={"station": "Dongsi", "features": {"pm25_t0": 100.0}})
    assert r.status_code == 422
