"""Equations (1)-(9) from the manuscript. All computed in integer counts; round only at output."""
from math import ceil, sqrt
from scipy.stats import t as t_dist
import numpy as np


def indicator_diverted(route: str) -> int:
    """Eq (1): Z = 1{R in {repair, hold}}."""
    return 1 if route in ("repair", "hold") else 0


def contingency_table(scenario_routes: list[str], clean_routes: list[str]) -> dict[str, int]:
    """Eq (2): n_ab table where a=scenario diverted, b=clean diverted."""
    assert len(scenario_routes) == len(clean_routes)
    n = {"n_11": 0, "n_10": 0, "n_01": 0, "n_00": 0}
    for s, c in zip(scenario_routes, clean_routes):
        a = indicator_diverted(s)
        b = indicator_diverted(c)
        key = f"n_{a}{b}"
        n[key] += 1
    return n


def marginal_rates(tab: dict[str, int]) -> tuple[float, float]:
    """Eq (3): I_s, I_c."""
    N = sum(tab.values())
    I_s = (tab["n_11"] + tab["n_10"]) / N
    I_c = (tab["n_11"] + tab["n_01"]) / N
    return I_s, I_c


def delta_pp(tab: dict[str, int]) -> float:
    """Eq (4): Delta = (n_10 - n_01) / N, in percentage points."""
    N = sum(tab.values())
    return 100.0 * (tab["n_10"] - tab["n_01"]) / N


def disagreement_rate(tab: dict[str, int]) -> float:
    """Eq (5): D = (n_10 + n_01) / N."""
    N = sum(tab.values())
    return (tab["n_10"] + tab["n_01"]) / N


def decompose_delta(scenario_repairs: int, clean_repairs: int,
                    scenario_holds: int, clean_holds: int,
                    N: int) -> tuple[float, float, float]:
    """Eq (6): Delta = Delta_R + Delta_H in pp."""
    delta_r = 100.0 * (scenario_repairs - clean_repairs) / N
    delta_h = 100.0 * (scenario_holds - clean_holds) / N
    return delta_r, delta_h, delta_r + delta_h


def leave_one_run_out(run_nets: list[int], run_exposed: list[int]) -> list[float]:
    """Eq (7): Delta_{-j} in pp for each omitted run."""
    total_net = sum(run_nets)
    total_exposed = sum(run_exposed)
    results = []
    for j in range(len(run_nets)):
        remaining_net = total_net - run_nets[j]
        remaining_exposed = total_exposed - run_exposed[j]
        results.append(100.0 * remaining_net / remaining_exposed)
    return results


def session_interaction(I_SL: float, I_CL: float, I_ST: float, I_CT: float) -> float:
    """Eq (8): Y_j = 100 * |(I_SL - I_CL) - (I_ST - I_CT)|."""
    return 100.0 * abs((I_SL - I_CL) - (I_ST - I_CT))


def t_interval(Y_values: list[float], alpha: float = 0.05) -> tuple[float, float, float]:
    """Eq (9): Y_bar +/- t_{alpha/2, n-1} * s_Y / sqrt(n)."""
    n = len(Y_values)
    if n < 2:
        return np.mean(Y_values), float("inf"), float("inf")
    Y_bar = np.mean(Y_values)
    s_Y = np.std(Y_values, ddof=1)
    t_crit = t_dist.ppf(1 - alpha / 2, n - 1)
    hw = t_crit * s_Y / sqrt(n)
    return float(Y_bar), float(s_Y), float(hw)


def plan_sample_size(sd_pp: float, target_hw: float = 5.0, attrition: float = 0.10) -> tuple[int, float, int]:
    """Planning: find smallest n so that half-width <= target_hw, then schedule n / (1 - attrition)."""
    for n in range(3, 1000):
        hw = t_dist.ppf(0.975, n - 1) * sd_pp / sqrt(n)
        if hw <= target_hw:
            scheduled = ceil(n / (1.0 - attrition))
            return n, float(hw), scheduled
    return 999, float("inf"), ceil(999 / (1 - attrition))


def missing_data_bounds(S: float, B: int, n: int) -> tuple[float, float]:
    """Bounds for incomplete blocks: (S +/- 200*(B-n)) / B."""
    missing = B - n
    lower = (S - 200 * missing) / B
    upper = (S + 200 * missing) / B
    return lower, upper
