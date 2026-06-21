"""Self-contained synthetic SCADA fleet generator (numpy only).

Generates a reproducible 100-well x 400-day x 9-channel daily SCADA fleet of
*healthy* wells: gentle exponential oil decline, water cut drifting up, gross
fluid derived from oil + water cut (so the two curves move together), gas
correlated to oil via a per-well gas-oil ratio, and stationary ESP diagnostics.
No real data — every well is seeded off its number, so reruns are byte-identical.

The autoencoder trains on these healthy dynamics; dl/data.py injects controlled,
labelled ESP pre-failure drift into held-out TEST windows for evaluation, so the
base fleet here is deliberately fault-free (clean "normal" for the model to learn).

Column order matches ``dl.CHANNELS``:
    bopd, bfpd, intake_pressure_psi, motor_temp_f, motor_amps,
    runtime_pct, current_imbalance_pct, drive_freq_hz, gas_mcfd
"""
from __future__ import annotations

import numpy as np

from . import CHANNELS

N_WELLS = 100
N_DAYS = 400


def _healthy_well(seed: int) -> dict:
    """One healthy well's 9 channels over N_DAYS. Deterministic in ``seed``.

    Each well gets its OWN initial rate, decline, and water cut — a real fleet
    spans an order of magnitude in rate and a wide water-cut range, not one
    220-bopd / 88%-WC clone x100.
    """
    rng = np.random.default_rng(seed)
    t = np.arange(N_DAYS)
    # Per-well initial oil rate (lognormal): ~35-950 bopd across the fleet.
    qi = float(np.clip(np.exp(rng.normal(np.log(170.0), 0.62)), 35.0, 950.0))
    # Per-well exponential decline (~6-20% effective annual).
    d_daily = float(rng.uniform(0.00018, 0.00060))
    decline = np.exp(-d_daily * t)
    bopd = np.clip(rng.normal(qi, qi * 0.035, N_DAYS) * decline, 5.0, 1600.0)
    # Water cut drifts gently upward over life; gross fluid follows it.
    wc0 = float(np.clip(rng.uniform(0.55, 0.92), 0.40, 0.96))
    wc = np.clip(wc0 + np.linspace(0.0, float(rng.uniform(0.0, 0.05)), N_DAYS),
                 0.30, 0.985)
    bfpd = np.clip(bopd / (1.0 - wc), bopd + 5.0, 9000.0)
    # ESP diagnostics: stationary, well-specific noise.
    intake = np.clip(rng.normal(120, 4, N_DAYS), 70, 200)
    temp = np.clip(rng.normal(290, 2, N_DAYS), 270, 320)
    amps = np.clip(rng.normal(60, 0.8, N_DAYS), 50, 72)
    runtime = np.clip(rng.normal(99, 0.4, N_DAYS), 92, 100)
    imb = np.clip(rng.normal(2.2, 0.5, N_DAYS), 0.3, 6.0)
    freq = np.clip(rng.normal(59.5, 0.15, N_DAYS), 56, 62)
    # Gas correlated to oil via a per-well GOR (scf/bbl); inherits oil's decline.
    grng = np.random.default_rng(seed + 9000)
    gor = float(np.clip(grng.uniform(600, 1400), 500, 3000))
    gas = np.clip(bopd, 0, None) * gor / 1000.0 * grng.normal(1.0, 0.04, N_DAYS)
    return {
        "bopd": bopd, "bfpd": bfpd, "intake_pressure_psi": intake,
        "motor_temp_f": temp, "motor_amps": amps, "runtime_pct": runtime,
        "current_imbalance_pct": imb, "drive_freq_hz": freq,
        "gas_mcfd": np.clip(gas, 0, None),
    }


def make_fleet(n_wells: int = N_WELLS) -> dict:
    """{well_id: (N_DAYS, 9) float array} in ``dl.CHANNELS`` order. Deterministic."""
    fleet = {}
    for i in range(1, n_wells + 1):
        cols = _healthy_well(i)
        fleet[f"well_{i:03d}"] = np.column_stack(
            [cols[c] for c in CHANNELS]).astype(np.float64)
    return fleet
