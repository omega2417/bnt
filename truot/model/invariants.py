"""TRU-OT safety and availability invariants I1-I8.

Each invariant is a predicate on the state vector that must hold in
every reachable state.  Together they cover availability, health,
provenance, gate ordering, recoverability, trusted memory, traceability,
and commit consistency.
"""
from __future__ import annotations

from typing import Callable

from .state import (
    COMMIT_COMMITTED,
    COMMIT_INCOMPLETE,
    HEALTH_SAFE,
    MEMORY_TRUSTED,
    ROLE_CANDIDATE,
    ROLE_NONE,
    ROLE_TRUSTED,
    State,
)

InvariantFn = Callable[[State], bool]


def i1(s: State) -> bool:
    """I1: The system always has an active model (a != none)."""
    return s.a != ROLE_NONE


def i2(s: State) -> bool:
    """I2: The active model is known to be safe (h = safe)."""
    return s.h == HEALTH_SAFE


def i3(s: State) -> bool:
    """I3: The active artifact has a valid signature (sig = 1)."""
    return s.sig == 1


def i4(s: State) -> bool:
    """I4: A serving candidate has passed both gates (v=1 and k=1)."""
    return s.a != ROLE_CANDIDATE or (s.v == 1 and s.k == 1)


def i5(s: State) -> bool:
    """I5: A serving candidate has a previous-version snapshot (r=1)."""
    return s.a != ROLE_CANDIDATE or s.r == 1


def i6(s: State) -> bool:
    """I6: Trusted memory is not tainted (m = trusted)."""
    return s.m == MEMORY_TRUSTED


def i7(s: State) -> bool:
    """I7: The journal is complete (l = 1)."""
    return s.l == 1


def i8(s: State) -> bool:
    """I8: Commit marker and serving role are consistent."""
    return (
        (s.x == COMMIT_COMMITTED) == (s.a == ROLE_CANDIDATE)
        and (s.x != COMMIT_INCOMPLETE or s.a == ROLE_TRUSTED)
    )


INVARIANTS: dict[str, InvariantFn] = {
    "I1": i1, "I2": i2, "I3": i3, "I4": i4,
    "I5": i5, "I6": i6, "I7": i7, "I8": i8,
}

INVARIANT_DESCRIPTIONS: dict[str, str] = {
    "I1": "No active model",
    "I2": "Active model known to be unsafe",
    "I3": "Active artifact without a valid signature",
    "I4": "Candidate active without both gates",
    "I5": "Candidate active without a previous version",
    "I6": "Unapproved data in trusted memory",
    "I7": "Critical transition not traceable",
    "I8": "Serving state and commit marker disagree",
}


def check_invariants(s: State) -> dict[str, bool]:
    """Evaluate all eight invariants; True means the invariant holds."""
    return {name: fn(s) for name, fn in INVARIANTS.items()}


def violated_invariants(s: State) -> list[str]:
    """Return names of invariants violated in state *s*."""
    return [name for name, fn in INVARIANTS.items() if not fn(s)]
