"""Synthetic telemetry generator and sentinel contract checker.

The detector scores synthetic four-channel telemetry.  Its sentinel
contract requires recall >= 0.90 on each of two attack types and a
false-alarm rate <= 0.10 on 200 normal samples.
"""

from __future__ import annotations

from typing import Any

import numpy as np

GOOD_WEIGHTS: dict[str, Any] = {"w": [0.1, 1.0, 0.1, 1.0], "t": 4.1}
BLIND_WEIGHTS: dict[str, Any] = {"w": [0.1, 1.0, 0.1, 0.0], "t": 3.0}


def telemetry(rng: np.random.Generator, n: int, kind: str) -> np.ndarray:
    """Generate synthetic two-tank telemetry (z-units).

    Channels: level, flow, pump duty, pressure residuals.
    """
    x = rng.normal(0, 1, (n, 4))
    if kind == "injection":
        x[:, 1] += 5.0
    if kind == "flatline":
        x[:, 3] += 5.0
    return x


def _build_sentinels(seed: int = 7) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(seed)
    return {k: telemetry(rng, 200, k) for k in ("normal", "injection", "flatline")}


SENTINELS: dict[str, np.ndarray] = _build_sentinels()


def alarms(weights: dict, data: np.ndarray, shift: float = 0.0) -> np.ndarray:
    return (np.abs(data) @ np.asarray(weights["w"]) + shift) > weights["t"]


def competent(weights: dict, shift: float = 0.0) -> bool:
    """Check the sentinel contract against stored reference data."""
    return (
        alarms(weights, SENTINELS["injection"], shift).mean() >= 0.90
        and alarms(weights, SENTINELS["flatline"], shift).mean() >= 0.90
        and alarms(weights, SENTINELS["normal"], shift).mean() <= 0.10
    )
