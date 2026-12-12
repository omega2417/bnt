"""V6 — Порівняння з альтернативами.

RES (2.45) і некомпенсаторна оцінка порівнюються з:
  - простим середнім нормованих метрик;
  - зваженою сумою без інтервальної шкали.
"""

from __future__ import annotations

from typing import Dict

import numpy as np

from okicr.tmmm import (
    compute_nf,
    degraded_res,
    weakest_link_score,
    simple_average,
    weighted_sum_no_scale,
)


def run_v6(
    n_bootstrap: int = 1000,
    seed: int = 42,
) -> Dict:
    """Виконати V6: порівняння з альтернативами."""
    rng = np.random.RandomState(seed)
    results = {"degradation_sensitivity": [], "rank_stability": {}}

    # Демонстраційні метрики (10 БЗ, по 5 метрик)
    base_values = rng.uniform(0.5, 1.0, size=(10, 5))
    weights = rng.uniform(0.5, 1.5, size=5)

    # Чутливість до деградації найслабшого БЗ
    weakest_bz = np.argmin(np.mean(base_values, axis=1))
    degradation_fracs = [0.0, 0.1, 0.2, 0.3, 0.5]

    for frac in degradation_fracs:
        degraded = base_values.copy()
        degraded[weakest_bz] *= (1.0 - frac)

        bz_res = np.array([compute_nf(row, weights) for row in degraded])
        bz_avg = np.array([simple_average(row) for row in degraded])
        bz_wns = np.array([weighted_sum_no_scale(row, weights) for row in degraded])

        results["degradation_sensitivity"].append({
            "fraction": frac,
            "res_overall": float(np.mean(bz_res)),
            "weakest_link": float(np.min(bz_res)),
            "simple_avg": float(np.mean(bz_avg)),
            "weighted_no_scale": float(np.mean(bz_wns)),
        })

    # Стабільність рангу при бутстрепі
    methods = {
        "RES": lambda vals: compute_nf(vals, weights),
        "simple_avg": lambda vals: simple_average(vals),
        "weighted_no_scale": lambda vals: weighted_sum_no_scale(vals, weights),
    }

    for method_name, method_fn in methods.items():
        base_ranks = np.argsort([method_fn(row) for row in base_values])
        rank_changes = 0
        for _ in range(n_bootstrap):
            noise = rng.normal(0, 0.05, size=base_values.shape)
            perturbed = np.clip(base_values + noise, 0, 1)
            new_ranks = np.argsort([method_fn(row) for row in perturbed])
            if not np.array_equal(base_ranks, new_ranks):
                rank_changes += 1

        results["rank_stability"][method_name] = {
            "changes": rank_changes,
            "total": n_bootstrap,
            "stability": 1.0 - rank_changes / n_bootstrap,
        }

    return results


if __name__ == "__main__":
    r = run_v6()
    print("V6 Порівняння з альтернативами:")
    print("  Деградація:")
    for d in r["degradation_sensitivity"]:
        print(f"    {d['fraction']:.0%}: RES={d['res_overall']:.3f}, "
              f"avg={d['simple_avg']:.3f}, wns={d['weighted_no_scale']:.3f}")
    print("  Стабільність рангу:")
    for m, s in r["rank_stability"].items():
        print(f"    {m}: {s['stability']:.1%}")
