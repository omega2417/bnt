"""Оцінка Каплана–Маєра для частки ще не окуплених проєктів."""

from __future__ import annotations

import numpy as np


def kaplan_maier(stroky: np.ndarray, cenzura: int = 36) -> tuple[np.ndarray, np.ndarray]:
    """Оцінити функцію виживання Каплана–Маєра.

    Параметри
    ---------
    stroky : масив строків окупності (місяці); значення > cenzura — цензуровано.
    cenzura : максимальний спостережуваний строк (місяці).

    Повертає
    --------
    t : точки часу (місяці), 0..cenzura
    S : оцінка частки ще не окуплених
    """
    n_total = len(stroky)
    podii = stroky[stroky <= cenzura]

    t_vals = np.arange(0, cenzura + 1)
    S = np.ones(len(t_vals))

    n_at_risk = n_total
    for i, t in enumerate(t_vals):
        if i == 0:
            continue
        d = np.sum(podii == t)
        if n_at_risk > 0 and d > 0:
            S[i] = S[i - 1] * (1 - d / n_at_risk)
            n_at_risk -= d
        else:
            S[i] = S[i - 1]

    return t_vals, S


def mediana_okupnosti(stroky: np.ndarray, cenzura: int = 36) -> float | None:
    """Медіанний строк окупності (місяці). None, якщо > 50% цензуровано."""
    okupleni = stroky[stroky <= cenzura]
    if len(okupleni) < len(stroky) / 2:
        return None
    return float(np.median(okupleni))


def chastka_ne_okuplenykh(stroky: np.ndarray, misyats: int,
                           cenzura: int = 36) -> float:
    """Частка прогонів, що не окуплено до вказаного місяця."""
    return float(np.mean(stroky > misyats))
