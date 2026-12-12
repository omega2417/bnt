"""М3 — Модель параметрів, допустимих станів і довіри до вимірювань.

Формули (2.55)–(2.68): запис вимірювання, причинність, невизначеність,
хеш-ланцюг, ознаки довіри, автомат із шести станів.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Dict, List, Optional, Tuple

import numpy as np


# ---------------------------------------------------------------------------
# Запис вимірювання — формула (2.55)
# ---------------------------------------------------------------------------

@dataclass
class Measurement:
    """Запис вимірювання u з часовими мітками."""
    source_id: str
    value: float
    timestamp_generation: float  # t_u — час генерації
    timestamp_receipt: float     # t^r_u — час отримання
    uncertainty: float = 0.0     # формула (2.59)
    hash_prev: str = ""          # хеш попереднього запису (2.61)

    @property
    def delivery_delay(self) -> float:
        """Затримка доставки."""
        return self.timestamp_receipt - self.timestamp_generation


# ---------------------------------------------------------------------------
# Правило причинності — формули (2.56)–(2.58)
# ---------------------------------------------------------------------------

def check_causality(measurement: Measurement, current_time: float) -> bool:
    """Правило причинності (2.56): t_u ≤ t^r_u ≤ t_current."""
    return (measurement.timestamp_generation <= measurement.timestamp_receipt
            <= current_time)


def check_freshness(
    measurement: Measurement,
    current_time: float,
    max_age: float,
) -> bool:
    """Давність показу (2.57)–(2.58): різниця t_current - t_u ≤ max_age."""
    age = current_time - measurement.timestamp_generation
    return 0 <= age <= max_age


# ---------------------------------------------------------------------------
# Невизначеність — формула (2.59)
# ---------------------------------------------------------------------------

def compute_uncertainty(
    value: float,
    reference_value: float,
    source_reliability: float = 1.0,
) -> float:
    """Невизначеність вимірювання (2.59)."""
    if reference_value == 0:
        return abs(value) * (1.0 - source_reliability)
    return abs(value - reference_value) / abs(reference_value) * (1.0 - source_reliability)


# ---------------------------------------------------------------------------
# Хеш-ланцюг — формула (2.61)
# ---------------------------------------------------------------------------

def compute_hash(
    value: float,
    timestamp: float,
    source_id: str,
    prev_hash: str = "",
) -> str:
    """Хеш запису (2.61): H(value || t || source || H_{prev})."""
    data = f"{value:.10f}|{timestamp:.10f}|{source_id}|{prev_hash}"
    return hashlib.sha256(data.encode()).hexdigest()


def verify_hash_chain(measurements: List[Measurement]) -> Tuple[bool, int]:
    """Перевірити цілісність хеш-ланцюга.

    Повертає: (чи цілий ланцюг, індекс першого порушення або -1).
    """
    prev_hash = ""
    for i, m in enumerate(measurements):
        expected = compute_hash(m.value, m.timestamp_generation, m.source_id, prev_hash)
        if m.hash_prev and m.hash_prev != prev_hash:
            return False, i
        prev_hash = expected
    return True, -1


# ---------------------------------------------------------------------------
# Ознаки довіри — формули (2.62)–(2.63)
# ---------------------------------------------------------------------------

class TrustIndicator(Enum):
    """Ознаки довіри до джерела."""
    NORMAL = auto()
    DELAYED = auto()
    SUBSTITUTED = auto()
    LOST = auto()


def classify_trust(
    measurement: Measurement,
    expected_period: float,
    max_delay: float,
    reference_value: Optional[float] = None,
    deviation_threshold: float = 0.3,
    physical_consistency: bool = True,
) -> TrustIndicator:
    """Класифікація ознак довіри (2.62)–(2.63).

    Розрізняє підміну значення, затримку і втрату каналу.
    """
    delay = measurement.delivery_delay

    if delay > max_delay * 3:
        return TrustIndicator.LOST

    if delay > max_delay:
        return TrustIndicator.DELAYED

    if reference_value is not None:
        deviation = abs(measurement.value - reference_value)
        if reference_value != 0:
            relative_dev = deviation / abs(reference_value)
        else:
            relative_dev = deviation
        if relative_dev > deviation_threshold and not physical_consistency:
            return TrustIndicator.SUBSTITUTED

    return TrustIndicator.NORMAL


# ---------------------------------------------------------------------------
# Автомат із шести станів — формула (2.66), тв. 2.5
# ---------------------------------------------------------------------------

class ServiceState(Enum):
    """Шість станів автомата (2.66)."""
    NORMAL = "нормальний"
    DEGRADED = "деградований"
    DISRUPTED = "порушений"
    RECOVERY = "відновлення"
    DEFERRED_CONSEQUENCES = "відкладені наслідки"
    FAILED = "відмова"


TRANSITION_MATRIX = {
    ServiceState.NORMAL: {
        ServiceState.DEGRADED,
        ServiceState.DEFERRED_CONSEQUENCES,
    },
    ServiceState.DEGRADED: {
        ServiceState.NORMAL,
        ServiceState.DISRUPTED,
        ServiceState.DEFERRED_CONSEQUENCES,
    },
    ServiceState.DISRUPTED: {
        ServiceState.RECOVERY,
        ServiceState.FAILED,
    },
    ServiceState.RECOVERY: {
        ServiceState.NORMAL,
        ServiceState.DEGRADED,
        ServiceState.DISRUPTED,
    },
    ServiceState.DEFERRED_CONSEQUENCES: {
        ServiceState.DEGRADED,
        ServiceState.DISRUPTED,
        ServiceState.NORMAL,
    },
    ServiceState.FAILED: {
        ServiceState.RECOVERY,
    },
}


def is_valid_transition(from_state: ServiceState, to_state: ServiceState) -> bool:
    """Перевірити, чи допустимий перехід між станами (тв. 2.5)."""
    if from_state == to_state:
        return True
    return to_state in TRANSITION_MATRIX.get(from_state, set())


def determine_state(
    service_level: float,
    thresholds: Tuple[float, float, float] = (0.8, 0.5, 0.2),
) -> ServiceState:
    """Визначити стан за рівнем послуги (2.67)–(2.68)."""
    high, mid, low = thresholds
    if service_level >= high:
        return ServiceState.NORMAL
    elif service_level >= mid:
        return ServiceState.DEGRADED
    elif service_level >= low:
        return ServiceState.DISRUPTED
    else:
        return ServiceState.FAILED


def build_transition_matrix(
    state_sequence: List[ServiceState],
) -> Dict[Tuple[ServiceState, ServiceState], int]:
    """Побудувати матрицю переходів з послідовності станів."""
    matrix: Dict[Tuple[ServiceState, ServiceState], int] = {}
    for s in ServiceState:
        for t in ServiceState:
            matrix[(s, t)] = 0
    for i in range(len(state_sequence) - 1):
        matrix[(state_sequence[i], state_sequence[i + 1])] += 1
    return matrix


# ---------------------------------------------------------------------------
# Ймовірності поглинання — формула (Д2.38)
# ---------------------------------------------------------------------------

def absorption_probabilities(
    transition_counts: Dict[Tuple[ServiceState, ServiceState], int],
    absorbing_states: Tuple[ServiceState, ...] = (ServiceState.FAILED,),
) -> Dict[ServiceState, float]:
    """Ймовірності поглинання з кожного стану до відмови.

    Демонстраційні значення розділу: 0,52 / 0,36 / 0,29.
    """
    all_states = list(ServiceState)
    transient = [s for s in all_states if s not in absorbing_states]
    n_t = len(transient)
    n_a = len(absorbing_states)

    t_idx = {s: i for i, s in enumerate(transient)}
    a_idx = {s: i for i, s in enumerate(absorbing_states)}

    Q = np.zeros((n_t, n_t))
    R = np.zeros((n_t, n_a))

    for s in transient:
        total = sum(transition_counts.get((s, t), 0) for t in all_states)
        if total == 0:
            continue
        for t in transient:
            Q[t_idx[s], t_idx[t]] = transition_counts.get((s, t), 0) / total
        for a in absorbing_states:
            R[t_idx[s], a_idx[a]] = transition_counts.get((s, a), 0) / total

    N = np.linalg.inv(np.eye(n_t) - Q)
    B = N @ R

    result = {}
    for s in transient:
        result[s] = float(B[t_idx[s], 0]) if n_a > 0 else 0.0
    for s in absorbing_states:
        result[s] = 1.0
    return result


# ---------------------------------------------------------------------------
# Рівень послуги — формула (2.65)
# ---------------------------------------------------------------------------

def service_level(
    metric_values: np.ndarray,
    weights: np.ndarray | None = None,
    min_threshold: float = 0.0,
) -> float:
    """Рівень послуги s_x(t) — формула (2.65)."""
    if weights is None:
        weights = np.ones_like(metric_values)
    weighted = np.sum(weights * metric_values) / np.sum(weights)
    return max(min_threshold, float(weighted))
