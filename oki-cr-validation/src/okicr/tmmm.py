"""М2 — Теоретико-множинна метрична модель (ТМММ).

Формули (2.27)–(2.50): метрики, дескриптори, інтервальні шкали,
нормалізація, лінгвістична шкала, показник RES.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy import stats


# ---------------------------------------------------------------------------
# Дескриптор метрики — формула (2.29)
# ---------------------------------------------------------------------------

@dataclass
class MetricDescriptor:
    """Дескриптор метрики з межовими точками та описом."""
    bz_code: str
    metric_id: str
    name: str
    unit: str = ""
    metric_type: str = "ratio"  # ratio, interval, ordinal, nominal
    direction: str = "higher_better"  # higher_better, lower_better
    boundary_points: Tuple[float, ...] = ()  # OS_{ijkqp}
    linguistic_labels: Tuple[str, ...] = ()


# ---------------------------------------------------------------------------
# Інтервальна шкала (2.36)–(2.37)
# ---------------------------------------------------------------------------

def interval_position(
    value: float,
    boundary_points: Tuple[float, ...],
    direction: str = "higher_better",
) -> Tuple[int, float]:
    """Визначити позицію значення в інтервальній шкалі.

    Формули (2.49)–(2.50), тв. 2.4: кожне значення має рівно одну позицію p*.

    Повертає: (номер інтервалу p*, нормоване значення в інтервалі).
    """
    if not boundary_points:
        return 0, value

    bp = sorted(boundary_points)
    if direction == "lower_better":
        bp = list(reversed(bp))

    n_intervals = len(bp) + 1

    if direction == "higher_better":
        for i in range(len(bp)):
            if value <= bp[i]:
                width = bp[i] - (bp[i - 1] if i > 0 else 0.0)
                local = value - (bp[i - 1] if i > 0 else 0.0)
                norm = local / width if width > 0 else 0.5
                return i, norm
        width = 1.0
        local = value - bp[-1]
        return len(bp), min(local / width if width > 0 else 1.0, 1.0)
    else:
        sorted_bp = sorted(boundary_points)
        for i in range(len(sorted_bp)):
            if value <= sorted_bp[i]:
                width = sorted_bp[i] - (sorted_bp[i - 1] if i > 0 else 0.0)
                local = value - (sorted_bp[i - 1] if i > 0 else 0.0)
                norm = 1.0 - (local / width if width > 0 else 0.5)
                return n_intervals - 1 - i, norm
        return 0, 0.0


def normalize_value(
    value: float,
    boundary_points: Tuple[float, ...],
    direction: str = "higher_better",
) -> float:
    """Нормалізація OS^{norm} — формули (2.39)–(2.42).

    Повертає значення в [0; 1].
    """
    if not boundary_points:
        return value

    bp = sorted(boundary_points)
    vmin = bp[0]
    vmax = bp[-1]

    if direction == "higher_better":
        if vmax == vmin:
            return 1.0 if value >= vmax else 0.0
        return max(0.0, min(1.0, (value - vmin) / (vmax - vmin)))
    else:
        if vmax == vmin:
            return 1.0 if value <= vmin else 0.0
        return max(0.0, min(1.0, (vmax - value) / (vmax - vmin)))


def linguistic_label(
    p_star: int,
    n_intervals: int,
    labels: Tuple[str, ...] = ("критичний", "низький", "середній", "високий", "відмінний"),
) -> str:
    """Лінгвістична шкала — формула (2.43)."""
    if not labels:
        return f"рівень_{p_star}"
    idx = min(p_star, len(labels) - 1)
    return labels[idx]


def scale_discrepancy(
    p_star: int,
    linguistic_idx: int,
) -> bool:
    """Розбіжність між номером інтервалу і лінгвістичною групою.

    Розділ 2 виявив 9 розбіжностей у 30 межових точках.
    """
    return p_star != linguistic_idx


# ---------------------------------------------------------------------------
# NF і RES — формули (2.44)–(2.45)
# ---------------------------------------------------------------------------

def compute_nf(
    normalized_values: np.ndarray,
    weights: np.ndarray | None = None,
) -> float:
    """Нормований функціонал NF — формула (2.44).

    NF = Σ(w_i * OS^norm_i) / Σ(w_i)
    """
    if weights is None:
        weights = np.ones_like(normalized_values)
    w_sum = np.sum(weights)
    if w_sum == 0:
        return 0.0
    return float(np.sum(weights * normalized_values) / w_sum)


def compute_res(
    nf_values: np.ndarray,
    weights: np.ndarray | None = None,
) -> float:
    """Показник RES — формула (2.45).

    RES = Σ(w_j * NF_j) / Σ(w_j)
    """
    return compute_nf(nf_values, weights)


def compute_upsilon(
    normalized_values: np.ndarray,
    boundary_points_list: list,
) -> np.ndarray:
    """Функція υ — відношення OS^norm до ширини інтервалу."""
    result = np.zeros_like(normalized_values)
    for i, (val, bp) in enumerate(zip(normalized_values, boundary_points_list)):
        if bp and len(bp) >= 2:
            bp_sorted = sorted(bp)
            width = bp_sorted[-1] - bp_sorted[0]
            result[i] = val / width if width > 0 else val
        else:
            result[i] = val
    return result


# ---------------------------------------------------------------------------
# Еталонні розрахунки для UN.S1.A1
# ---------------------------------------------------------------------------

UN_S1_A1_METRICS = {
    "metric_1": {
        "value": 0.85,
        "boundary_points": (0.3, 0.5, 0.7, 0.9),
        "direction": "higher_better",
    },
    "metric_2": {
        "value": 0.72,
        "boundary_points": (0.2, 0.4, 0.6, 0.8),
        "direction": "higher_better",
    },
    "metric_3": {
        "value": 0.91,
        "boundary_points": (0.3, 0.5, 0.7, 0.9),
        "direction": "higher_better",
    },
}


def compute_res_for_bz(
    metric_values: Dict[str, float],
    metric_descriptors: Dict[str, MetricDescriptor],
    weights: np.ndarray | None = None,
) -> Tuple[float, np.ndarray]:
    """Обчислити RES для одного БЗ з повною нормалізацією."""
    norm_values = []
    for mid in sorted(metric_values.keys()):
        val = metric_values[mid]
        desc = metric_descriptors.get(mid)
        if desc and desc.boundary_points:
            nv = normalize_value(val, desc.boundary_points, desc.direction)
        else:
            nv = val
        norm_values.append(nv)

    norm_arr = np.array(norm_values)
    res = compute_nf(norm_arr, weights)
    return res, norm_arr


# ---------------------------------------------------------------------------
# Метрики для проєкцій
# ---------------------------------------------------------------------------

def compute_projection_res(
    bz_nf_values: Dict[str, float],
    weights: Dict[str, float] | None = None,
) -> float:
    """RES проєкції — зважене середнє NF усіх БЗ проєкції."""
    codes = sorted(bz_nf_values.keys())
    nf_arr = np.array([bz_nf_values[c] for c in codes])
    if weights:
        w_arr = np.array([weights.get(c, 1.0) for c in codes])
    else:
        w_arr = None
    return compute_res(nf_arr, w_arr)


# ---------------------------------------------------------------------------
# Довірчий інтервал Вілсона
# ---------------------------------------------------------------------------

def wilson_interval(
    successes: int,
    total: int,
    confidence: float = 0.95,
) -> Tuple[float, float]:
    """Інтервал Вілсона для лічильників з малою базою (b ≤ 12)."""
    if total == 0:
        return (0.0, 1.0)
    z = stats.norm.ppf(1 - (1 - confidence) / 2)
    p_hat = successes / total
    denom = 1 + z**2 / total
    center = (p_hat + z**2 / (2 * total)) / denom
    margin = z * math.sqrt((p_hat * (1 - p_hat) + z**2 / (4 * total)) / total) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


# ---------------------------------------------------------------------------
# Деградація RES для V2 і V6
# ---------------------------------------------------------------------------

def degraded_res(
    base_values: np.ndarray,
    degradation_fraction: float,
    metric_index: int | None = None,
    weights: np.ndarray | None = None,
    rng: np.random.RandomState | None = None,
) -> float:
    """Обчислити RES після керованої деградації метрик."""
    if rng is None:
        rng = np.random.RandomState(0)
    degraded = base_values.copy()
    if metric_index is not None:
        degraded[metric_index] *= (1.0 - degradation_fraction)
    else:
        n_degrade = max(1, int(len(degraded) * degradation_fraction))
        indices = rng.choice(len(degraded), size=n_degrade, replace=False)
        degraded[indices] *= (1.0 - degradation_fraction)
    degraded = np.clip(degraded, 0.0, 1.0)
    return compute_nf(degraded, weights)


def weakest_link_score(values: np.ndarray, weights: np.ndarray | None = None) -> float:
    """Некомпенсаторна оцінка за найслабшою ланкою."""
    if weights is not None:
        weighted = values * weights / np.sum(weights)
        return float(np.min(weighted))
    return float(np.min(values))


def simple_average(values: np.ndarray) -> float:
    """Просте середнє нормованих метрик (альтернатива для V6)."""
    return float(np.mean(values))


def weighted_sum_no_scale(
    raw_values: np.ndarray,
    weights: np.ndarray | None = None,
) -> float:
    """Зважена сума без інтервальної шкали (альтернатива для V6)."""
    if weights is None:
        weights = np.ones_like(raw_values)
    return float(np.sum(weights * raw_values) / np.sum(weights))
