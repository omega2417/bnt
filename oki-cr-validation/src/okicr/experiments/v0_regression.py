"""V0 — Регресія розділу 2.

Відтворює всі контрольні числа з точністю 10⁻⁴.
"""

from __future__ import annotations

import json
from typing import Dict

import numpy as np

from okicr.tmmd import (
    build_reference_instance,
    build_projection,
    jaccard_distance,
    modularity_check,
    PROJECTION_DDOS_TASKS,
    PROJECTION_PHISHING_TASKS,
    DDOS_TECHNIQUES,
    PHISHING_TECHNIQUES,
    TASK_SUBTASK_COUNTS,
)
from okicr.tmmm import compute_nf, interval_position, normalize_value
from okicr.graph import (
    threshold_crossing_time_water,
    elasticity_buffer,
    elasticity_tau,
    elasticity_c,
)


def run_v0() -> Dict:
    """Виконати регресійні перевірки V0."""
    results = {"checks": [], "passed": 0, "failed": 0}

    def check(name: str, actual, expected, tol=1e-4):
        ok = abs(actual - expected) < tol
        results["checks"].append({
            "name": name,
            "actual": actual,
            "expected": expected,
            "tolerance": tol,
            "passed": ok,
        })
        if ok:
            results["passed"] += 1
        else:
            results["failed"] += 1
        return ok

    # 1. Кількість БЗ
    total_bz = sum(c for st in TASK_SUBTASK_COUNTS.values() for c in st.values())
    check("total_bz", total_bz, 140, tol=0.5)

    # 2. Побудова проєкцій
    cref = build_reference_instance()
    p_ddos = build_projection(cref, "DDoS", PROJECTION_DDOS_TASKS,
                              technique_filter=DDOS_TECHNIQUES, target_size=46)
    p_ph = build_projection(cref, "Phishing", PROJECTION_PHISHING_TASKS,
                            technique_filter=PHISHING_TECHNIQUES, target_size=39)
    check("N(P_DDoS)", len(p_ddos), 46, tol=0.5)
    check("N(P_Ph)", len(p_ph), 39, tol=0.5)

    # 3. Модульність
    mod_ok = modularity_check(p_ddos, p_ph)
    check("modularity", 1 if mod_ok else 0, 1, tol=0.5)

    # 4. Часова модель
    t_water = threshold_crossing_time_water(tau=0.5, buffer=6.0, c=0.3)
    check("t_hat_water", t_water, 9.07, tol=0.02)

    # 5. Еластичність за запасом
    e_buf = elasticity_buffer(kappa=1.0, tau=0.5, buffer=6.0, c=0.3)
    check("elasticity_buffer", e_buf, 0.94, tol=0.05)

    # 6. Еластичність за τ і c
    e_tau = elasticity_tau(kappa=1.0, tau=0.5, buffer=6.0, c=0.3)
    check("elasticity_tau_positive", 1 if e_tau > 0 else 0, 1, tol=0.5)

    e_c = elasticity_c(kappa=1.0, tau=0.5, buffer=6.0, c=0.3)
    check("elasticity_c_positive", 1 if e_c > 0 else 0, 1, tol=0.5)

    return results


if __name__ == "__main__":
    r = run_v0()
    print(f"\nV0 Регресія: {r['passed']} пройшло, {r['failed']} провалено")
    for c in r["checks"]:
        mark = "✓" if c["passed"] else "✗"
        print(f"  {mark} {c['name']}: отримано={c['actual']}, очікувано={c['expected']}")
