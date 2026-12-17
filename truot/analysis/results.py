"""Statistical analysis utilities for TRU-OT experiments.

Provides Clopper-Pearson exact confidence intervals, failure-probability
upper bounds, state-conformance metrics, and recovery-time calculation.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from scipy.stats import beta as beta_dist


def clopper_pearson(
    x: int, n: int, alpha: float = 0.05
) -> tuple[float, float]:
    """Exact (Clopper-Pearson) two-sided confidence interval for a binomial proportion.

    Args:
        x: Number of successes (failures observed).
        n: Number of trials.
        alpha: Significance level (default 0.05 for 95% CI).

    Returns:
        (lower, upper) bounds of the confidence interval.
    """
    if n == 0:
        return (0.0, 1.0)
    lo = 0.0 if x == 0 else float(beta_dist.ppf(alpha / 2, x, n - x + 1))
    hi = 1.0 if x == n else float(beta_dist.ppf(1 - alpha / 2, x + 1, n - x))
    return (lo, hi)


def failure_upper_bound(n: int, beta: float = 0.05) -> float:
    """One-sided upper bound on failure probability after n failure-free trials.

    From Equation (21): p_U = 1 - β^(1/n).

    Args:
        n: Number of failure-free trials.
        beta: Confidence level complement (default 0.05 for 95%).

    Returns:
        Upper bound on failure probability.
    """
    if n <= 0:
        return 1.0
    return 1.0 - beta ** (1.0 / n)


def recovery_time(
    t_f: float, t_d: float, t_r: float
) -> tuple[float, float, float]:
    """Compute recovery time from Equation (22).

    T_rec = |t_d - t_f| + |t_r - t_d|

    Args:
        t_f: Fault injection time.
        t_d: First monitor alarm time.
        t_r: First window scored by a restored signed version.

    Returns:
        (detection_time, restoration_time, total_recovery_time)
    """
    detection = abs(t_d - t_f)
    restoration = abs(t_r - t_d)
    return (detection, restoration, detection + restoration)


def state_conformance(
    observed_states: list[tuple[Any, ...]],
    reachable_states: set[tuple[Any, ...]],
) -> float:
    """State conformance κ_s from Equation (19).

    κ_s = (1/n) Σ 1[α(y_i) ∈ α(Reach(C))]

    Args:
        observed_states: Sequence of observed abstract state tuples.
        reachable_states: Set of reachable abstract state tuples from the model.

    Returns:
        Fraction of observed states that map to the model's reachable set.
    """
    if not observed_states:
        return 1.0
    conforming = sum(1 for s in observed_states if s in reachable_states)
    return conforming / len(observed_states)


def load_jsonl(path: Path | str) -> list[dict[str, Any]]:
    """Load a JSON Lines file into a list of dicts."""
    records: list[dict[str, Any]] = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def aggregate_experiment_a(
    trials: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Aggregate Experiment A trial records by configuration.

    Returns per-configuration summary: trial count, kill count, observed
    invariant violations, predicted vs observed agreement, and conformance.
    """
    from truot.model.explorer import CONFIGS, REPORTED_COUNTS

    configs: dict[str, dict[str, Any]] = {}
    for name in CONFIGS:
        rows = [t for t in trials if t["config"] == name]
        if not rows:
            continue
        predicted = ["I" + c for c in REPORTED_COUNTS[name][2]]
        observed_set: set[str] = set()
        pre_set: set[str] = set()
        killed = 0
        for r in rows:
            observed_set.update(r.get("viol", []))
            pre_set.update(r.get("pre", []))
            if r.get("killed"):
                killed += 1
        observed = sorted(observed_set)
        configs[name] = {
            "trials": len(rows),
            "killed": killed,
            "predicted": predicted,
            "observed": observed,
            "agree": predicted == observed,
            "pre_detection": sorted(pre_set),
        }
    return configs


def aggregate_experiment_b(
    trials: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Aggregate Experiment B trial records by mechanism and size.

    Returns per-cell summary with gap statistics, kill counts, failure
    rates, and confidence intervals.
    """
    import numpy as np

    cells: dict[str, dict[str, Any]] = {}
    mechanisms = ("stop-copy-start", "in-place pointer", "atomic rename")
    sizes = ("0.1 MB", "1 MB", "10 MB")

    for mech in mechanisms:
        for size in sizes:
            key = f"{mech}|{size}"
            gap_rows = [
                r for r in trials
                if r["part"] == "gap" and r["mech"] == mech and r["size"] == size
            ]
            kill_rows = [
                r for r in trials
                if r["part"] == "kill" and r["mech"] == mech and r["size"] == size
            ]
            if not gap_rows:
                continue

            gaps = np.array([r["gap"] / 1e6 for r in gap_rows])
            durs = np.array([r["dur"] / 1e6 for r in gap_rows])
            killed_rows = [r for r in kill_rows if r.get("killed")]
            invalid = sum(1 for r in killed_rows if not r.get("valid_after"))
            n_killed = len(killed_rows)
            lo, hi = clopper_pearson(invalid, n_killed) if n_killed else (0.0, 1.0)

            cells[key] = {
                "n_gap": len(gap_rows),
                "gap_median_ms": float(np.median(gaps)),
                "gap_p95_ms": float(np.percentile(gaps, 95)),
                "gap_max_ms": float(np.max(gaps)),
                "gaps_observed": int((gaps > 0).sum()),
                "update_median_ms": float(np.median(durs)),
                "n_kills": len(kill_rows),
                "n_killed": n_killed,
                "invalid_after_kill": invalid,
                "failure_rate": invalid / n_killed if n_killed else 0.0,
                "ci_95": (lo, hi),
            }

    atomic_killed = sum(
        v["n_killed"] for k, v in cells.items() if k.startswith("atomic")
    )
    atomic_invalid = sum(
        v["invalid_after_kill"] for k, v in cells.items() if k.startswith("atomic")
    )
    if atomic_killed > 0 and atomic_invalid == 0:
        cells["atomic_pooled"] = {
            "n_killed": atomic_killed,
            "invalid": atomic_invalid,
            "upper_95_one_sided": failure_upper_bound(atomic_killed),
        }

    return cells
