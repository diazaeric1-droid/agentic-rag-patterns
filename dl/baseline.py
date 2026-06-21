"""The single-channel baseline the autoencoder is measured against.

A robust median/MAD z-score of the last point in a series vs. its preceding
points. Robust statistics (median + MAD instead of mean + std) so the one
outlier we're trying to detect can't inflate its own baseline. numpy only.
"""
from __future__ import annotations

import numpy as np


def robust_z(values) -> float:
    """Robust z-score of the last point vs. the rest of the window.

    robust_z = 0.6745 * (x - median) / MAD  (0.6745 ≈ Φ⁻¹(0.75) makes MAD a
    consistent estimator of σ for normal data). Median/MAD are unaffected by the
    very outlier we're trying to detect, so a single bad day can't inflate the
    baseline the way mean/std would.

    Returns the signed robust z of the final value relative to the *preceding*
    points. NaNs are dropped first. Guards MAD==0 (constant baseline) — returns
    0.0 rather than dividing by zero — so a flat series never produces a spurious
    infinite z.
    """
    y = np.asarray(values, dtype=float)
    y = y[~np.isnan(y)]
    if len(y) < 3:
        return 0.0
    point = float(y[-1])
    baseline = y[:-1]
    med = float(np.median(baseline))
    mad = float(np.median(np.abs(baseline - med)))
    if mad <= 1e-9:
        # Degenerate (flat) baseline: fall back to std; if that's also ~0 the
        # series is constant and there is, by definition, no anomaly.
        std = float(np.std(baseline))
        if std <= 1e-9:
            return 0.0
        return (point - med) / std
    return 0.6745 * (point - med) / mad
