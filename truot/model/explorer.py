"""Breadth-first exhaustive state-space exploration.

Explores all reachable states from the initial state under a given set
of controls, evaluates invariants in every state, and extracts shortest
counterexample traces via predecessor links.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Callable, Sequence

from .invariants import INVARIANTS, InvariantFn
from .state import INIT, ControlSet, State
from .transitions import LabelledEdge, successors as default_successors


@dataclass(frozen=True)
class ExplorationResult:
    """Outcome of an exhaustive search."""

    states: dict[State, tuple[State, str] | None]
    edges: list[tuple[State, str, State]]
    controls: ControlSet

    @property
    def num_states(self) -> int:
        return len(self.states)

    @property
    def num_transitions(self) -> int:
        return len(self.edges)

    @property
    def num_distinct_edges(self) -> int:
        return len({(a, b) for a, _, b in self.edges})

    def violations(self) -> dict[str, list[State]]:
        """Map each invariant to the list of reachable states that violate it."""
        return {
            name: [s for s in self.states if not fn(s)]
            for name, fn in INVARIANTS.items()
        }

    def violated_names(self) -> list[str]:
        """Invariant names that have at least one violation."""
        v = self.violations()
        return [k for k in INVARIANTS if v[k]]

    def num_violated(self) -> int:
        return len(self.violated_names())

    def violation_pairs(self) -> int:
        """Total (state, invariant) pairs with a violation."""
        return sum(len(v) for v in self.violations().values())

    def trace_to(self, s: State) -> list[str]:
        """Shortest trace of action labels from the initial state to *s*."""
        path: list[str] = []
        current = s
        while self.states[current] is not None:
            pred, label = self.states[current]  # type: ignore[misc]
            path.append(label)
            current = pred
        return path[::-1]

    def shortest_violation_trace(self, invariant: str) -> list[str] | None:
        """Shortest trace to any state violating *invariant*."""
        bad = self.violations().get(invariant, [])
        if not bad:
            return None
        return min((self.trace_to(s) for s in bad), key=len)

    def summary(self) -> tuple[int, int, str, int]:
        """(states, transitions, violated invariant digits, violation pairs)."""
        v = self.violations()
        digits = "".join(k[1] for k in INVARIANTS if v[k])
        return (self.num_states, self.num_transitions, digits, self.violation_pairs())


SuccessorFn = Callable[[State, ControlSet], list[LabelledEdge]]


def explore(
    C: ControlSet,
    *,
    inits: Sequence[State] = (INIT,),
    successor_fn: SuccessorFn | None = None,
) -> ExplorationResult:
    """Breadth-first exploration of all reachable states under controls *C*.

    Returns an ``ExplorationResult`` with predecessor links, edge list,
    and methods for invariant checking and trace extraction.
    """
    if successor_fn is None:
        successor_fn = default_successors

    seen: dict[State, tuple[State, str] | None] = {}
    edges: list[tuple[State, str, State]] = []
    queue: deque[State] = deque()

    for init in inits:
        seen[init] = None
        queue.append(init)

    while queue:
        s = queue.popleft()
        for label, t in successor_fn(s, C):
            edges.append((s, label, t))
            if t not in seen:
                seen[t] = (s, label)
                queue.append(t)

    return ExplorationResult(states=seen, edges=edges, controls=C)


# --- Named configurations from the manuscript ---

CONFIGS: dict[str, ControlSet] = {
    "Naive replacement": frozenset(),
    "Staged, nontransactional": frozenset(("sig", "ver", "mon", "emg", "mem", "jrn")),
    "Full TRU-OT": frozenset(("sig", "ver", "snap", "atom", "mon", "emg", "mem", "jrn")),
}

# Single-control ablations
from .state import ALL_CONTROLS, CONTROL_NAMES  # noqa: E402

for ctrl in ALL_CONTROLS:
    CONFIGS["No " + CONTROL_NAMES[ctrl].lower()] = ALL_CONTROLS - {ctrl}

REPORTED_COUNTS: dict[str, tuple[int, int, str, int]] = {
    "Naive replacement":              (48, 72, "12345678", 165),
    "Staged, nontransactional":       (21, 33, "12358",      9),
    "Full TRU-OT":                    (21, 35, "",            0),
    "No signature check":             (57, 99, "236",        33),
    "No predeployment verification":  (55, 89, "246",        32),
    "No immutable snapshot":          (19, 32, "5",           1),
    "No atomic switch":               (23, 36, "1238",        8),
    "No postdeployment monitor":      (22, 38, "2",           1),
    "No emergency model":             (13, 21, "12358",       5),
    "No deferred memory commit":      (38, 66, "6",          21),
    "No append-only journal":         (22, 39, "7",          21),
}
