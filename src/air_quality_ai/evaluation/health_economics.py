"""Illustrative EU AQD 2024/2881 & WHO AQG health-economics policy simulation."""

from __future__ import annotations

from typing import Any

import numpy as np

from air_quality_ai.config import (
    FN_EXPOSURE_COST_EUR_PER_H,
    FP_MITIGATION_COST_EUR_PER_H,
    HITL_CATCH_RATE,
    HITL_FP_CONFIRM_RATE,
    HITL_REVIEW_COST_EUR_PER_H,
)
from air_quality_ai.evaluation.benchmark import FittedBundle


def _cost_breakdown(
    y: np.ndarray,
    alert_direct: np.ndarray,
    hitl_band: np.ndarray | None = None,
) -> dict[str, Any]:
    y_i = np.asarray(y, dtype=np.int32)
    dir_b = np.asarray(alert_direct, dtype=bool)
    hitl_b = np.zeros_like(dir_b) if hitl_band is None else np.asarray(hitl_band, dtype=bool)
    hitl_b = hitl_b & (~dir_b)

    tp_dir = int((dir_b & (y_i == 1)).sum())
    fp_dir = int((dir_b & (y_i == 0)).sum())
    tp_h = int((hitl_b & (y_i == 1)).sum())
    fp_h = int((hitl_b & (y_i == 0)).sum())
    no_act_pos = int((~(dir_b | hitl_b) & (y_i == 1)).sum())

    # Expected counts under HITL duty-officer review
    caught_pos = tp_dir + HITL_CATCH_RATE * tp_h
    missed_pos = no_act_pos + (1.0 - HITL_CATCH_RATE) * tp_h
    false_alerts = fp_dir + HITL_FP_CONFIRM_RATE * fp_h
    n_hitl = int(hitl_b.sum())

    fn_cost = missed_pos * FN_EXPOSURE_COST_EUR_PER_H
    fp_cost = false_alerts * FP_MITIGATION_COST_EUR_PER_H
    hitl_cost = n_hitl * HITL_REVIEW_COST_EUR_PER_H
    total_cost = fn_cost + fp_cost + hitl_cost
    total_pos = max(int(y_i.sum()), 1)

    return {
        "total_cost_eur": round(float(total_cost), 0),
        "fn_cost_eur": round(float(fn_cost), 0),
        "fp_cost_eur": round(float(fp_cost), 0),
        "hitl_cost_eur": round(float(hitl_cost), 0),
        "catch_rate_pct": round(100.0 * caught_pos / total_pos, 2),
        "missed_hours": round(float(missed_pos), 1),
        "false_alert_hours": round(float(false_alerts), 1),
        "hitl_hours": n_hitl,
        "direct_alert_hours": int(dir_b.sum()),
        "hitl_pct": round(100.0 * n_hitl / len(y_i), 2),
    }


def run_health_economics(y_test: np.ndarray, bundle: FittedBundle) -> dict[str, Any]:
    """Compare 5 deployable Red Alert dispatch policies + probability threshold sweep."""
    p = bundle.p_test_gbt_platt
    in_0, in_1 = bundle.conf_mondrian.predict_sets(p)

    # Optimal Bayes cost threshold for binary action without abstention: c_fp / (c_fp + c_fn)
    bayes_thr = FP_MITIGATION_COST_EUR_PER_H / (
        FP_MITIGATION_COST_EUR_PER_H + FN_EXPOSURE_COST_EUR_PER_H
    )

    # 1. No early warning (status quo baseline)
    pol_none = _cost_breakdown(y_test, np.zeros_like(y_test, dtype=bool))
    # 2. Always mitigate (100% alert)
    pol_all = _cost_breakdown(y_test, np.ones_like(y_test, dtype=bool))
    # 3. Persistence threshold (p_pers >= 0.5)
    pol_pers = _cost_breakdown(y_test, bundle.p_test_persistence >= 0.5)
    # 4. Fixed GBT threshold (p >= 0.50)
    pol_gbt50 = _cost_breakdown(y_test, p >= 0.50)
    # 5. Cost-optimal GBT threshold (Bayes ~0.104)
    pol_bayes = _cost_breakdown(y_test, p >= bayes_thr)
    # 6. Mondrian Conformal + Duty-Officer HITL ({1} direct alert, {0,1} HITL review)
    direct_conf = in_1 & (~in_0)
    hitl_conf = in_1 & in_0
    pol_mondrian = _cost_breakdown(y_test, direct_conf, hitl_conf)

    # Threshold sweep for cost curve
    sweep = []
    for thr in np.linspace(0.05, 0.85, 17):
        res = _cost_breakdown(y_test, p >= thr)
        sweep.append(
            {
                "threshold": round(float(thr), 2),
                "total_cost_eur": res["total_cost_eur"],
                "catch_rate_pct": res["catch_rate_pct"],
                "false_alert_hours": res["false_alert_hours"],
            }
        )

    base_cost = pol_none["total_cost_eur"]
    policies = {
        "no_warning": pol_none,
        "always_mitigate": pol_all,
        "persistence_t0": pol_pers,
        "gbt_thr_050": pol_gbt50,
        "gbt_bayes_optimal": pol_bayes,
        "mondrian_hitl": pol_mondrian,
    }
    for k, v in policies.items():
        v["savings_vs_none_pct"] = round(100.0 * (base_cost - v["total_cost_eur"]) / base_cost, 2)
        v["savings_vs_none_eur"] = round(base_cost - v["total_cost_eur"], 0)

    return {
        "illustrative_disclaimer": (
            "Tarifas operativas ilustrativas alineadas con la filosofia preventiva de la "
            "Directiva (UE) 2024/2881 y las guias OMS AQG; no representan liquidaciones oficiales."
        ),
        "assumptions": {
            "fn_exposure_cost_eur_per_h": FN_EXPOSURE_COST_EUR_PER_H,
            "fp_mitigation_cost_eur_per_h": FP_MITIGATION_COST_EUR_PER_H,
            "hitl_review_cost_eur_per_h": HITL_REVIEW_COST_EUR_PER_H,
            "hitl_catch_rate": HITL_CATCH_RATE,
            "hitl_fp_confirm_rate": HITL_FP_CONFIRM_RATE,
            "bayes_optimal_threshold": round(float(bayes_thr), 4),
            "test_hours": int(len(y_test)),
            "test_red_alert_hours": int(y_test.sum()),
        },
        "policies": policies,
        "threshold_sweep": sweep,
    }
