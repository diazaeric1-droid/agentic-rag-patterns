"""Deep anomaly detection — an LSTM autoencoder over a synthetic SCADA fleet.

A classic surveillance baseline flags rate drops with a robust median/MAD z-score
(dl/baseline.py): fast, interpretable, single-channel. This package asks whether a
**deep, unsupervised, multivariate** model does better on the failure mode the
z-score misses — slow, correlated drift across several SCADA channels (current
imbalance creeping up while intake pressure sags and amps climb) that no
single-channel point test catches until it's late.

Method (textbook unsupervised anomaly detection):

    train an LSTM autoencoder ONLY on healthy wells -> it learns "normal" dynamics
      -> reconstruction error on a new window is the anomaly score
        -> evaluate on held-out wells with injected, realistic ESP pre-failure
           drift, head-to-head against the robust-z baseline (ROC-AUC / PR-AUC).

``torch`` is an OPTIONAL dependency: this package imports cleanly without it
(callers gate on model availability), so the numpy data pipeline stays unit-
testable. The fleet is generated in-process (dl/synth_fleet.py) — fully
reproducible, no external data. Run: `python -m dl.train`, `python -m dl.evaluate`.
"""
from __future__ import annotations

__all__ = ["data", "model", "train", "evaluate"]

# The 9 daily SCADA channels the autoencoder reconstructs (synthetic fleet schema).
CHANNELS = [
    "bopd", "bfpd", "intake_pressure_psi", "motor_temp_f", "motor_amps",
    "runtime_pct", "current_imbalance_pct", "drive_freq_hz", "gas_mcfd",
]
