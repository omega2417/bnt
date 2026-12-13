"""Імітаційне моделювання методом Монте-Карло (20 000 прогонів)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .model_vytrat import (
    zminni_vytrata, sukupni_vytrata, strok_okupnosti_mis,
    vartist_tokeniv, H_HOSTING, KURS_NBU, T_IN, T_OUT,
)

N_PROGONIV: int = 20_000
ZERNO: int = 42


def _trykutnyj(rng: np.random.Generator, n: int,
                minimum: float, moda: float, maximum: float) -> np.ndarray:
    return rng.triangular(minimum, moda, maximum, size=n)


def _rivnomirnyi(rng: np.random.Generator, n: int,
                 minimum: float, maximum: float) -> np.ndarray:
    return rng.uniform(minimum, maximum, size=n)


def _lognormalnyi_tokeny(rng: np.random.Generator, n: int,
                         mu_in: float = np.log(T_IN),
                         sigma_in: float = 0.3,
                         mu_out: float = np.log(T_OUT),
                         sigma_out: float = 0.4) -> tuple[np.ndarray, np.ndarray]:
    t_in = rng.lognormal(mu_in, sigma_in, size=n)
    t_out = rng.lognormal(mu_out, sigma_out, size=n)
    return t_in, t_out


def symuliatsiia(df_taryfy: pd.DataFrame, df_zarplaty: pd.DataFrame,
                 n: int = N_PROGONIV, zerno: int = ZERNO) -> pd.DataFrame:
    """Запустити Монте-Карло і повернути DataFrame з усіма прогонами."""
    rng = np.random.default_rng(zerno)

    I_s = np.full(n, 12_000.0)
    F_s = np.full(n, 12_000.0)
    taryf_s = _rivnomirnyi(rng, n, 14.0, 22.0)

    I_b = _trykutnyj(rng, n, 40_000, 60_000, 110_000)
    F_b = _trykutnyj(rng, n, 18_000, 24_000, 36_000)

    t_0 = _trykutnyj(rng, n, 10, 16, 25)
    t_s = _trykutnyj(rng, n, 3, 6, 10)
    t_b = _trykutnyj(rng, n, 2, 4, 8)

    idx_mist = rng.integers(0, len(df_zarplaty), size=n)
    w = df_zarplaty["w"].values[idx_mist]

    idx_modelei = rng.integers(0, len(df_taryfy), size=n)
    p_in = df_taryfy["p_vkhid"].values[idx_modelei]
    p_out = df_taryfy["p_vykhid"].values[idx_modelei]

    tok_in, tok_out = _lognormalnyi_tokeny(rng, n)
    vartist_tok = (tok_in * p_in + tok_out * p_out) / 1_000_000 * KURS_NBU
    a_b = vartist_tok + H_HOSTING

    v_0 = 0 + w * t_0 / 60
    v_s = taryf_s + w * t_s / 60
    v_b = a_b + w * t_b / 60

    rezultaty = pd.DataFrame({
        "w": w,
        "v_0": v_0, "v_s": v_s, "v_b": v_b,
        "I_s": I_s, "F_s": F_s,
        "I_b": I_b, "F_b": F_b,
        "t_0": t_0, "t_s": t_s, "t_b": t_b,
        "taryf_s": taryf_s, "a_b": a_b,
    })
    return rezultaty


def chastka_perevahy(rez: pd.DataFrame,
                     Q_diapazon: np.ndarray) -> pd.DataFrame:
    """Обчислити частку прогонів, у яких кожен варіант має найменші витрати."""
    rows = []
    for Q in Q_diapazon:
        C_0 = Q * rez["v_0"]
        C_s = rez["I_s"] + rez["F_s"] + Q * rez["v_s"]
        C_b = rez["I_b"] + rez["F_b"] + Q * rez["v_b"]

        najdeshevshyi = np.argmin(np.column_stack([C_0, C_s, C_b]), axis=1)
        n = len(rez)
        rows.append({
            "Q": Q,
            "p_chynnyi": np.sum(najdeshevshyi == 0) / n,
            "p_servis": np.sum(najdeshevshyi == 1) / n,
            "p_vlasne": np.sum(najdeshevshyi == 2) / n,
        })
    return pd.DataFrame(rows)


def riznytsia_vytrat(rez: pd.DataFrame,
                     Q_diapazon: np.ndarray) -> pd.DataFrame:
    """Різниця витрат сервісу та власного рішення для кожного Q."""
    rows = []
    for Q in Q_diapazon:
        C_s = rez["I_s"] + rez["F_s"] + Q * rez["v_s"]
        C_b = rez["I_b"] + rez["F_b"] + Q * rez["v_b"]
        delta = C_s - C_b
        rows.append({
            "Q": Q,
            "mediana": np.median(delta),
            "p25": np.percentile(delta, 25),
            "p75": np.percentile(delta, 75),
            "p05": np.percentile(delta, 5),
            "p95": np.percentile(delta, 95),
        })
    return pd.DataFrame(rows)


def strok_okupnosti_masyvom(rez: pd.DataFrame, Q: float,
                            variant: str = "servis",
                            cenzura: int = 36) -> np.ndarray:
    """Строк окупності в місяцях для кожного прогону."""
    if variant == "servis":
        I_k = rez["I_s"].values
        F_k = rez["F_s"].values
        v_k = rez["v_s"].values
    else:
        I_k = rez["I_b"].values
        F_k = rez["F_b"].values
        v_k = rez["v_b"].values
    v_0 = rez["v_0"].values

    misiachna = Q * (v_0 - v_k) / 12 - F_k / 12
    stroky = np.full(len(rez), cenzura + 1, dtype=float)
    mask = misiachna > 0
    stroky[mask] = np.ceil(I_k[mask] / misiachna[mask])
    stroky = np.clip(stroky, 1, cenzura + 1)
    return stroky
