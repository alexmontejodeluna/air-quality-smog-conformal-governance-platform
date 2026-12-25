"""Pure-NumPy L2-regularized IRLS logistic regression."""

from __future__ import annotations

import numpy as np


def _sigmoid(z: np.ndarray) -> np.ndarray:
    zc = np.clip(z, -35.0, 35.0)
    return 1.0 / (1.0 + np.exp(-zc))


class IRLSLogisticRegression:
    """Fast damped Newton-Raphson (IRLS) logistic regression with L2 penalty."""

    def __init__(self, l2: float = 2.0, max_iter: int = 25, tol: float = 1e-6) -> None:
        self.l2 = float(l2)
        self.max_iter = int(max_iter)
        self.tol = float(tol)
        self.coef_: np.ndarray | None = None
        self.intercept_: float = 0.0

    def fit(self, X: np.ndarray, y: np.ndarray) -> "IRLSLogisticRegression":
        Xd = np.asarray(X, dtype=np.float64)
        yd = np.asarray(y, dtype=np.float64)
        n, p = Xd.shape
        Xb = np.column_stack([np.ones(n, dtype=np.float64), Xd])
        w = np.zeros(p + 1, dtype=np.float64)
        p_mean = float(np.clip(yd.mean(), 1e-5, 1.0 - 1e-5))
        w[0] = np.log(p_mean / (1.0 - p_mean))

        reg = np.eye(p + 1, dtype=np.float64) * self.l2
        reg[0, 0] = 0.0

        for _ in range(self.max_iter):
            prob = _sigmoid(Xb @ w)
            wt = np.maximum(prob * (1.0 - prob), 1e-6)
            grad = Xb.T @ (prob - yd) + reg @ w
            hess = (Xb * wt[:, None]).T @ Xb + reg + np.eye(p + 1) * 1e-6
            step = np.linalg.solve(hess, grad)
            w_new = w - step
            if float(np.max(np.abs(step))) < self.tol:
                w = w_new
                break
            w = w_new

        self.intercept_ = float(w[0])
        self.coef_ = w[1:].copy()
        return self

    def decision_function(self, X: np.ndarray) -> np.ndarray:
        if self.coef_ is None:
            raise RuntimeError("Model not fitted.")
        return np.asarray(X, dtype=np.float64) @ self.coef_ + self.intercept_

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        return _sigmoid(self.decision_function(X))

    def to_dict(self) -> dict[str, object]:
        assert self.coef_ is not None
        return {
            "l2": self.l2,
            "intercept": float(self.intercept_),
            "coef": [float(v) for v in self.coef_],
        }
