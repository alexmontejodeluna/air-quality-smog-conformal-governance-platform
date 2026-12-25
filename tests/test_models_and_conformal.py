"""Unit tests for pure-NumPy models, calibration, and split conformal sets."""

from __future__ import annotations

import numpy as np

from air_quality_ai.models.calibration import IsotonicPAVACalibrator, PlattCalibrator, roc_auc_score
from air_quality_ai.models.conformal import SplitConformalClassifier
from air_quality_ai.models.gbt import FastBinnedGBTClassifier
from air_quality_ai.models.logistic import IRLSLogisticRegression
from air_quality_ai.models.preprocessing import RobustAirScaler


def test_scaler_and_irls_separate_synthetic_unit_fixture() -> None:
    rng = np.random.default_rng(7)
    X = rng.normal(size=(400, 3))
    y = (X[:, 0] + 0.8 * X[:, 1] > 0.2).astype(np.int32)
    Xz = RobustAirScaler().fit_transform(X)
    clf = IRLSLogisticRegression(l2=1.0).fit(Xz, y)
    p = clf.predict_proba(Xz)
    assert roc_auc_score(y, p) > 0.98


def test_fast_binned_gbt_learns_nonlinear_pattern() -> None:
    rng = np.random.default_rng(11)
    X = rng.normal(size=(600, 4)).astype(np.float32)
    y = ((X[:, 0] > 0.0) ^ (X[:, 1] > 0.0)).astype(np.int32)
    clf = FastBinnedGBTClassifier(
        n_estimators=30, max_depth=3, n_bins=24, min_samples_leaf=20, subsample=1.0, seed=11
    ).fit(X, y)
    assert roc_auc_score(y, clf.predict_proba(X)) > 0.90


def test_platt_and_pava_preserve_unit_interval() -> None:
    rng = np.random.default_rng(19)
    p = rng.uniform(0.01, 0.99, size=500)
    y = (rng.uniform(size=500) < p).astype(np.int32)
    pp = PlattCalibrator().fit(p, y).transform(p)
    pv = IsotonicPAVACalibrator(n_quantiles=40).fit(p, y).transform(p)
    assert np.all((pp >= 0.0) & (pp <= 1.0))
    assert np.all((pv >= 0.0) & (pv <= 1.0))


def test_mondrian_conformal_achieves_class_coverage() -> None:
    rng = np.random.default_rng(23)
    p = np.concatenate([rng.beta(1.5, 8.0, 900), rng.beta(6.0, 2.0, 100)])
    y = np.concatenate([np.zeros(900, dtype=np.int32), np.ones(100, dtype=np.int32)])
    cf = SplitConformalClassifier(alpha=0.10, mondrian=True).fit(p[:500], y[:500])
    # Fit on stratified half
    idx_cal = np.r_[0:450, 900:950]
    idx_te = np.r_[450:900, 950:1000]
    cf.fit(p[idx_cal], y[idx_cal])
    res = cf.evaluate(p[idx_te], y[idx_te])
    assert res["coverage_y0"] >= 0.80
    assert res["coverage_y1"] >= 0.80
