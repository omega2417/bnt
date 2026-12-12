"""V4 — Часова модель на доступності сервісів (М4).

Гіпотеза: замкнена формула (2.74)–(2.77) прогнозує момент перетину порога
не гірше за наївну модель «без запасу».
"""

from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np

from okicr.graph import (
    DependencyGraph,
    ServiceNode,
    DependencyEdge,
    threshold_crossing_time,
    simulate_service_level,
    non_compensatory_level,
    discrete_service_level,
)


def build_demo_graph() -> DependencyGraph:
    """Демонстраційний граф смарт-регіону з розділу 2."""
    g = DependencyGraph()
    g.add_node(ServiceNode("power", "Електропостачання", kappa=1.0, tau=0.0, buffer=2.0))
    g.add_node(ServiceNode("water", "Водопостачання", kappa=1.0, tau=0.5, buffer=6.0))
    g.add_node(ServiceNode("comms", "Зв'язок", kappa=0.8, tau=0.2, buffer=1.0))
    g.add_node(ServiceNode("transport", "Транспорт", kappa=0.6, tau=1.0, buffer=3.0))

    g.add_edge(DependencyEdge("power", "water", kappa=1.0, tau=0.5, buffer=6.0))
    g.add_edge(DependencyEdge("power", "comms", kappa=0.8, tau=0.2, buffer=1.0))
    g.add_edge(DependencyEdge("comms", "transport", kappa=0.6, tau=1.0, buffer=3.0))

    return g


def run_v4(
    service_level_data: Dict[str, Tuple[np.ndarray, np.ndarray]] | None = None,
) -> Dict:
    """Виконати V4: часова модель.

    Параметри:
        service_level_data: {service_id: (timestamps, levels)}.
            Якщо None, використовуються синтетичні дані.
    """
    results = {"checks": [], "predictions": [], "comparison": {}}

    # Демонстраційна симуляція
    graph = build_demo_graph()

    # Замкнена формула vs. дискретна схема
    test_cases = [
        {"name": "water_partial", "kappa": 1.0, "tau": 0.5, "buffer": 6.0, "c": 0.3},
        {"name": "comms_full", "kappa": 0.8, "tau": 0.2, "buffer": 1.0, "c": 0.5},
        {"name": "transport", "kappa": 0.6, "tau": 1.0, "buffer": 3.0, "c": 0.4},
    ]

    for case in test_cases:
        t_analytical = threshold_crossing_time(
            case["kappa"], case["tau"], case["buffer"], case["c"],
        )

        times, levels = simulate_service_level(
            0, 30, 0.01,
            s0=1.0,
            kappa=case["kappa"],
            tau=case["tau"],
            buffer=case["buffer"],
            c=case["c"],
        )

        threshold = 0.5
        crossed_indices = np.where(levels < threshold)[0]
        if len(crossed_indices) > 0:
            t_discrete = times[crossed_indices[0]]
        else:
            t_discrete = float('inf')

        t_naive = (1.0 - threshold) / (case["kappa"] * (1.0 - case["c"])) if case["c"] < 1 else float('inf')

        mae_analytical = abs(t_analytical - t_discrete)
        mae_naive = abs(t_naive - t_discrete)

        results["predictions"].append({
            "case": case["name"],
            "t_analytical": round(t_analytical, 4),
            "t_discrete": round(t_discrete, 4),
            "t_naive": round(t_naive, 4),
            "mae_analytical": round(mae_analytical, 4),
            "mae_naive": round(mae_naive, 4),
            "analytical_better": mae_analytical <= mae_naive,
        })

    # Загальна MAE
    all_mae_a = [p["mae_analytical"] for p in results["predictions"]]
    all_mae_n = [p["mae_naive"] for p in results["predictions"]]
    results["comparison"] = {
        "mean_mae_analytical": np.mean(all_mae_a),
        "mean_mae_naive": np.mean(all_mae_n),
        "analytical_wins": sum(1 for p in results["predictions"] if p["analytical_better"]),
        "total_cases": len(results["predictions"]),
    }

    return results


if __name__ == "__main__":
    r = run_v4()
    print("V4 Часова модель:")
    for p in r["predictions"]:
        mark = "✓" if p["analytical_better"] else "✗"
        print(f"  {mark} {p['case']}: аналіт={p['t_analytical']:.2f}, "
              f"дискр={p['t_discrete']:.2f}, наївна={p['t_naive']:.2f}")
    print(f"  MAE аналітична: {r['comparison']['mean_mae_analytical']:.4f}")
    print(f"  MAE наївна: {r['comparison']['mean_mae_naive']:.4f}")
