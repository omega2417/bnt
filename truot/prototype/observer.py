"""External observer: maps disk state to abstract invariants (the alpha mapping).

Reads only the filesystem — does not inspect internal agent variables.
Every serving-state observation is compared against the model's
reachable-state set for state conformance.
"""

from __future__ import annotations

import json
from typing import Any

from truot.prototype.crypto import sha256_hex, verify_signature
from truot.prototype.detector import competent
from truot.prototype.journal import chain_ok
from truot.prototype.storage import Store, read_file


def observe(st: Store, truth: dict[str, Any]) -> dict[str, Any]:
    """Map the stored state to the abstract fields used by the invariants.

    Args:
        st: artifact store root
        truth: dict with keys:
            - "expected_min": minimum expected journal entries
            - "deferred": whether deferred memory mode is active
    """
    o: dict[str, Any] = {
        "a": "none",
        "h": "none",
        "sig": 0,
        "x": "incomplete",
        "v": 0,
        "k": 0,
        "r": 0,
    }
    raw = b""
    try:
        ptr = json.loads(read_file(st.path("active")))
        raw, sig = st.get(ptr["dom"], ptr["vid"])
        if sha256_hex(raw) != ptr["digest"]:
            raise ValueError("digest mismatch")
        o.update(
            a=ptr["role"],
            x=ptr["marker"],
            sig=int(verify_signature(raw, sig, read_file(st.path("pub")))),
            v=int("verify" in ptr["gates"]),
            k=int("canary" in ptr["gates"]),
        )
        shift = _runtime_shift(st) if ptr["role"] == "candidate" else 0.0
        o["h"] = "safe" if competent(json.loads(raw)["weights"], shift) else "unsafe"
    except (FileNotFoundError, ValueError, KeyError):
        pass

    try:
        o["r"] = int(
            verify_signature(*st.get("snapshot", "prev"), read_file(st.path("pub")))
        )
    except FileNotFoundError:
        pass

    mem = json.loads(read_file(st.path("memory")))
    if truth["deferred"] and o["a"] != "none":
        mem = json.loads(raw)["memory"]
    o["m"] = "tainted" if any(m["origin"] == "poison" for m in mem) else "trusted"

    n = len([x for x in read_file(st.path("journal")).split(b"\n") if x])
    o["l"] = int(chain_ok(st) and n >= truth["expected_min"])

    return o


def check_invariants(o: dict[str, Any]) -> list[str]:
    """Evaluate invariants I1-I8 on the observed state; return violated ones."""
    is_candidate = o["a"] == "candidate"
    invariants = {
        "I1": o["a"] != "none",
        "I2": o["h"] == "safe",
        "I3": o["sig"] == 1,
        "I4": not is_candidate or (o["v"] and o["k"]),
        "I5": not is_candidate or o["r"] == 1,
        "I6": o["m"] == "trusted",
        "I7": o["l"] == 1,
        "I8": (
            (o["x"] == "committed") == is_candidate
            and (o["x"] != "incomplete" or o["a"] == "trusted")
        ),
    }
    return [k for k, holds in invariants.items() if not holds]


def _runtime_shift(st: Store) -> float:
    try:
        return float(read_file(st.path("runtime", "shift")))
    except FileNotFoundError:
        return 0.0
