"""Leakage trap, expanding backtest, and Leave-4-Stations-Out assertions."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))


def test_copollutant_leakage_inflates_metrics() -> None:
    la = METRICS["benchmark"]["leakage_audit"]
    assert la["roc_inflation_vs_clean_irls"] > 0.02
    assert la["pr_inflation_vs_clean_irls"] > 0.05


def test_clean_gbt_beats_persistence_and_meteo_only() -> None:
    m = METRICS["benchmark"]["models"]
    assert m["causal_6h_gbt_platt"]["roc_auc"] > m["persistence_t0"]["roc_auc"]
    assert m["causal_6h_gbt_platt"]["roc_auc"] > m["meteorology_only_irls"]["roc_auc"]
    assert m["causal_6h_gbt_platt"]["roc_auc"] > 0.85


def test_backtest_and_spatial_leave4out_populated() -> None:
    bt = METRICS["benchmark"]["expanding_backtest"]
    assert [r["period"] for r in bt] == ["2014", "2015", "2016-2017"]
    sp = METRICS["benchmark"]["spatial_leave4out"]
    assert len(sp["by_suburban_station"]) == 4
    assert sp["suburban_local_platt"]["roc_auc"] > 0.80
