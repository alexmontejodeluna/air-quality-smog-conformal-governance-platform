"""Robust median/IQR scaler with winsorization (pure NumPy)."""

from __future__ import annotations

import numpy as np


class RobustAirScaler:
    """Fit median/IQR strictly on training data and clip extreme z-scores."""

    def __init__(self, clip: float = 8.0) -> None:
        self.clip = float(clip)
        self.median_: np.ndarray | None = None
        self.scale_: np.ndarray | None = None

    def fit(self, X: np.ndarray) -> "RobustAirScaler":
        arr = np.asarray(X, dtype=np.float64)
        self.median_ = np.nanmedian(arr, axis=0)
        q25 = np.nanpercentile(arr, 25, axis=0)
        q75 = np.nanpercentile(arr, 75, axis=0)
        iqr = q75 - q25
        std = np.nanstd(arr, axis=0)
        scale = np.where(iqr > 1e-6, iqr / 1.349, np.where(std > 1e-6, std, 1.0))
        self.scale_ = scale
        return self

    def transform(self, X: np.ndarray) -> np.ndarray:
        if self.median_ is None or self.scale_ is None:
            raise RuntimeError("RobustAirScaler must be fitted before transform().")
        arr = np.asarray(X, dtype=np.float64)
        filled = np.where(np.isnan(arr), self.median_, arr)
        z = (filled - self.median_) / self.scale_
        return np.clip(z, -self.clip, self.clip)

    def fit_transform(self, X: np.ndarray) -> np.ndarray:
        return self.fit(X).transform(X)

    def to_dict(self) -> dict[str, list[float] | float]:
        assert self.median_ is not None and self.scale_ is not None
        return {
            "clip": self.clip,
            "median": [float(v) for v in self.median_],
            "scale": [float(v) for v in self.scale_],
        }
