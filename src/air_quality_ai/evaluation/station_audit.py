"""12-station spatial equity audit and Equal-FPR threshold mitigation."""

from __future__ import annotations

from typing import Any

import numpy as np

from air_quality_ai.data.ingest import AirQualityArrays
from air_quality_ai.evaluation.benchmark import FittedBundle
from air_quality_ai.models.calibration import binary_metrics


def _verdict(delta_fpr_pp: float) -> str:
    if delta_fpr_pp <= 5.0:
        return "PASS"
    if delta_fpr_pp <= 10.0:
        return "REVIEW_REQUIRED"
    return "FAIL"


def _find_equal_fpr_threshold(p_neg: np.ndarray, target_fpr: float) -> float:
    if len(p_neg) == 0:
        return 0.5
    q = float(np.clip(1.0 - target_fpr, 0.01, 0.999))
    return float(np.quantile(p_neg, q))


def run_station_equity_audit(data: AirQualityArrays, bundle: FittedBundle) -> dict[str, Any]:
    """Audit FPR/TPR disparity across all 12 monitoring stations + Equal-FPR fix."""
    ca = data.split == "cal"
    te = data.split == "test"

    y_ca, st_ca = data.y[ca], data.station[ca]
    y_te, st_te, zn_te = data.y[te], data.station[te], data.zone[te]
    p_ca = bundle.p_cal_gbt_platt
    p_te = bundle.p_test_gbt_platt

    global_thr = 0.25
    target_fpr = float((p_ca[y_ca == 0] >= global_thr).mean())

    stations_out: list[dict[str, Any]] = []
    mitigated_preds = np.zeros_like(y_te)
    for st in sorted(set(st_te.tolist())):
        m_ca = st_ca == st
        m_te = st_te == st
        zone = str(zn_te[m_te][0])

        raw_m = binary_metrics(y_te[m_te], p_te[m_te], threshold=global_thr)
        eq_thr = _find_equal_fpr_threshold(p_ca[m_ca & (y_ca == 0)], target_fpr)
        mit_pred = (p_te[m_te] >= eq_thr).astype(np.int32)
        mitigated_preds[m_te] = mit_pred

        y_s = y_te[m_te]
        tp = int(((mit_pred == 1) & (y_s == 1)).sum())
        fp = int(((mit_pred == 1) & (y_s == 0)).sum())
        fn = int(((mit_pred == 0) & (y_s == 1)).sum())
        tn = int(((mit_pred == 0) & (y_s == 0)).sum())
        mit_tpr = tp / max(tp + fn, 1)
        mit_fpr = fp / max(fp + tn, 1)

        stations_out.append(
            {
                "station": st,
                "zone": zone,
                "test_rows": int(m_te.sum()),
                "prevalence_pct": round(100.0 * float(y_s.mean()), 2),
                "raw_fpr_pct": round(100.0 * raw_m["fpr"], 2),
                "raw_tpr_pct": round(100.0 * raw_m["tpr"], 2),
                "roc_auc": raw_m["roc_auc"],
                "equal_fpr_threshold": round(float(eq_thr), 4),
                "mit_fpr_pct": round(100.0 * float(mit_fpr), 2),
                "mit_tpr_pct": round(100.0 * float(mit_tpr), 2),
            }
        )

    raw_fprs = [s["raw_fpr_pct"] for s in stations_out]
    raw_tprs = [s["raw_tpr_pct"] for s in stations_out]
    mit_fprs = [s["mit_fpr_pct"] for s in stations_out]
    mit_tprs = [s["mit_tpr_pct"] for s in stations_out]

    raw_dfpr = round(float(max(raw_fprs) - min(raw_fprs)), 2)
    raw_dtpr = round(float(max(raw_tprs) - min(raw_tprs)), 2)
    mit_dfpr = round(float(max(mit_fprs) - min(mit_fprs)), 2)
    mit_dtpr = round(float(max(mit_tprs) - min(mit_tprs)), 2)

    # Zone summary (urban vs suburban)
    zone_summary: dict[str, dict[str, float]] = {}
    for zn in ("urban", "suburban"):
        zs = [s for s in stations_out if s["zone"] == zn]
        zone_summary[zn] = {
            "stations": len(zs),
            "mean_prevalence_pct": round(float(np.mean([x["prevalence_pct"] for x in zs])), 2),
            "mean_raw_fpr_pct": round(float(np.mean([x["raw_fpr_pct"] for x in zs])), 2),
            "mean_raw_tpr_pct": round(float(np.mean([x["raw_tpr_pct"] for x in zs])), 2),
            "mean_mit_fpr_pct": round(float(np.mean([x["mit_fpr_pct"] for x in zs])), 2),
            "mean_mit_tpr_pct": round(float(np.mean([x["mit_tpr_pct"] for x in zs])), 2),
        }

    return {
        "global_threshold": global_thr,
        "target_cal_fpr_pct": round(100.0 * target_fpr, 2),
        "raw_delta_fpr_pp": raw_dfpr,
        "raw_delta_tpr_pp": raw_dtpr,
        "raw_verdict": _verdict(raw_dfpr),
        "mit_delta_fpr_pp": mit_dfpr,
        "mit_delta_tpr_pp": mit_dtpr,
        "mit_verdict": _verdict(mit_dfpr),
        "delta_fpr_reduction_pp": round(raw_dfpr - mit_dfpr, 2),
        "zone_summary": zone_summary,
        "stations": stations_out,
    }
