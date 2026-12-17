"""Relaxed trust assumptions R1-R8 for the full TRU-OT protocol.

Each relaxation keeps all eight controls enabled but weakens one
assumption about the environment.  The resulting state space is explored
to identify which invariants break when the assumption fails.
"""
from __future__ import annotations

from .explorer import explore, ExplorationResult
from .state import (
    ALL_CONTROLS,
    COMMIT_COMMITTED,
    COMMIT_STABLE,
    HEALTH_SAFE,
    HEALTH_UNSAFE,
    PHASE_ACTIVE_CANDIDATE,
    PHASE_CANARY,
    PHASE_SANDBOX,
    PHASE_VERIFIED,
    SS,
    US,
    UU,
    ControlSet,
    State,
    idle_state,
)
from .transitions import LabelledEdge, activate, failed
from .transitions import successors as base_successors


RELAXATION_NAMES: dict[str, str] = {
    "R1": "Verifier misses a latently unsafe candidate",
    "R2": "Signing key is compromised",
    "R3": "Degradation is detected with delay",
    "R4": "Snapshot and emergency model are both lost",
    "R5": "Commit marker is not durable with the pointer",
    "R6": "Journal record of the commit is lost",
    "R7": "Artifact is replaced after the last digest check",
    "R8": "Restored snapshot is corrupt",
}


def _make_relaxed_successors(R: str):
    """Return a successor function that adds transitions for relaxation *R*."""

    def relaxed_successors(s: State, C: ControlSet) -> list[LabelledEdge]:
        out = base_successors(s, C)
        keep = idle_state(s.a, s.m, s.l) if s.q != "idle" else None

        if R == "R1" and s.q == PHASE_SANDBOX and s.c == US:
            out.append(("verify_miss", s._replace(q=PHASE_VERIFIED, v=1)))

        if R == "R2" and s.q in (PHASE_VERIFIED, PHASE_CANARY):
            out = [
                (l, t._replace(c=US)) if l == "tamper" else (l, t)
                for l, t in out
            ]

        if R == "R3" and s.q == PHASE_ACTIVE_CANDIDATE and s.h == HEALTH_SAFE:
            out.append(("degrade_undetected", s._replace(h=HEALTH_UNSAFE)))

        if R == "R4" and s.q == PHASE_ACTIVE_CANDIDATE:
            out = [
                (l, t) if l != "snapshot_loss" else (l, s._replace(r=0))
                for l, t in out
            ]
            if s.r == 0:
                out = [
                    (l, t) if l != "rollback" else (l, failed(s))
                    for l, t in out
                ]

        if R == "R5" and s.q == PHASE_CANARY and s.c == SS:
            out.append(("commit_torn", activate(s, C)._replace(x=COMMIT_STABLE)))
        if R == "R5" and s.q == PHASE_ACTIVE_CANDIDATE and s.x == COMMIT_STABLE:
            out = [("reconcile_marker", s._replace(x=COMMIT_COMMITTED))]

        if R == "R6" and s.q == PHASE_CANARY and s.c == SS:
            out.append(("commit_unlogged", activate(s, C)._replace(l=0)))

        if R == "R7" and s.q == PHASE_CANARY and s.c == SS:
            out.append(("commit_swapped", activate(s._replace(c=UU), C)))

        if R == "R8" and s.q == PHASE_ACTIVE_CANDIDATE:
            out.append((
                "rollback_corrupt",
                idle_state("trusted", s.m, s.l)._replace(h=HEALTH_UNSAFE, sig=0),
            ))

        return out

    return relaxed_successors


def explore_relaxation(R: str) -> ExplorationResult:
    """Explore the full protocol under relaxed assumption *R*."""
    return explore(ALL_CONTROLS, successor_fn=_make_relaxed_successors(R))


def explore_all_relaxations() -> dict[str, ExplorationResult]:
    """Explore all eight relaxations and return results keyed by R-id."""
    return {R: explore_relaxation(R) for R in RELAXATION_NAMES}
