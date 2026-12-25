"""Fast pure-NumPy histogram gradient-boosted trees (uint8 bins + bincount)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


def _sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -35.0, 35.0)))


@dataclass
class _TreeNode:
    feature: int = -1
    threshold: float = 0.0
    value: float = 0.0
    left: "_TreeNode | None" = None
    right: "_TreeNode | None" = None

    def is_leaf(self) -> bool:
        return self.left is None or self.right is None


class FastBinnedGBTClassifier:
    """Pure-NumPy binary log-loss GBT using quantile binning and histogram splits."""

    def __init__(
        self,
        n_estimators: int = 55,
        learning_rate: float = 0.10,
        max_depth: int = 3,
        n_bins: int = 48,
        min_samples_leaf: int = 200,
        reg_lambda: float = 5.0,
        subsample: float = 0.25,
        seed: int = 2026,
    ) -> None:
        self.n_estimators = int(n_estimators)
        self.learning_rate = float(learning_rate)
        self.max_depth = int(max_depth)
        self.n_bins = int(n_bins)
        self.min_samples_leaf = int(min_samples_leaf)
        self.reg_lambda = float(reg_lambda)
        self.subsample = float(subsample)
        self.seed = int(seed)
        self.edges_: list[np.ndarray] = []
        self.trees_: list[_TreeNode] = []
        self.init_score_: float = 0.0

    def _fit_bins(self, X: np.ndarray) -> np.ndarray:
        n, p = X.shape
        Xb = np.empty((n, p), dtype=np.uint8)
        qs = np.linspace(0.0, 1.0, self.n_bins + 1)[1:-1]
        self.edges_ = []
        for j in range(p):
            col = X[:, j]
            e = np.unique(np.quantile(col, qs))
            self.edges_.append(e.astype(np.float32))
            Xb[:, j] = np.searchsorted(e, col, side="right").astype(np.uint8)
        return Xb

    def _best_split(
        self,
        Xb: np.ndarray,
        g: np.ndarray,
        h: np.ndarray,
        idx: np.ndarray,
    ) -> tuple[int, int, float]:
        G_tot = float(g[idx].sum())
        H_tot = float(h[idx].sum())
        base_score = (G_tot * G_tot) / (H_tot + self.reg_lambda)
        best_gain = 1e-6
        best_feat = -1
        best_bin = -1

        p = Xb.shape[1]
        min_leaf = self.min_samples_leaf
        lam = self.reg_lambda
        g_sub = g[idx]
        h_sub = h[idx]
        n_sub = len(idx)

        for j in range(p):
            e_len = len(self.edges_[j]) + 1
            if e_len <= 1:
                continue
            b = Xb[idx, j]
            cnt = np.bincount(b, minlength=e_len)
            g_hist = np.bincount(b, weights=g_sub, minlength=e_len)
            h_hist = np.bincount(b, weights=h_sub, minlength=e_len)

            c_l = np.cumsum(cnt)[:-1]
            c_r = n_sub - c_l
            valid = (c_l >= min_leaf) & (c_r >= min_leaf)
            if not np.any(valid):
                continue

            gl = np.cumsum(g_hist)[:-1]
            hl = np.cumsum(h_hist)[:-1]
            gr = G_tot - gl
            hr = H_tot - hl
            gains = (gl * gl) / (hl + lam) + (gr * gr) / (hr + lam) - base_score
            gains = np.where(valid, gains, -np.inf)
            k = int(np.argmax(gains))
            if gains[k] > best_gain:
                best_gain = float(gains[k])
                best_feat = j
                best_bin = k

        return best_feat, best_bin, best_gain

    def _build_tree(
        self,
        Xb: np.ndarray,
        g: np.ndarray,
        h: np.ndarray,
        idx: np.ndarray,
        depth: int,
    ) -> _TreeNode:
        G_tot = float(g[idx].sum())
        H_tot = float(h[idx].sum())
        leaf_val = -G_tot / (H_tot + self.reg_lambda)
        if depth >= self.max_depth or len(idx) < 2 * self.min_samples_leaf:
            return _TreeNode(value=leaf_val)

        feat, bsplit, _ = self._best_split(Xb, g, h, idx)
        if feat < 0:
            return _TreeNode(value=leaf_val)

        mask = Xb[idx, feat] <= bsplit
        left_idx = idx[mask]
        right_idx = idx[~mask]
        if len(left_idx) < self.min_samples_leaf or len(right_idx) < self.min_samples_leaf:
            return _TreeNode(value=leaf_val)

        thr = float(self.edges_[feat][bsplit])
        return _TreeNode(
            feature=feat,
            threshold=thr,
            value=leaf_val,
            left=self._build_tree(Xb, g, h, left_idx, depth + 1),
            right=self._build_tree(Xb, g, h, right_idx, depth + 1),
        )

    def _predict_tree(self, node: _TreeNode, X: np.ndarray) -> np.ndarray:
        out = np.empty(len(X), dtype=np.float64)
        stack: list[tuple[_TreeNode, np.ndarray]] = [(node, np.arange(len(X)))]
        while stack:
            cur, idx = stack.pop()
            if cur.is_leaf() or len(idx) == 0:
                out[idx] = cur.value
                continue
            mask = X[idx, cur.feature] <= cur.threshold
            if np.any(mask):
                stack.append((cur.left, idx[mask]))  # type: ignore[arg-type]
            if np.any(~mask):
                stack.append((cur.right, idx[~mask]))  # type: ignore[arg-type]
        return out

    def fit(self, X: np.ndarray, y: np.ndarray) -> "FastBinnedGBTClassifier":
        Xf = np.asarray(X, dtype=np.float32)
        yf = np.asarray(y, dtype=np.float64)
        n = len(yf)
        p_mean = float(np.clip(yf.mean(), 1e-5, 1.0 - 1e-5))
        self.init_score_ = float(np.log(p_mean / (1.0 - p_mean)))
        Xb = self._fit_bins(Xf)
        raw = np.full(n, self.init_score_, dtype=np.float64)
        self.trees_ = []
        rng = np.random.default_rng(self.seed)
        sub_n = max(1000, int(n * self.subsample)) if self.subsample < 1.0 else n

        for _ in range(self.n_estimators):
            prob = _sigmoid(raw)
            g = prob - yf
            h = np.maximum(prob * (1.0 - prob), 1e-5)
            idx = rng.choice(n, size=sub_n, replace=False) if sub_n < n else np.arange(n)
            tree = self._build_tree(Xb, g, h, idx, depth=0)
            self.trees_.append(tree)
            raw += self.learning_rate * self._predict_tree(tree, Xf)

        return self

    def decision_function(self, X: np.ndarray) -> np.ndarray:
        Xf = np.asarray(X, dtype=np.float32)
        raw = np.full(len(Xf), self.init_score_, dtype=np.float64)
        for tree in self.trees_:
            raw += self.learning_rate * self._predict_tree(tree, Xf)
        return raw

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        return _sigmoid(self.decision_function(X))
