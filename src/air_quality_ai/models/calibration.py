"""Classification metrics, Platt scaling, and isotonic PAVA calibration."""

from __future__ import annotations

import numpy as np


def _safe_logit(p: np.ndarray) -> np.ndarray:
    pc = np.clip(p, 1e-6, 1.0 - 1e-6)
    return np.log(pc / (1.0 - pc))


def _sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -35.0, 35.0)))


def roc_auc_score(y_true: np.ndarray, y_score: np.ndarray) -> float:
    y = np.asarray(y_true, dtype=np.int32)
    s = np.asarray(y_score, dtype=np.float64)
    n_pos = int(y.sum())
    n_neg = len(y) - n_pos
    if n_pos == 0 or n_neg == 0:
        return 0.5
    order = np.argsort(s, kind="mergesort")
    ranks = np.empty_like(order, dtype=np.float64)
    sorted_s = s[order]
    i = 0
    n = len(s)
    while i < n:
        j = i
        while j + 1 < n and sorted_s[j + 1] == sorted_s[i]:
            j += 1
        avg_rank = 0.5 * (i + j) + 1.0
        ranks[order[i : j + 1]] = avg_rank
        i = j + 1
    sum_pos = float(ranks[y == 1].sum())
    return float((sum_pos - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg))


def pr_auc_score(y_true: np.ndarray, y_score: np.ndarray) -> float:
    y = np.asarray(y_true, dtype=np.int32)
    s = np.asarray(y_score, dtype=np.float64)
    n_pos = int(y.sum())
    if n_pos == 0:
        return 0.0
    order = np.argsort(-s, kind="mergesort")
    ys = y[order]
    tp = np.cumsum(ys)
    prec = tp / np.arange(1, len(ys) + 1)
    # Average precision (step-wise integral, no optimistic trapezoid interpolation)
    return float((prec * ys).sum() / n_pos)


def brier_score(y_true: np.ndarray, p: np.ndarray) -> float:
    y = np.asarray(y_true, dtype=np.float64)
    pc = np.clip(np.asarray(p, dtype=np.float64), 0.0, 1.0)
    return float(np.mean((pc - y) ** 2))


def ece_score(y_true: np.ndarray, p: np.ndarray, n_bins: int = 12) -> float:
    y = np.asarray(y_true, dtype=np.float64)
    pc = np.clip(np.asarray(p, dtype=np.float64), 0.0, 1.0)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y)
    for k in range(n_bins):
        lo, hi = edges[k], edges[k + 1]
        mask = (pc >= lo) & (pc <= hi if k == n_bins - 1 else pc < hi)
        cnt = int(mask.sum())
        if cnt > 0:
            ece += (cnt / n) * abs(float(y[mask].mean()) - float(pc[mask].mean()))
    return float(ece)


