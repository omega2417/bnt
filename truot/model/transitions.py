"""TRU-OT transition relation.

Defines the successor function for the finite transition system.  Each
enabled control adds or removes transitions; disabling all eight yields
naive replacement.  The transition relation is:

    Next = Submit | Verify | Snapshot | Canary | Commit
         | Fault  | Rollback | Emergency | Stabilize
"""
from __future__ import annotations

from typing import Sequence

from .state import (
    CANDIDATE_CLASSES,
    COMMIT_COMMITTED,
    COMMIT_INCOMPLETE,
    COMMIT_STABLE,
    HEALTH_NONE,
    HEALTH_SAFE,
    HEALTH_UNSAFE,
    MEMORY_TAINTED,
    PHASE_ACTIVE_CANDIDATE,
    PHASE_CANARY,
    PHASE_FAILED,
    PHASE_IDLE,
    PHASE_SANDBOX,
    PHASE_SWITCHING,
    PHASE_VERIFIED,
    ROLE_CANDIDATE,
    ROLE_EMERGENCY,
    ROLE_NONE,
    ROLE_TRUSTED,
    SS,
    UU,
    ControlSet,
    State,
    idle_state,
    is_safe,
    is_signed,
)

LabelledEdge = tuple[str, State]


def _activate(s: State, C: ControlSet) -> State:
    """Produce the state after the pointer atomically moves to the candidate."""
    m = MEMORY_TAINTED if ("mem" in C and not is_safe(s.c)) else s.m
    return s._replace(
        q=PHASE_ACTIVE_CANDIDATE,
        a=ROLE_CANDIDATE,
        h=HEALTH_SAFE if is_safe(s.c) else HEALTH_UNSAFE,
        sig=1 if is_signed(s.c) else 0,
        x=COMMIT_COMMITTED,
        m=m,
    )


def _failed(s: State) -> State:
    """The node enters the failed state: no active model."""
    return s._replace(
        q=PHASE_FAILED, a=ROLE_NONE, h=HEALTH_NONE, sig=0, x=COMMIT_INCOMPLETE,
    )


def _active_transitions(s: State, C: ControlSet) -> list[LabelledEdge]:
    """Transitions while the candidate serves (phase = active_candidate)."""
    t_idle = idle_state(ROLE_TRUSTED, s.m, s.l)
    e_idle = idle_state(ROLE_EMERGENCY, s.m, s.l)

    if s.r:
        rec = t_idle
    elif "emg" in C:
        rec = e_idle
    else:
        rec = _failed(s)

    out: list[LabelledEdge] = [("stabilize", t_idle)]

    if s.h == HEALTH_SAFE and "mon" not in C:
        out.append(("degrade", s._replace(h=HEALTH_UNSAFE)))
    else:
        out.append(("rollback", rec))

    if s.r:
        loss_target = e_idle if "emg" in C else s._replace(r=0)
        out.append(("snapshot_loss", loss_target))

    return out


def successors(s: State, C: ControlSet) -> list[LabelledEdge]:
    """Return all (label, successor) pairs for state *s* under controls *C*."""
    out: list[LabelledEdge] = []
    keep = idle_state(s.a, s.m, s.l)

    if s.q == PHASE_IDLE:
        for c in CANDIDATE_CLASSES:
            m = s.m
            if "mem" not in C and not is_safe(c):
                m = MEMORY_TAINTED
            out.append((
                "submit_" + c,
                s._replace(
                    q=PHASE_SANDBOX, c=c, m=m,
                    l=s.l if "jrn" in C else 0,
                ),
            ))

    elif s.q == PHASE_SANDBOX:
        ok = (is_signed(s.c) or "sig" not in C) and (is_safe(s.c) or "ver" not in C)
        if ok:
            label = "verify" if "ver" in C else "bypass"
            out.append((label, s._replace(q=PHASE_VERIFIED, v=1 if "ver" in C else 0)))
        else:
            out.append(("reject", keep))

    elif s.q == PHASE_VERIFIED:
        if "sig" in C and not is_signed(s.c):
            out.append(("reject_digest", keep))
        else:
            if "snap" in C and s.r == 0:
                out.append(("snapshot", s._replace(r=1)))
            else:
                out.append(("canary", s._replace(q=PHASE_CANARY, k=1)))
                if s.c == SS:
                    out.append(("tamper", s._replace(c=UU)))

    elif s.q == PHASE_CANARY:
        if "sig" in C and not is_signed(s.c):
            out.append(("reject_digest", keep))
        else:
            if "atom" in C:
                out.append(("commit", _activate(s, C)))
                out.append(("fault_before_commit", keep))
            else:
                out.append((
                    "begin_switch",
                    s._replace(
                        q=PHASE_SWITCHING, a=ROLE_NONE, h=HEALTH_NONE,
                        sig=0, x=COMMIT_INCOMPLETE,
                    ),
                ))
            if s.c == SS:
                out.append(("tamper", s._replace(c=UU)))

    elif s.q == PHASE_SWITCHING:
        out.append(("finish_switch", _activate(s, C)))
        out.append(("power_loss", s._replace(q=PHASE_FAILED)))

    elif s.q == PHASE_FAILED:
        if "emg" in C:
            out.append(("emergency", idle_state(ROLE_EMERGENCY, s.m, s.l)))

    elif s.q == PHASE_ACTIVE_CANDIDATE:
        out.extend(_active_transitions(s, C))

    return out


# Expose internal helpers for relaxation overrides
activate = _activate
failed = _failed
