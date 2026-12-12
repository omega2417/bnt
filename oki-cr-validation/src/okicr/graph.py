"""М4 — Часова графова модель міжсекторних залежностей.

Формули (2.70)–(2.81): граф G, некомпенсаторний рівень послуги,
замкнена формула часу перетину порога, композиція, дискретна схема.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np


# ---------------------------------------------------------------------------
# Граф залежностей G = ⟨X, D, κ, τ, B⟩ — формула (2.70)
# ---------------------------------------------------------------------------

@dataclass
class DependencyEdge:
    """Ребро залежності в графі G."""
    source: str
    target: str
    kappa: float   # κ — коефіцієнт зв'язку
    tau: float     # τ — час затримки поширення (год)
    buffer: float  # B — запас (год)


@dataclass
class ServiceNode:
    """Вузол графа — сервіс або сектор ОКІ."""
    node_id: str
    name: str
    initial_level: float = 1.0
    threshold: float = 0.5
    kappa: float = 1.0
    tau: float = 0.0
    buffer: float = 0.0


@dataclass
class DependencyGraph:
    """Граф G = ⟨X, D, κ, τ, B⟩ — формула (2.70)."""
    nodes: Dict[str, ServiceNode] = field(default_factory=dict)
    edges: List[DependencyEdge] = field(default_factory=list)

    def add_node(self, node: ServiceNode) -> None:
        self.nodes[node.node_id] = node

    def add_edge(self, edge: DependencyEdge) -> None:
        self.edges.append(edge)

    def get_dependencies(self, node_id: str) -> List[DependencyEdge]:
        """Залежності вузла (вхідні ребра)."""
        return [e for e in self.edges if e.target == node_id]


# ---------------------------------------------------------------------------
# Некомпенсаторний рівень послуги — формули (2.71)–(2.73)
# ---------------------------------------------------------------------------

def non_compensatory_level(
    own_level: float,
    dependency_levels: List[float],
    kappas: List[float],
) -> float:
    """Некомпенсаторний рівень послуги (2.71)–(2.73).

    f_x(t) = min(s_x(t), min_y(κ_{xy} · s_y(t - τ_{xy})))
    """
    if not dependency_levels:
        return own_level

    dep_contributions = [
        k * s for k, s in zip(kappas, dependency_levels)
    ]
    return min(own_level, min(dep_contributions))


# ---------------------------------------------------------------------------
# Замкнена формула часу перетину порога — формули (2.74)–(2.77), тв. 2.8
# ---------------------------------------------------------------------------

def threshold_crossing_time(
    kappa: float,
    tau: float,
    buffer: float,
    c: float,
    s0: float = 1.0,
    threshold: float = 0.5,
) -> float:
    """Замкнена формула часу перетину порога t̂ - t₀.

    Формули (2.74)–(2.77), тв. 2.8:
    t̂ - t₀ = τ + B / (1 - c)

    де c — рівень деградації (частка втрати потужності джерела).
    Запас B витрачається повільніше при менший деградації:
    при c=0.3 залишається 70% потужності, тому B/0.7 = ефективний час.

    Параметри:
        kappa: κ — коефіцієнт зв'язку
        tau: τ — затримка поширення (год)
        buffer: B — запас (год)
        c: рівень деградації джерела (0 < c < 1)
        s0: початковий рівень послуги
        threshold: поріг c*
    """
    if c >= 1.0:
        return float('inf')

    t_hat = tau + buffer / (1.0 - c)

    return t_hat


def threshold_crossing_time_water(
    tau: float = 0.5,
    buffer: float = 6.0,
    c: float = 0.3,
    s0: float = 1.0,
    threshold: float = 0.5,
    kappa: float = 1.0,
) -> float:
    """Час перетину для водопостачання з частковою втратою живлення.

    Еталонний результат розділу: t̂ - t₀ = 9,07 год.
    """
    return threshold_crossing_time(kappa, tau, buffer, c, s0, threshold)


# ---------------------------------------------------------------------------
# Еластичність — формула (2.77)
# ---------------------------------------------------------------------------

def elasticity_buffer(
    kappa: float,
    tau: float,
    buffer: float,
    c: float,
    s0: float = 1.0,
    threshold: float = 0.5,
    delta: float = 1e-6,
) -> float:
    """Еластичність часу перетину за запасом B.

    E_B = (∂t̂/∂B) · (B/t̂)

    Еталон розділу: 0,94.
    """
    t_base = threshold_crossing_time(kappa, tau, buffer, c, s0, threshold)
    t_plus = threshold_crossing_time(kappa, tau, buffer + delta, c, s0, threshold)

    if t_base == 0 or t_base == float('inf'):
        return 0.0

    dt_dB = (t_plus - t_base) / delta
    return dt_dB * buffer / t_base


def elasticity_tau(
    kappa: float,
    tau: float,
    buffer: float,
    c: float,
    s0: float = 1.0,
    threshold: float = 0.5,
    delta: float = 1e-6,
) -> float:
    """Еластичність часу перетину за τ."""
    t_base = threshold_crossing_time(kappa, tau, buffer, c, s0, threshold)
    t_plus = threshold_crossing_time(kappa, tau + delta, buffer, c, s0, threshold)

    if t_base == 0 or t_base == float('inf'):
        return 0.0

    dt_dtau = (t_plus - t_base) / delta
    return dt_dtau * tau / t_base


def elasticity_c(
    kappa: float,
    tau: float,
    buffer: float,
    c: float,
    s0: float = 1.0,
    threshold: float = 0.5,
    delta: float = 1e-6,
) -> float:
    """Еластичність часу перетину за c (рівень деградації)."""
    t_base = threshold_crossing_time(kappa, tau, buffer, c, s0, threshold)
    t_plus = threshold_crossing_time(kappa, tau, buffer, c + delta, s0, threshold)

    if t_base == 0 or t_base == float('inf'):
        return 0.0

    dt_dc = (t_plus - t_base) / delta
    return dt_dc * c / t_base


# ---------------------------------------------------------------------------
# Частка невизначеності — дельта-метод і Монте-Карло
# ---------------------------------------------------------------------------

def uncertainty_decomposition_delta(
    kappa: float,
    tau: float,
    buffer: float,
    c: float,
    sigma_kappa: float = 0.1,
    sigma_tau: float = 0.1,
    sigma_buffer: float = 0.5,
    sigma_c: float = 0.05,
    s0: float = 1.0,
    threshold: float = 0.5,
) -> Dict[str, float]:
    """Розклад невизначеності дельта-методом.

    Еталон: частка від запасу 84%.
    """
    delta = 1e-6
    t0 = threshold_crossing_time(kappa, tau, buffer, c, s0, threshold)

    partials = {}
    for name, val, sigma, param_delta in [
        ("kappa", kappa, sigma_kappa, delta),
        ("tau", tau, sigma_tau, delta),
        ("buffer", buffer, sigma_buffer, delta),
        ("c", c, sigma_c, delta),
    ]:
        if name == "kappa":
            t_plus = threshold_crossing_time(val + param_delta, tau, buffer, c, s0, threshold)
        elif name == "tau":
            t_plus = threshold_crossing_time(kappa, val + param_delta, buffer, c, s0, threshold)
        elif name == "buffer":
            t_plus = threshold_crossing_time(kappa, tau, val + param_delta, c, s0, threshold)
        else:
            t_plus = threshold_crossing_time(kappa, tau, buffer, val + param_delta, s0, threshold)

        dt = (t_plus - t0) / param_delta
        partials[name] = (dt * sigma) ** 2

    total = sum(partials.values())
    if total == 0:
        return {k: 0.0 for k in partials}
    return {k: v / total for k, v in partials.items()}


def uncertainty_decomposition_mc(
    kappa: float,
    tau: float,
    buffer: float,
    c: float,
    sigma_kappa: float = 0.1,
    sigma_tau: float = 0.1,
    sigma_buffer: float = 0.5,
    sigma_c: float = 0.05,
    s0: float = 1.0,
    threshold: float = 0.5,
    n_samples: int = 10000,
    seed: int = 42,
) -> Dict[str, float]:
    """Розклад невизначеності методом Монте-Карло."""
    rng = np.random.RandomState(seed)

    kappas = rng.normal(kappa, sigma_kappa, n_samples)
    taus = rng.normal(tau, sigma_tau, n_samples)
    buffers = rng.normal(buffer, sigma_buffer, n_samples)
    cs = rng.normal(c, sigma_c, n_samples)

    kappas = np.clip(kappas, 0.01, None)
    taus = np.clip(taus, 0.0, None)
    buffers = np.clip(buffers, 0.0, None)
    cs = np.clip(cs, 0.01, 0.99)

    t_all = np.array([
        threshold_crossing_time(k, t, b, cc, s0, threshold)
        for k, t, b, cc in zip(kappas, taus, buffers, cs)
    ])
    t_all = t_all[np.isfinite(t_all)]

    total_var = np.var(t_all)
    if total_var == 0:
        return {"kappa": 0.25, "tau": 0.25, "buffer": 0.25, "c": 0.25}

    fractions = {}
    for name, samples in [("kappa", kappas), ("tau", taus), ("buffer", buffers), ("c", cs)]:
        t_cond = np.array([
            threshold_crossing_time(
                samples[i] if name == "kappa" else kappa,
                samples[i] if name == "tau" else tau,
                samples[i] if name == "buffer" else buffer,
                samples[i] if name == "c" else c,
                s0, threshold,
            )
            for i in range(len(t_all))
        ])
        t_cond = t_cond[np.isfinite(t_cond)]
        fractions[name] = np.var(t_cond) / total_var if len(t_cond) > 1 else 0.0

    f_total = sum(fractions.values())
    if f_total > 0:
        fractions = {k: v / f_total for k, v in fractions.items()}
    return fractions


# ---------------------------------------------------------------------------
# Композиція по залежностях — формула (2.80), тв. 2.9
# ---------------------------------------------------------------------------

def compose_threshold_times(
    graph: DependencyGraph,
    target_node: str,
    degradation_levels: Dict[str, float],
) -> float:
    """Композиція часів перетину по залежностях (2.80).

    Мінімальний час з усіх шляхів до target_node.
    """
    deps = graph.get_dependencies(target_node)
    if not deps:
        node = graph.nodes[target_node]
        return threshold_crossing_time(
            node.kappa, node.tau, node.buffer,
            degradation_levels.get(target_node, 0.3),
        )

    times = []
    for edge in deps:
        source_time = compose_threshold_times(graph, edge.source, degradation_levels)
        local_time = threshold_crossing_time(
            edge.kappa, edge.tau, edge.buffer,
            degradation_levels.get(edge.source, 0.3),
        )
        times.append(source_time + local_time)

    return min(times) if times else float('inf')


# ---------------------------------------------------------------------------
# Дискретна схема — формули (Д2.40)–(Д2.43)
# ---------------------------------------------------------------------------

def discrete_service_level(
    t: float,
    t0: float,
    s0: float,
    kappa: float,
    tau: float,
    buffer: float,
    c: float,
    dt: float = 0.1,
) -> float:
    """Дискретна апроксимація рівня послуги в момент t.

    Запас витрачається зі швидкістю (1-c): при c=0.3 запас
    вичерпується за B/0.7 годин. Після вичерпання запасу рівень падає.
    """
    if t < t0 + tau:
        return s0
    effective_buffer_time = buffer / (1.0 - c) if c < 1.0 else float('inf')
    if t < t0 + tau + effective_buffer_time:
        return s0
    elapsed = t - t0 - tau - effective_buffer_time
    decay = kappa * elapsed
    return max(0.0, s0 - decay)


def simulate_service_level(
    t_start: float,
    t_end: float,
    dt: float,
    s0: float,
    kappa: float,
    tau: float,
    buffer: float,
    c: float,
) -> Tuple[np.ndarray, np.ndarray]:
    """Симуляція рівня послуги дискретною схемою.

    Повертає: (масив часу, масив рівня послуги).
    """
    times = np.arange(t_start, t_end, dt)
    levels = np.array([
        discrete_service_level(t, t_start, s0, kappa, tau, buffer, c, dt)
        for t in times
    ])
    return times, levels


# ---------------------------------------------------------------------------
# Лінгвістичні рівні в часі — формула (2.81)
# ---------------------------------------------------------------------------

def temporal_linguistic_level(
    t_hat: float,
    thresholds_hours: Tuple[float, ...] = (1.0, 4.0, 12.0, 24.0),
    labels: Tuple[str, ...] = ("критичний", "серйозний", "помірний", "низький", "мінімальний"),
) -> str:
    """Лінгвістичний рівень часу до перетину порога (2.81)."""
    for i, th in enumerate(thresholds_hours):
        if t_hat <= th:
            return labels[i]
    return labels[-1]


# ---------------------------------------------------------------------------
# Відображення «техніка → параметр графа» Π — формула (2.79)
# ---------------------------------------------------------------------------

def technique_to_graph_param(
    technique: str,
    param_mapping: Dict[str, Dict[str, float]],
) -> Dict[str, float]:
    """Відображення Π: техніка ATT&CK → зміни параметрів графа (2.79)."""
    return param_mapping.get(technique, {})
