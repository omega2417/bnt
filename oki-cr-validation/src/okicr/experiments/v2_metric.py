"""V2 — Метрична модель на операційних даних (М2).

Гіпотези:
  (а) шкала (2.36)–(2.37) є розбиттям діапазону (тв. 2.4);
  (б) RES (2.45) монотонно спадає при керованому погіршенні;
  (в) розбіжності шкали у тих самих типах метрик.
"""

from __future__ import annotations

from typing import Dict, List

import numpy as np

from okicr.tmmm import (
    compute_nf,
    compute_res,
    normalize_value,
    interval_position,
    degraded_res,
    wilson_interval,
    MetricDescriptor,
)
from okicr.tmmd import build_reference_instance, build_projection, modularity_check, Projection


def run_v2(
    metric_values: Dict[str, np.ndarray] | None = None,
    boundary_points: Dict[str, tuple] | None = None,
) -> Dict:
    """Виконати V2: метрична модель.

    Параметри:
        metric_values: {bz_code: масив нормованих значень метрик}
        boundary_points: {bz_code: кортеж межових точок}
    """
    results = {"checks": [], "degradation_curves": [], "modularity_tests": []}
    rng = np.random.RandomState(42)

    # Демонстраційні дані
    if metric_values is None:
        metric_values = {}
        for i in range(10):
            metric_values[f"BZ_{i}"] = rng.uniform(0.5, 1.0, size=5)

    if boundary_points is None:
        boundary_points = {k: (0.2, 0.4, 0.6, 0.8) for k in metric_values}

    # (а) Розбиття: кожне значення має одну позицію
    partition_ok = True
    for bz_code, values in metric_values.items():
        bp = boundary_points.get(bz_code, (0.2, 0.4, 0.6, 0.8))
        for v in values:
            p_star, norm = interval_position(v, bp)
            if not (isinstance(p_star, int) and p_star >= 0):
                partition_ok = False
    results["partition_test"] = partition_ok

    # (б) Монотонність RES при деградації
    degradation_fracs = [0.0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5]
    for bz_code, values in list(metric_values.items())[:3]:
        base_nf = compute_nf(values)
        curve = []
        prev_res = base_nf
        monotone = True
        for frac in degradation_fracs:
            deg_values = values * (1.0 - frac)
            res = compute_nf(deg_values)
            if res > prev_res + 1e-10:
                monotone = False
            prev_res = res
            curve.append({"degradation": frac, "res": res})
        results["degradation_curves"].append({
            "bz_code": bz_code,
            "curve": curve,
            "monotone": monotone,
        })

    # (в) Розбіжності шкали
    discrepancies = 0
    total_checks = 0
    for bz_code, values in metric_values.items():
        bp = boundary_points.get(bz_code, (0.2, 0.4, 0.6, 0.8))
        for v in values:
            p_star, _ = interval_position(v, bp)
            ling_idx = min(int(v * len(bp)), len(bp) - 1)
            total_checks += 1
            if p_star != ling_idx:
                discrepancies += 1
    results["scale_discrepancies"] = {
        "count": discrepancies,
        "total": total_checks,
    }

    # Модульність на парах проєкцій
    cref = build_reference_instance()
    bz_codes = sorted(cref.measures.keys())
    n_pairs = 0
    n_modular = 0
    for _ in range(100):
        s1 = frozenset(rng.choice(bz_codes, size=rng.randint(5, 30), replace=False))
        s2 = frozenset(rng.choice(bz_codes, size=rng.randint(5, 30), replace=False))
        p1 = Projection("P1", s1)
        p2 = Projection("P2", s2)
        n_pairs += 1
        if modularity_check(p1, p2):
            n_modular += 1
    results["modularity_tests"] = {"pairs": n_pairs, "modular": n_modular}

    # Довірчі інтервали Вілсона
    wilson_examples = []
    for n in [5, 8, 10, 12]:
        k = rng.binomial(n, 0.7)
        lo, hi = wilson_interval(k, n)
        wilson_examples.append({"n": n, "k": k, "interval": [lo, hi]})
    results["wilson_intervals"] = wilson_examples

    return results


if __name__ == "__main__":
    r = run_v2()
    print(f"V2 Метрична модель:")
    print(f"  Розбиття: {'✓' if r['partition_test'] else '✗'}")
    for dc in r["degradation_curves"]:
        print(f"  {dc['bz_code']}: монотонність {'✓' if dc['monotone'] else '✗'}")
    print(f"  Розбіжності: {r['scale_discrepancies']['count']} / {r['scale_discrepancies']['total']}")
