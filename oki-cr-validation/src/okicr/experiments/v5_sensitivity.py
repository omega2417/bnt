"""V5 — Чутливість і невизначеність.

Еластичність часу перетину за τ, B, c (2.77).
Частка невизначеності: дельта-метод і Монте-Карло.
"""

from __future__ import annotations

from typing import Dict

import numpy as np

from okicr.graph import (
    elasticity_buffer,
    elasticity_tau,
    elasticity_c,
    uncertainty_decomposition_delta,
    uncertainty_decomposition_mc,
)


def run_v5(
    kappa: float = 1.0,
    tau: float = 0.5,
    buffer: float = 6.0,
    c: float = 0.3,
    n_mc: int = 10_000,
    seed: int = 42,
) -> Dict:
    """Виконати V5: чутливість і невизначеність."""
    results = {}

    # Еластичності
    e_buf = elasticity_buffer(kappa, tau, buffer, c)
    e_tau = elasticity_tau(kappa, tau, buffer, c)
    e_c = elasticity_c(kappa, tau, buffer, c)

    results["elasticities"] = {
        "buffer": round(e_buf, 4),
        "tau": round(e_tau, 4),
        "c": round(e_c, 4),
    }

    # Дельта-метод
    delta_fracs = uncertainty_decomposition_delta(kappa, tau, buffer, c)
    results["uncertainty_delta"] = {k: round(v, 4) for k, v in delta_fracs.items()}

    # Монте-Карло
    mc_fracs = uncertainty_decomposition_mc(
        kappa, tau, buffer, c, n_samples=n_mc, seed=seed,
    )
    results["uncertainty_mc"] = {k: round(v, 4) for k, v in mc_fracs.items()}

    # Порівняння з розділом
    results["comparison"] = {
        "elasticity_buffer_ref": 0.94,
        "elasticity_buffer_actual": round(e_buf, 4),
        "uncertainty_buffer_ref": 0.84,
        "uncertainty_buffer_delta": round(delta_fracs.get("buffer", 0), 4),
        "uncertainty_buffer_mc": round(mc_fracs.get("buffer", 0), 4),
    }

    return results


if __name__ == "__main__":
    r = run_v5()
    print("V5 Чутливість:")
    print(f"  Еластичності: {r['elasticities']}")
    print(f"  Невизначеність (дельта): {r['uncertainty_delta']}")
    print(f"  Невизначеність (МК): {r['uncertainty_mc']}")
    print(f"  Порівняння: {r['comparison']}")
