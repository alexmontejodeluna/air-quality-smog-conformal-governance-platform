"""Permutation feature importance and exact Ridge/IRLS log-odds waterfall."""

from __future__ import annotations

from typing import Any

import numpy as np

from air_quality_ai.config import CLEAN_FEATURES, CLEAN_LABELS_ES, SEVERE_SMOG_THRESHOLD_UG_M3
from air_quality_ai.data.ingest import AirQualityArrays
from air_quality_ai.evaluation.benchmark import FittedBundle
from air_quality_ai.models.calibration import roc_auc_score


def run_explainability(
    data: AirQualityArrays,
    bundle: FittedBundle,
    n_perm_sample: int = 10_000,
    seed: int = 2026,
) -> dict[str, Any]:
    """Compute Top-10 permutation importance (GBT) and local log-odds waterfall."""
    te = data.split == "test"
    X_te = data.X_clean[te]
    y_te = data.y[te]
    pm6_te = data.pm25_t6[te]
    mo_te = data.month[te]
    st_te = data.station[te]
    ts_te = data.timestamp[te]

    rng = np.random.default_rng(seed)
    n_s = min(n_perm_sample, len(y_te))
    idx = rng.choice(len(y_te), size=n_s, replace=False)
    Xs = X_te[idx].copy()
    ys = y_te[idx]

    base_p = bundle.platt_gbt.transform(bundle.gbt_clean.predict_proba(Xs))
    base_auc = roc_auc_score(ys, base_p)

    perm_rows: list[dict[str, Any]] = []
    for j, (feat, label) in enumerate(zip(CLEAN_FEATURES, CLEAN_LABELS_ES)):
        Xp = Xs.copy()
        Xp[:, j] = rng.permutation(Xp[:, j])
        pp = bundle.platt_gbt.transform(bundle.gbt_clean.predict_proba(Xp))
        drop = float(base_auc - roc_auc_score(ys, pp))
        perm_rows.append(
            {
                "feature": feat,
                "label_es": label,
                "roc_auc_drop": round(drop, 5),
            }
        )
    perm_rows.sort(key=lambda x: x["roc_auc_drop"], reverse=True)

    # Select 1 real winter severe-smog Red Alert episode (PM2.5(t+6h) >= 250 ug/m3)
    # where PM2.5(t0) is still approaching threshold (informative forecast case)
    winter_severe = np.flatnonzero(
        np.isin(mo_te, [11, 12, 1, 2])
        & (pm6_te >= SEVERE_SMOG_THRESHOLD_UG_M3)
        & (X_te[:, 0] >= 120.0)
        & (X_te[:, 0] <= 260.0)
    )
    if len(winter_severe) == 0:
        winter_severe = np.flatnonzero(pm6_te >= SEVERE_SMOG_THRESHOLD_UG_M3)
    # Pick deterministic high-PM2.5(t+6h) episode (median of sorted candidates)
    cand_sorted = winter_severe[np.argsort(pm6_te[winter_severe])]
    pick = int(cand_sorted[len(cand_sorted) * 3 // 4])

    x_row = X_te[pick]
    xz = bundle.scaler_clean.transform(x_row[None, :])[0]
    assert bundle.irls_clean.coef_ is not None
    contribs = xz * bundle.irls_clean.coef_
    intercept = float(bundle.irls_clean.intercept_)
    p_irls = float(bundle.irls_clean.predict_proba(xz[None, :])[0])
    p_gbt = float(bundle.platt_gbt.transform(bundle.gbt_clean.predict_proba(x_row[None, :]))[0])

    order = np.argsort(-np.abs(contribs))[:10]
    waterfall = [
        {
            "feature": CLEAN_FEATURES[int(j)],
            "label_es": CLEAN_LABELS_ES[int(j)],
            "raw_value": round(float(x_row[int(j)]), 2),
            "log_odds": round(float(contribs[int(j)]), 4),
        }
        for j in order
    ]

    case_record = {
        "station": str(st_te[pick]),
        "timestamp_t0": str(ts_te[pick]),
        "pm25_t0_ug_m3": round(float(x_row[0]), 1),
        "pm25_t6_actual_ug_m3": round(float(pm6_te[pick]), 1),
        "actual_red_alert": int(y_te[pick]),
        "gbt_platt_prob": round(p_gbt, 4),
        "irls_prob": round(p_irls, 4),
        "irls_intercept": round(intercept, 4),
        "irls_total_log_odds": round(float(intercept + contribs.sum()), 4),
        "features": {CLEAN_FEATURES[j]: round(float(x_row[j]), 4) for j in range(len(CLEAN_FEATURES))},
        "waterfall_top10": waterfall,
    }

    return {
        "permutation_sample_size": int(n_s),
        "baseline_roc_auc": round(float(base_auc), 4),
        "permutation_top10": perm_rows[:10],
        "severe_smog_case": case_record,
    }
