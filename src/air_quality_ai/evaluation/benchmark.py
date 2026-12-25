"""Benchmarking, calibration, expanding backtest, and Leave-4-Stations-Out shift."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from air_quality_ai.config import CONFORMAL_ALPHA, RED_ALERT_THRESHOLD_UG_M3
from air_quality_ai.data.ingest import AirQualityArrays
from air_quality_ai.models.calibration import (
    IsotonicPAVACalibrator,
    PlattCalibrator,
    binary_metrics,
    reliability_bins,
)
from air_quality_ai.models.conformal import SplitConformalClassifier
from air_quality_ai.models.gbt import FastBinnedGBTClassifier
from air_quality_ai.models.logistic import IRLSLogisticRegression
from air_quality_ai.models.preprocessing import RobustAirScaler


@dataclass
class FittedBundle:
    """Artifacts needed for economics, equity, explainability, and serving."""

    scaler_clean: RobustAirScaler
    irls_clean: IRLSLogisticRegression
    gbt_clean: FastBinnedGBTClassifier
    platt_gbt: PlattCalibrator
    pava_gbt: IsotonicPAVACalibrator
    conf_marginal: SplitConformalClassifier
    conf_mondrian: SplitConformalClassifier
    p_cal_gbt_platt: np.ndarray
    p_test_gbt_raw: np.ndarray
    p_test_gbt_platt: np.ndarray
    p_test_gbt_pava: np.ndarray
    p_test_irls_platt: np.ndarray
    p_test_leak: np.ndarray
    p_test_persistence: np.ndarray
    p_test_meteo: np.ndarray
    results: dict[str, Any]


def _persistence_prob(pm25_t0: np.ndarray) -> np.ndarray:
    """Smooth monotone baseline probability from current PM2.5 reading."""
    z = (pm25_t0 - RED_ALERT_THRESHOLD_UG_M3) / 45.0
    return 1.0 / (1.0 + np.exp(-np.clip(z, -20.0, 20.0)))


def run_benchmark(data: AirQualityArrays) -> FittedBundle:
    """Run 5-model benchmark, calibration, conformal sets, backtest, and spatial shift."""
    tr = data.split == "train"
    ca = data.split == "cal"
    te = data.split == "test"

    y_tr, y_ca, y_te = data.y[tr], data.y[ca], data.y[te]

    # 1. Leakage trap: includes same-hour future co-pollutants (pm10_t6, co_t6, no2_t6)
    sc_leak = RobustAirScaler().fit(data.X_leak[tr])
    m_leak = IRLSLogisticRegression(l2=2.0).fit(sc_leak.transform(data.X_leak[tr]), y_tr)
    p_leak_te = m_leak.predict_proba(sc_leak.transform(data.X_leak[te]))

    # 2. Persistence baseline (t0 PM2.5)
    p_pers_te = _persistence_prob(data.pm25_t0[te])

    # 3. Meteorology-only IRLS (sensor-outage fallback)
    sc_met = RobustAirScaler().fit(data.X_meteo[tr])
    m_met = IRLSLogisticRegression(l2=2.0).fit(sc_met.transform(data.X_meteo[tr]), y_tr)
    p_met_te = m_met.predict_proba(sc_met.transform(data.X_meteo[te]))

    # 4. Causal t+6h IRLS (clean)
    sc_clean = RobustAirScaler().fit(data.X_clean[tr])
    X_tr_z = sc_clean.transform(data.X_clean[tr])
    X_ca_z = sc_clean.transform(data.X_clean[ca])
    X_te_z = sc_clean.transform(data.X_clean[te])

    irls_clean = IRLSLogisticRegression(l2=2.0).fit(X_tr_z, y_tr)
    p_irls_ca = irls_clean.predict_proba(X_ca_z)
    p_irls_te_raw = irls_clean.predict_proba(X_te_z)
    platt_irls = PlattCalibrator().fit(p_irls_ca, y_ca)
    p_irls_te = platt_irls.transform(p_irls_te_raw)

    # 5. Causal t+6h GBT (clean, fast binned pure NumPy)
    gbt_clean = FastBinnedGBTClassifier(
        n_estimators=55,
        learning_rate=0.10,
        max_depth=3,
        n_bins=48,
        min_samples_leaf=200,
        reg_lambda=5.0,
        subsample=0.25,
        seed=2026,
    ).fit(data.X_clean[tr], y_tr)
    p_gbt_ca_raw = gbt_clean.predict_proba(data.X_clean[ca])
    p_gbt_te_raw = gbt_clean.predict_proba(data.X_clean[te])

    platt_gbt = PlattCalibrator().fit(p_gbt_ca_raw, y_ca)
    pava_gbt = IsotonicPAVACalibrator(n_quantiles=120).fit(p_gbt_ca_raw, y_ca)

    p_gbt_ca_platt = platt_gbt.transform(p_gbt_ca_raw)
    p_gbt_te_platt = platt_gbt.transform(p_gbt_te_raw)
    p_gbt_te_pava = pava_gbt.transform(p_gbt_te_raw)

    # Split conformal (Marginal vs Mondrian class-conditional) on calibrated GBT
    conf_marginal = SplitConformalClassifier(alpha=CONFORMAL_ALPHA, mondrian=False).fit(
        p_gbt_ca_platt, y_ca
    )
    conf_mondrian = SplitConformalClassifier(alpha=CONFORMAL_ALPHA, mondrian=True).fit(
        p_gbt_ca_platt, y_ca
    )

    m_leak_res = binary_metrics(y_te, p_leak_te)
    m_pers_res = binary_metrics(y_te, p_pers_te)
    m_met_res = binary_metrics(y_te, p_met_te)
    m_irls_res = binary_metrics(y_te, p_irls_te)
    m_gbt_raw_res = binary_metrics(y_te, p_gbt_te_raw)
    m_gbt_platt_res = binary_metrics(y_te, p_gbt_te_platt)
    m_gbt_pava_res = binary_metrics(y_te, p_gbt_te_pava)

    # Seasonal performance on test set (Winter Nov-Feb vs Non-Winter Mar-Oct)
    mo_te = data.month[te]
    winter_mask = np.isin(mo_te, [11, 12, 1, 2])
    seasonal = {
        "winter_nov_feb": {
            "rows": int(winter_mask.sum()),
            "prevalence_pct": round(100.0 * float(y_te[winter_mask].mean()), 2),
            "gbt_platt": binary_metrics(y_te[winter_mask], p_gbt_te_platt[winter_mask]),
        },
        "non_winter_mar_oct": {
            "rows": int((~winter_mask).sum()),
            "prevalence_pct": round(100.0 * float(y_te[~winter_mask].mean()), 2),
            "gbt_platt": binary_metrics(y_te[~winter_mask], p_gbt_te_platt[~winter_mask]),
        },
    }

    # 3-period expanding temporal backtest: 2014, 2015, 2016-2017
    backtest: list[dict[str, Any]] = []
    for label, tr_m, te_m in (
        ("2014", data.year == 2013, data.year == 2014),
        ("2015", data.year <= 2014, data.year == 2015),
        ("2016-2017", data.year <= 2015, data.year >= 2016),
    ):
        g_bt = FastBinnedGBTClassifier(
            n_estimators=45,
            learning_rate=0.10,
            max_depth=3,
            n_bins=48,
            min_samples_leaf=200,
            reg_lambda=5.0,
            subsample=0.25,
            seed=2026,
        ).fit(data.X_clean[tr_m], data.y[tr_m])
        pb = g_bt.predict_proba(data.X_clean[te_m])
        bm = binary_metrics(data.y[te_m], pb)
        bm["period"] = label
        bm["train_rows"] = int(tr_m.sum())
        bm["test_rows"] = int(te_m.sum())
        bm["prevalence_pct"] = round(100.0 * float(data.y[te_m].mean()), 2)
        backtest.append(bm)

    # Leave-4-Stations-Out spatial generalization: train on 8 Urban -> test on 4 Suburban
    u_tr = (data.zone == "urban") & (data.year <= 2015)
    u_ca = (data.zone == "urban") & (data.year == 2016) & (data.month <= 6)
    s_te = (data.zone == "suburban") & ((data.year == 2016) & (data.month >= 7) | (data.year == 2017))
    s_cal = (data.zone == "suburban") & (data.year == 2016) & (data.month <= 6)

    g_urb = FastBinnedGBTClassifier(
        n_estimators=45,
        learning_rate=0.10,
        max_depth=3,
        n_bins=48,
        min_samples_leaf=200,
        reg_lambda=5.0,
        subsample=0.25,
        seed=2026,
    ).fit(data.X_clean[u_tr], data.y[u_tr])
    p_s_raw = g_urb.predict_proba(data.X_clean[s_te])
    p_u_cal = g_urb.predict_proba(data.X_clean[u_ca])
    platt_u = PlattCalibrator().fit(p_u_cal, data.y[u_ca])
    p_s_u_platt = platt_u.transform(p_s_raw)
    platt_s = PlattCalibrator().fit(g_urb.predict_proba(data.X_clean[s_cal]), data.y[s_cal])
    p_s_local_platt = platt_s.transform(p_s_raw)

    # Also evaluate urban-only test set with the same urban-trained model
    u_te = (data.zone == "urban") & ((data.year == 2016) & (data.month >= 7) | (data.year == 2017))
    p_u_te_platt = platt_u.transform(g_urb.predict_proba(data.X_clean[u_te]))

    m_s_raw = binary_metrics(data.y[s_te], p_s_raw)
    m_s_uplatt = binary_metrics(data.y[s_te], p_s_u_platt)
    m_s_lplatt = binary_metrics(data.y[s_te], p_s_local_platt)
    m_u_te = binary_metrics(data.y[u_te], p_u_te_platt)

    # Suburban ECE reduction via local Platt adaptation
    ece_red_pct = (
        round(100.0 * (m_s_raw["ece"] - m_s_lplatt["ece"]) / max(m_s_raw["ece"], 1e-6), 1)
    )
    spatial_shift = {
        "urban_train_rows": int(u_tr.sum()),
        "urban_test": m_u_te,
        "suburban_raw": m_s_raw,
        "suburban_urban_platt": m_s_uplatt,
        "suburban_local_platt": m_s_lplatt,
        "suburban_prevalence_pct": round(100.0 * float(data.y[s_te].mean()), 2),
        "urban_prevalence_pct": round(100.0 * float(data.y[u_te].mean()), 2),
        "suburban_roc_gap": round(m_s_lplatt["roc_auc"] - m_u_te["roc_auc"], 4),
        "suburban_local_platt_ece_change_pct": ece_red_pct,
        "by_suburban_station": {},
    }
    for st in sorted(set(data.station[s_te].tolist())):
        sm = data.station[s_te] == st
        spatial_shift["by_suburban_station"][st] = binary_metrics(data.y[s_te][sm], p_s_local_platt[sm])

    leakage_inflation_roc = round(m_leak_res["roc_auc"] - m_irls_res["roc_auc"], 4)
    leakage_inflation_pr = round(m_leak_res["pr_auc"] - m_irls_res["pr_auc"], 4)

    results: dict[str, Any] = {
        "models": {
            "same_hour_copollutant_trap": m_leak_res,
            "persistence_t0": m_pers_res,
            "meteorology_only_irls": m_met_res,
            "causal_6h_irls_clean": m_irls_res,
            "causal_6h_gbt_raw": m_gbt_raw_res,
            "causal_6h_gbt_platt": m_gbt_platt_res,
            "causal_6h_gbt_pava": m_gbt_pava_res,
        },
        "leakage_audit": {
            "trap_features": ["pm10_t6", "co_t6", "no2_t6"],
            "roc_inflation_vs_clean_irls": leakage_inflation_roc,
            "pr_inflation_vs_clean_irls": leakage_inflation_pr,
            "description": (
                "Same-hour co-pollutants at t+6h inflate apparent forecast skill "
                "because PM10, CO, and NO2 co-vary with target PM2.5(t+6h) during "
                "thermal inversions and are unavailable at issuance time t0."
            ),
        },
        "calibration_curves": {
            "raw": reliability_bins(y_te, p_gbt_te_raw, n_bins=10),
            "platt": reliability_bins(y_te, p_gbt_te_platt, n_bins=10),
            "pava": reliability_bins(y_te, p_gbt_te_pava, n_bins=10),
        },
        "conformal": {
            "marginal": conf_marginal.evaluate(p_gbt_te_platt, y_te),
            "mondrian": conf_mondrian.evaluate(p_gbt_te_platt, y_te),
            "by_zone_mondrian": {},
        },
        "seasonal": seasonal,
        "expanding_backtest": backtest,
        "spatial_leave4out": spatial_shift,
    }
    for zn in ("urban", "suburban"):
        zm = data.zone[te] == zn
        results["conformal"]["by_zone_mondrian"][zn] = conf_mondrian.evaluate(
            p_gbt_te_platt[zm], y_te[zm]
        )

    return FittedBundle(
        scaler_clean=sc_clean,
        irls_clean=irls_clean,
        gbt_clean=gbt_clean,
        platt_gbt=platt_gbt,
        pava_gbt=pava_gbt,
        conf_marginal=conf_marginal,
        conf_mondrian=conf_mondrian,
        p_cal_gbt_platt=p_gbt_ca_platt,
        p_test_gbt_raw=p_gbt_te_raw,
        p_test_gbt_platt=p_gbt_te_platt,
        p_test_gbt_pava=p_gbt_te_pava,
        p_test_irls_platt=p_irls_te,
        p_test_leak=p_leak_te,
        p_test_persistence=p_pers_te,
        p_test_meteo=p_met_te,
        results=results,
    )
