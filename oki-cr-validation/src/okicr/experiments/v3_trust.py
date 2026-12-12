"""V3 — Довіра до телеметрії і стани (М3).

Гіпотези:
  (а) правило причинності усуває використання ще не отриманих/застарілих показів;
  (б) ознаки довіри відрізняють підміну, затримку і втрату каналу;
  (в) автомат однозначно визначає стан (тв. 2.5).
"""

from __future__ import annotations

from typing import Dict, List

import numpy as np

from okicr.trust import (
    Measurement,
    TrustIndicator,
    ServiceState,
    check_causality,
    check_freshness,
    classify_trust,
    determine_state,
    is_valid_transition,
    build_transition_matrix,
    absorption_probabilities,
    compute_hash,
    verify_hash_chain,
)


def generate_synthetic_measurements(
    n: int = 1000,
    seed: int = 42,
    inject_anomalies: bool = True,
) -> List[Measurement]:
    """Згенерувати синтетичний потік вимірювань з аномаліями."""
    rng = np.random.RandomState(seed)
    measurements = []
    prev_hash = ""
    t = 0.0

    for i in range(n):
        dt = rng.exponential(1.0)
        t += dt
        value = rng.normal(0.7, 0.1)
        delay = rng.exponential(0.5)

        if inject_anomalies and rng.random() < 0.05:
            value = rng.uniform(-1, 2)  # підміна
        if inject_anomalies and rng.random() < 0.03:
            delay = rng.uniform(10, 50)  # велика затримка
        if inject_anomalies and rng.random() < 0.02:
            delay = rng.uniform(100, 500)  # втрата

        h = compute_hash(value, t, f"sensor_{i % 5}", prev_hash)
        m = Measurement(
            source_id=f"sensor_{i % 5}",
            value=value,
            timestamp_generation=t,
            timestamp_receipt=t + delay,
            uncertainty=0.0,
            hash_prev=prev_hash,
        )
        measurements.append(m)
        prev_hash = h

    return measurements


def run_v3(
    measurements: List[Measurement] | None = None,
) -> Dict:
    """Виконати V3: довіра до телеметрії.

    Параметри:
        measurements: список вимірювань. Якщо None, генеруються синтетичні.
    """
    results = {"checks": [], "trust_classification": {}, "automaton": {}}

    if measurements is None:
        measurements = generate_synthetic_measurements()

    # (а) Причинність
    current_time = max(m.timestamp_receipt for m in measurements) + 1
    causal_ok = 0
    causal_fail = 0
    fresh_ok = 0
    fresh_fail = 0
    for m in measurements:
        if check_causality(m, current_time):
            causal_ok += 1
        else:
            causal_fail += 1
        if check_freshness(m, current_time, max_age=1000):
            fresh_ok += 1
        else:
            fresh_fail += 1

    results["causality"] = {
        "passed": causal_ok,
        "failed": causal_fail,
        "total": len(measurements),
    }

    # (б) Класифікація довіри
    trust_counts = {t: 0 for t in TrustIndicator}
    for m in measurements:
        trust = classify_trust(
            m,
            expected_period=1.0,
            max_delay=5.0,
            reference_value=0.7,
            deviation_threshold=0.5,
            physical_consistency=(m.delivery_delay < 10),
        )
        trust_counts[trust] += 1

    results["trust_classification"] = {t.name: c for t, c in trust_counts.items()}

    # (в) Автомат
    state_sequence = []
    for m in measurements:
        sl = max(0.0, min(1.0, m.value))
        state = determine_state(sl)
        state_sequence.append(state)

    # Перевірка допустимості переходів
    valid_transitions = 0
    invalid_transitions = 0
    for i in range(len(state_sequence) - 1):
        if is_valid_transition(state_sequence[i], state_sequence[i + 1]):
            valid_transitions += 1
        else:
            invalid_transitions += 1

    results["automaton"] = {
        "valid_transitions": valid_transitions,
        "invalid_transitions": invalid_transitions,
        "state_distribution": {s.name: state_sequence.count(s) for s in ServiceState},
    }

    # Матриця переходів
    trans_matrix = build_transition_matrix(state_sequence)
    results["transition_matrix"] = {
        f"{s.name}->{t.name}": c
        for (s, t), c in trans_matrix.items()
        if c > 0
    }

    # Ймовірності поглинання
    abs_probs = absorption_probabilities(trans_matrix)
    results["absorption_probabilities"] = {s.name: p for s, p in abs_probs.items()}

    # Хеш-ланцюг
    chain_ok, broken_at = verify_hash_chain(measurements)
    results["hash_chain"] = {"intact": chain_ok, "broken_at": broken_at}

    return results


if __name__ == "__main__":
    r = run_v3()
    print(f"V3 Довіра до телеметрії:")
    print(f"  Причинність: {r['causality']['passed']}/{r['causality']['total']}")
    print(f"  Довіра: {r['trust_classification']}")
    print(f"  Автомат: {r['automaton']['valid_transitions']} допустимих, "
          f"{r['automaton']['invalid_transitions']} недопустимих переходів")
    print(f"  Поглинання: {r['absorption_probabilities']}")
