"""Health economics, Mondrian coverage, and 12-station equity tests."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))


def test_mondrian_beats_marginal_minority_coverage() -> None:
    c = METRICS["benchmark"]["conformal"]
    assert c["mondrian"]["coverage_y1"] >= 0.85
    assert c["mondrian"]["coverage_y1"] >= c["marginal"]["coverage_y1"]


def test_health_economics_policies_reduce_cost_vs_no_warning() -> None:
    ec = METRICS["health_economics"]
    assert "ilustrativas" in ec["illustrative_disclaimer"].lower()
    base = ec["policies"]["no_warning"]["total_cost_eur"]
    assert ec["policies"]["gbt_bayes_optimal"]["total_cost_eur"] < base
    assert ec["policies"]["mondrian_hitl"]["total_cost_eur"] < base
    assert len(ec["threshold_sweep"]) == 17


def test_station_equity_mitigation_reduces_delta_fpr() -> None:
    eq = METRICS["station_equity"]
    assert len(eq["stations"]) == 12
    assert eq["mit_delta_fpr_pp"] <= eq["raw_delta_fpr_pp"]
    assert eq["raw_verdict"] in {"PASS", "REVIEW_REQUIRED", "FAIL"}
    assert eq["mit_verdict"] in {"PASS", "REVIEW_REQUIRED", "FAIL"}
