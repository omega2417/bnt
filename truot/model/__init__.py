"""TRU-OT finite-state model for transactional update of adaptive OT cybersecurity models.

This package provides:
- ``state``: state vector, domains, controls, initial state
- ``transitions``: the transition relation (successor function)
- ``invariants``: the eight safety/availability invariants I1-I8
- ``explorer``: BFS exploration, reachability, trace extraction
- ``factorial``: full 2^8 factorial analysis with Shapley attribution
- ``relaxations``: eight relaxed trust assumptions R1-R8
"""
from .state import (
    ALL_CONTROLS,
    CANDIDATE_CLASSES,
    CONTROLS,
    CONTROL_NAMES,
    INIT,
    ControlSet,
    State,
    idle_state,
    is_safe,
    is_signed,
)
from .transitions import successors
from .invariants import (
    INVARIANTS,
    INVARIANT_DESCRIPTIONS,
    check_invariants,
    violated_invariants,
)
from .explorer import (
    CONFIGS,
    REPORTED_COUNTS,
    ExplorationResult,
    explore,
)

__all__ = [
    "ALL_CONTROLS",
    "CANDIDATE_CLASSES",
    "CONFIGS",
    "CONTROLS",
    "CONTROL_NAMES",
    "ControlSet",
    "ExplorationResult",
    "INIT",
    "INVARIANT_DESCRIPTIONS",
    "INVARIANTS",
    "REPORTED_COUNTS",
    "State",
    "check_invariants",
    "explore",
    "idle_state",
    "is_safe",
    "is_signed",
    "successors",
    "violated_invariants",
]
