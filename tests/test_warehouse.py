"""Warehouse integrity tests against saved metrics.json."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))


def test_zero_synthetic_rows_and_bronze_count() -> None:
    assert METRICS["synthetic_rows"] == 0
    assert METRICS["dataset"]["bronze_rows"] == 420_768
    assert METRICS["dataset"]["quarantined_missing_pm25"] == 8_739


def test_all_eight_sql_assertions_pass() -> None:
    assert len(METRICS["sql_assertions"]) == 8
    assert all(a["passed"] for a in METRICS["sql_assertions"])


def test_twelve_stations_partitioned_urban_suburban() -> None:
    ds = METRICS["dataset"]
    assert len(ds["stations"]) == 12
    assert len(ds["urban_stations"]) == 8
    assert len(ds["suburban_stations"]) == 4
    assert all(s["total_rows"] == 35_064 for s in ds["stations"])


def test_chronological_splits_cover_gold_rows() -> None:
    sp = METRICS["dataset"]["splits"]
    total = sp["train"]["rows"] + sp["cal"]["rows"] + sp["test"]["rows"]
    assert total == METRICS["dataset"]["gold_causal_rows"]
    assert total > 370_000
