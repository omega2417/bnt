"""TRU-OT finite-state model: state vector and domain definitions.

The state vector s = (q, a, h, sig, c, v, k, r, m, l, x) represents
the lifecycle phase, active artifact, health, signature validity,
candidate class, verification/canary flags, snapshot availability,
trusted-memory integrity, journal completeness, and commit state.
"""
from __future__ import annotations

from typing import NamedTuple


class State(NamedTuple):
    """Immutable state vector of the TRU-OT finite transition system."""

    q: str    # lifecycle phase
    a: str    # active artifact
    h: str    # health of the active artifact
    sig: int  # valid signature of the active artifact (0 or 1)
    c: str    # candidate class
    v: int    # verification completed (0 or 1)
    k: int    # canary completed (0 or 1)
    r: int    # valid immutable snapshot (0 or 1)
    m: str    # trusted-memory integrity
    l: int    # journal completeness (0 or 1)
    x: str    # commit state


# --- Lifecycle phases ---
PHASE_IDLE = "idle"
PHASE_SANDBOX = "sandbox"
PHASE_VERIFIED = "verified"
PHASE_CANARY = "canary"
PHASE_SWITCHING = "switching"
PHASE_ACTIVE_CANDIDATE = "active_candidate"
PHASE_FAILED = "failed"

PHASES = (
    PHASE_IDLE, PHASE_SANDBOX, PHASE_VERIFIED, PHASE_CANARY,
    PHASE_SWITCHING, PHASE_ACTIVE_CANDIDATE, PHASE_FAILED,
)

# --- Active artifact roles ---
ROLE_TRUSTED = "trusted"
ROLE_CANDIDATE = "candidate"
ROLE_EMERGENCY = "emergency"
ROLE_NONE = "none"

# --- Health ---
HEALTH_SAFE = "safe"
HEALTH_UNSAFE = "unsafe"
HEALTH_NONE = "none"

# --- Candidate classes: (safety, signature) ---
SS = "SS"  # safe, signed
SU = "SU"  # safe, unsigned
US = "US"  # unsafe, signed
UU = "UU"  # unsafe, unsigned
NO_CANDIDATE = "-"

CANDIDATE_CLASSES = (SS, SU, US, UU)


def is_safe(c: str) -> bool:
    """True if the candidate class has safe weights."""
    return c[0] == "S"


def is_signed(c: str) -> bool:
    """True if the candidate class carries an authorized signature."""
    return c[1] == "S"


# --- Trusted memory ---
MEMORY_TRUSTED = "trusted"
MEMORY_TAINTED = "tainted"

# --- Commit state ---
COMMIT_STABLE = "stable"
COMMIT_INCOMPLETE = "incomplete"
COMMIT_COMMITTED = "committed"

# --- Controls (the eight protective mechanisms) ---
CONTROLS = ("sig", "ver", "snap", "atom", "mon", "emg", "mem", "jrn")

CONTROL_NAMES: dict[str, str] = {
    "sig": "Signature check",
    "ver": "Predeployment verification",
    "snap": "Immutable snapshot",
    "atom": "Atomic switch",
    "mon": "Postdeployment monitor",
    "emg": "Emergency model",
    "mem": "Deferred memory commit",
    "jrn": "Append-only journal",
}

ControlSet = frozenset[str]
ALL_CONTROLS: ControlSet = frozenset(CONTROLS)

# --- Initial state ---
INIT = State(
    q=PHASE_IDLE,
    a=ROLE_TRUSTED,
    h=HEALTH_SAFE,
    sig=1,
    c=NO_CANDIDATE,
    v=0,
    k=0,
    r=0,
    m=MEMORY_TRUSTED,
    l=1,
    x=COMMIT_STABLE,
)


def idle_state(a: str, m: str, l: int) -> State:
    """Construct an idle state with the given active artifact, memory, and journal."""
    return State(
        q=PHASE_IDLE, a=a, h=HEALTH_SAFE, sig=1,
        c=NO_CANDIDATE, v=0, k=0, r=0, m=m, l=l, x=COMMIT_STABLE,
    )
