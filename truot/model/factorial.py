"""Balanced 2^8 factorial over all control combinations.

Computes for every subset of the eight controls:
- reachable states, transitions, violated invariants, violation pairs
- unique minimal sufficient control set for each invariant
- Shapley value of each control for each invariant
- monotonicity verification (adding a control never harms)
- distribution of held invariants by number of enabled controls
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field
from typing import Any

from .explorer import explore
from .invariants import INVARIANTS
from .state import ALL_CONTROLS, CONTROLS, ControlSet


def _powerset(items: tuple[str, ...]) -> list[ControlSet]:
    """All 2^n subsets of *items*."""
    return [
        frozenset(combo)
        for r in range(len(items) + 1)
        for combo in itertools.combinations(items, r)
    ]


@dataclass
class FactorialResult:
    """Results of the full 2^8 factorial analysis."""

    grid: dict[ControlSet, dict[str, Any]]
    held: dict[ControlSet, frozenset[str]]
    minimal: dict[str, list[list[str]]]
    shapley: dict[str, dict[str, float]]
    nonmonotone: list[Any]
    held_by_size: dict[int, list[float]]

    @property
    def all_hold_configs(self) -> list[list[str]]:
        """Configurations where all eight invariants hold."""
        return [sorted(C, key=CONTROLS.index) for C in self.grid if len(self.held[C]) == 8]


def run_factorial() -> FactorialResult:
    """Execute the full 2^8 factorial analysis."""
    subsets = _powerset(CONTROLS)
    grid: dict[ControlSet, dict[str, Any]] = {}

    for C in subsets:
        result = explore(C)
        v = result.violations()
        grid[C] = {
            "states": result.num_states,
            "trans": result.num_transitions,
            "viol": [k for k in INVARIANTS if v[k]],
            "pairs": result.violation_pairs(),
        }

    held: dict[ControlSet, frozenset[str]] = {
        C: frozenset(INVARIANTS) - set(g["viol"]) for C, g in grid.items()
    }

    # Minimal sufficient control sets per invariant
    minimal: dict[str, list[list[str]]] = {}
    for inv in INVARIANTS:
        ok = [C for C in grid if inv in held[C]]
        mins = [
            sorted(C, key=CONTROLS.index)
            for C in ok
            if not any(D < C for D in ok)
        ]
        minimal[inv] = sorted(mins, key=lambda x: (len(x), x))

    # Monotonicity check: adding a control should never break an invariant
    nonmonotone = [
        (sorted(C), c, sorted(held[C] - held[C | {c}]))
        for C in grid
        for c in CONTROLS
        if c not in C and not held[C] <= held[C | {c}]
    ]

    # Shapley values
    n = len(CONTROLS)
    weights = [
        math.factorial(k) * math.factorial(n - k - 1) / math.factorial(n)
        for k in range(n)
    ]
    shapley: dict[str, dict[str, float]] = {}
    for c in CONTROLS:
        shapley[c] = {}
        for inv in INVARIANTS:
            shapley[c][inv] = sum(
                weights[len(C)] * (int(inv in held[C | {c}]) - int(inv in held[C]))
                for C in grid
                if c not in C
            )

    # Distribution by number of enabled controls
    dist: dict[int, list[int]] = {}
    for C in grid:
        dist.setdefault(len(C), []).append(len(held[C]))
    held_by_size = {
        k: [min(v), sum(v) / len(v), max(v), len(v)]
        for k, v in sorted(dist.items())
    }

    return FactorialResult(
        grid=grid,
        held=held,
        minimal=minimal,
        shapley=shapley,
        nonmonotone=nonmonotone,
        held_by_size=held_by_size,
    )
