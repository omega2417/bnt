"""Аудит рисунків: фактор викривлення обрізаної осі та пік, прихований згладжуванням."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.ndimage import uniform_filter1d

LF_RANGE = (0.95, 1.05)
Y0_FRACTIONS = [0.0, 0.5, 0.8, 0.9, 0.95]
DURATIONS = [1, 2, 4, 8, 16, 32]
WINDOWS = [1, 5, 9, 15, 25, 49]


def lie_factor(a: float, b: float, y0: float) -> float:
    """Формула (5): відношення візуальної відносної різниці до фактичної."""
    return ((b - a) / (a - y0)) / ((b - a) / a)


def lie_factor_ok(lf: float) -> bool:
    return LF_RANGE[0] <= lf <= LF_RANGE[1]


def audit_bar_pairs(rng: np.random.Generator, n: int = 300) -> pd.DataFrame:
    """n пар стовпчиків a<b з різницею 2–40 % і випадковим початком осі.

    Третина рисунків має чесну вісь (y0 = 0), решта — обрізану."""
    a = rng.uniform(10, 500, size=n)
    b = a * (1 + rng.uniform(0.02, 0.40, size=n))
    frac = rng.choice(Y0_FRACTIONS, size=n, p=[1 / 3] + [1 / 6] * 4)
    df = pd.DataFrame({"a": a, "b": b, "y0_fraction": frac, "y0": frac * a})
    df["lie_factor"] = [lie_factor(*r) for r in df[["a", "b", "y0"]].to_numpy()]
    df["flagged"] = ~df["lie_factor"].map(lie_factor_ok)
    return df


def incident_series(rng: np.random.Generator, duration: int, n: int = 400,
                    sigma: float = 2.0, amplitude: float = 25.0,
                    baseline: float = 10.0) -> np.ndarray:
    x = baseline + rng.normal(0, sigma, size=n)
    start = int(rng.integers(60, n - 60 - duration))
    x[start:start + duration] += amplitude
    return x


def moving_average(x: np.ndarray, window: int) -> np.ndarray:
    return uniform_filter1d(x, size=window, mode="nearest")


def hidden_peak_share(x: np.ndarray, window: int) -> float:
    """Формула (6): частка піку над медіаною, прихована ковзним середнім."""
    s = moving_average(x, window)
    return float(1 - (s.max() - np.median(s)) / (x.max() - np.median(x)))


def audit_smoothing(rng: np.random.Generator, reps: int = 20) -> pd.DataFrame:
    rows = []
    for d in DURATIONS:
        series = [incident_series(rng, d) for _ in range(reps)]
        for w in WINDOWS:
            h = np.mean([hidden_peak_share(x, w) for x in series])
            rows.append({"duration": d, "window": w, "hidden_share": float(h)})
    return pd.DataFrame(rows)
