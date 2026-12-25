"""FastAPI inference and governance service (15 endpoints)."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from air_quality_ai.config import CLEAN_FEATURES, LEDGER_FILENAME, METRICS_FILENAME, RESULTS_DIR
from air_quality_ai.governance.ledger import AuditLedger

app = FastAPI(
    title="Air Quality Smog Conformal Governance API",
    version="1.0.0",
    description=(
        "API de inferencia causal t+6h, predicción conformal Mondrian, equidad espacial "
        "en 12 estaciones y ledger SHA-256 sobre UCI #501 (420,768 lecturas reales)."
    ),
)

_BASE = Path(__file__).resolve().parents[3]


def _load_json(filename: str) -> dict[str, Any]:
    path = _BASE / RESULTS_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=503, detail=f"Artifact missing: {filename}. Run 'air-ai run' first.")
    return json.loads(path.read_text(encoding="utf-8"))


class ScoreRequest(BaseModel):
    station: str = Field(..., examples=["Dongsi"])
    features: dict[str, float]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": "1.0.0", "author": "Alejandro Montejo de Luna"}


@app.get("/dataset/summary")
def dataset_summary() -> dict[str, Any]:
    return _load_json(METRICS_FILENAME)["dataset"]


@app.get("/dataset/assertions")
def dataset_assertions() -> list[dict[str, Any]]:
    return _load_json(METRICS_FILENAME)["sql_assertions"]


@app.get("/models/benchmark")
def models_benchmark() -> dict[str, Any]:
    return _load_json(METRICS_FILENAME)["benchmark"]["models"]


@app.get("/models/leakage-audit")
def leakage_audit() -> dict[str, Any]:
    return _load_json(METRICS_FILENAME)["benchmark"]["leakage_audit"]


@app.get("/models/backtest")
def models_backtest() -> list[dict[str, Any]]:
    return _load_json(METRICS_FILENAME)["benchmark"]["expanding_backtest"]


@app.get("/models/spatial-shift")
def spatial_shift() -> dict[str, Any]:
    return _load_json(METRICS_FILENAME)["benchmark"]["spatial_leave4out"]


@app.get("/models/seasonal")
def seasonal() -> dict[str, Any]:
    return _load_json(METRICS_FILENAME)["benchmark"]["seasonal"]


@app.get("/conformal/summary")
def conformal_summary() -> dict[str, Any]:
    return _load_json(METRICS_FILENAME)["benchmark"]["conformal"]


@app.get("/economics/policies")
def economics_policies() -> dict[str, Any]:
    return _load_json(METRICS_FILENAME)["health_economics"]


@app.get("/equity/stations")
def equity_stations() -> dict[str, Any]:
    return _load_json(METRICS_FILENAME)["station_equity"]


@app.get("/explain/global")
def explain_global() -> dict[str, Any]:
    ex = _load_json(METRICS_FILENAME)["explainability"]
    return {"permutation_sample_size": ex["permutation_sample_size"], "permutation_top10": ex["permutation_top10"]}


@app.get("/explain/case")
def explain_case() -> dict[str, Any]:
    return _load_json(METRICS_FILENAME)["explainability"]["severe_smog_case"]


@app.get("/ledger/verify")
def ledger_verify() -> dict[str, Any]:
    path = _BASE / RESULTS_DIR / LEDGER_FILENAME
    if not path.exists():
        raise HTTPException(status_code=503, detail="Audit ledger missing.")
    return AuditLedger(path).verify()


@app.post("/predict/red-alert")
def predict_red_alert(req: ScoreRequest) -> dict[str, Any]:
    art = _load_json("serving_model.json")
    missing = [f for f in CLEAN_FEATURES if f not in req.features]
    if missing:
        raise HTTPException(status_code=422, detail=f"Missing features: {missing}")

    x = np.asarray([float(req.features[f]) for f in CLEAN_FEATURES], dtype=np.float64)
    med = np.asarray(art["scaler"]["median"], dtype=np.float64)
    scl = np.asarray(art["scaler"]["scale"], dtype=np.float64)
    clip = float(art["scaler"]["clip"])
    xz = np.clip((x - med) / scl, -clip, clip)

    coef = np.asarray(art["irls"]["coef"], dtype=np.float64)
    intercept = float(art["irls"]["intercept"])
    logit = float(intercept + xz @ coef)
    p = 1.0 / (1.0 + math.exp(-max(-35.0, min(35.0, logit))))

    q0 = float(art["conformal_mondrian"]["q0"])
    q1 = float(art["conformal_mondrian"]["q1"])
    in_0 = p <= q0
    in_1 = (1.0 - p) <= q1
    if in_1 and not in_0:
        decision = "DIRECT_RED_ALERT"
    elif in_1 and in_0:
        decision = "HITL_DUTY_OFFICER_REVIEW"
    else:
        decision = "NO_ALERT"

    eq_thr = art["equal_fpr_thresholds"].get(req.station, 0.25)
    return {
        "station": req.station,
        "red_alert_prob_t6": round(p, 4),
        "log_odds": round(logit, 4),
        "conformal_set": [c for c, inc in ((0, in_0), (1, in_1)) if inc],
        "decision": decision,
        "equal_fpr_station_threshold": round(float(eq_thr), 4),
        "equal_fpr_alert": p >= float(eq_thr),
        "model": "causal_6h_irls_clean (portable artifact)",
    }