def binary_metrics(y_true: np.ndarray, p: np.ndarray, threshold: float = 0.5) -> dict[str, float]:
    y = np.asarray(y_true, dtype=np.int32)
    pc = np.clip(np.asarray(p, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    pred = (pc >= threshold).astype(np.int32)
    tp = int(((pred == 1) & (y == 1)).sum())
    fp = int(((pred == 1) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum())
    tn = int(((pred == 0) & (y == 0)).sum())
    tpr = tp / max(tp + fn, 1)
    fpr = fp / max(fp + tn, 1)
    prec = tp / max(tp + fp, 1)
    f1 = 2.0 * prec * tpr / max(prec + tpr, 1e-12)
    return {
        "roc_auc": round(roc_auc_score(y, pc), 4),
        "pr_auc": round(pr_auc_score(y, pc), 4),
        "brier": round(brier_score(y, pc), 4),
        "ece": round(ece_score(y, pc), 4),
        "tpr": round(float(tpr), 4),
        "fpr": round(float(fpr), 4),
        "precision": round(float(prec), 4),
        "f1": round(float(f1), 4),
        "selection_rate": round(float(pred.mean()), 4),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
    }


def reliability_bins(y_true: np.ndarray, p: np.ndarray, n_bins: int = 10) -> list[dict[str, float]]:
    y = np.asarray(y_true, dtype=np.float64)
    pc = np.clip(np.asarray(p, dtype=np.float64), 0.0, 1.0)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    out: list[dict[str, float]] = []
    for k in range(n_bins):
        lo, hi = edges[k], edges[k + 1]
        mask = (pc >= lo) & (pc <= hi if k == n_bins - 1 else pc < hi)
        cnt = int(mask.sum())
        if cnt == 0:
            continue
        out.append(
            {
                "bin_center": round(float(0.5 * (lo + hi)), 3),
                "mean_pred": round(float(pc[mask].mean()), 4),
                "empirical_rate": round(float(y[mask].mean()), 4),
                "count": cnt,
            }
        )
    return out


class PlattCalibrator:
    """2-parameter logistic recalibration fitted via Newton-Raphson."""

    def __init__(self) -> None:
        self.a_: float = 1.0
        self.b_: float = 0.0

    def fit(self, p_cal: np.ndarray, y_cal: np.ndarray) -> "PlattCalibrator":
        z = _safe_logit(np.asarray(p_cal, dtype=np.float64))
        y = np.asarray(y_cal, dtype=np.float64)
        a, b = 1.0, 0.0
        for _ in range(25):
            q = _sigmoid(a * z + b)
            w = np.maximum(q * (1.0 - q), 1e-6)
            g0 = float(np.sum((q - y) * z)) + 1e-3 * (a - 1.0)
            g1 = float(np.sum(q - y)) + 1e-3 * b
            h00 = float(np.sum(w * z * z)) + 1e-3
            h01 = float(np.sum(w * z))
            h11 = float(np.sum(w)) + 1e-3
            det = h00 * h11 - h01 * h01
            da = (h11 * g0 - h01 * g1) / det
            db = (-h01 * g0 + h00 * g1) / det
            a -= da
            b -= db
            if abs(da) + abs(db) < 1e-6:
                break
        self.a_ = float(a)
        self.b_ = float(b)
        return self

    def transform(self, p: np.ndarray) -> np.ndarray:
        return _sigmoid(self.a_ * _safe_logit(np.asarray(p, dtype=np.float64)) + self.b_)


class IsotonicPAVACalibrator:
    """Monotonic Pool-Adjacent-Violators isotonic calibrator (bin-compressed)."""

    def __init__(self, n_quantiles: int = 120) -> None:
        self.n_quantiles = int(n_quantiles)
        self.xs_: np.ndarray | None = None
        self.ys_: np.ndarray | None = None

    def fit(self, p_cal: np.ndarray, y_cal: np.ndarray) -> "IsotonicPAVACalibrator":
        p = np.asarray(p_cal, dtype=np.float64)
        y = np.asarray(y_cal, dtype=np.float64)
        edges = np.unique(np.quantile(p, np.linspace(0.0, 1.0, self.n_quantiles + 1)))
        idx = np.clip(np.searchsorted(edges[1:-1], p, side="right"), 0, len(edges) - 2)
        n_b = len(edges) - 1
        cnt = np.bincount(idx, minlength=n_b).astype(np.float64)
        ysum = np.bincount(idx, weights=y, minlength=n_b).astype(np.float64)
        psum = np.bincount(idx, weights=p, minlength=n_b).astype(np.float64)
        keep = cnt > 0
        cnt, ysum, psum = cnt[keep], ysum[keep], psum[keep]

        # PAVA stack
        blocks: list[list[float]] = []  # [weight_sum, y_sum, p_sum]
        for w, ys, ps in zip(cnt, ysum, psum):
            blocks.append([float(w), float(ys), float(ps)])
            while len(blocks) >= 2:
                m1 = blocks[-2][1] / blocks[-2][0]
                m2 = blocks[-1][1] / blocks[-1][0]
                if m1 <= m2:
                    break
                b2 = blocks.pop()
                blocks[-1][0] += b2[0]
                blocks[-1][1] += b2[1]
                blocks[-1][2] += b2[2]

        self.xs_ = np.asarray([b[2] / b[0] for b in blocks], dtype=np.float64)
        self.ys_ = np.asarray([b[1] / b[0] for b in blocks], dtype=np.float64)
        return self

    def transform(self, p: np.ndarray) -> np.ndarray:
        assert self.xs_ is not None and self.ys_ is not None
        pc = np.asarray(p, dtype=np.float64)
        return np.clip(np.interp(pc, self.xs_, self.ys_), 1e-6, 1.0 - 1e-6)
