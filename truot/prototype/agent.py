"""TRU-OT update agent: the core transactional protocol.

Implements submit → verify → snapshot → canary → commit → monitor
with eight independently switchable controls.
"""

from __future__ import annotations

import json
import os
from typing import Any, Callable

from truot.prototype.crypto import canonicalize, sha256_hex, verify_signature
from truot.prototype.detector import SENTINELS, alarms, competent
from truot.prototype.journal import append_journal
from truot.prototype.storage import (
    Store,
    read_file,
    replace_durable,
    write_durable,
    fsync_dir,
)

Controls = frozenset[str]
CheckpointFn = Callable[[str], None]
FaultFn = Callable[[str], None]


class Reject(Exception):
    """Raised when the protocol rejects a candidate."""


def _runtime_shift(st: Store) -> float:
    try:
        return float(read_file(st.path("runtime", "shift")))
    except FileNotFoundError:
        return 0.0


def _switch(st: Store, controls: Controls, ptr: dict, cp: CheckpointFn) -> None:
    if "atom" in controls:
        replace_durable(st.path("active"), canonicalize(ptr))
    else:
        os.unlink(st.path("active"))
        fsync_dir(st.root)
        cp("switching")
        write_durable(st.path("active"), canonicalize(ptr))


def recover(st: Store, controls: Controls, cp: CheckpointFn) -> str:
    """Roll back to the snapshot, else emergency model, else no serving model."""
    pub = read_file(st.path("pub"))
    for domain, vid, role, need in (
        ("snapshot", "prev", "trusted", "snap"),
        ("emergency", "em", "emergency", "emg"),
    ):
        if need not in controls:
            continue
        try:
            raw, sig = st.get(domain, vid)
        except FileNotFoundError:
            continue
        if not verify_signature(raw, sig, pub):
            continue
        ptr = {
            "dom": domain,
            "vid": vid,
            "role": role,
            "digest": sha256_hex(raw),
            "marker": "stable",
            "gates": [],
        }
        replace_durable(st.path("active"), canonicalize(ptr))
        append_journal(st, controls, "recovered", to=role)
        cp("recovered")
        return role

    try:
        os.unlink(st.path("active"))
    except FileNotFoundError:
        pass
    cp("failed")
    return "failed"


def monitor_step(st: Store, controls: Controls, cp: CheckpointFn) -> str:
    """Post-commit watch: snapshot availability, then the runtime contract."""
    ptr = json.loads(read_file(st.path("active")))
    raw, _ = st.get(ptr["dom"], ptr["vid"])
    bad = not competent(json.loads(raw)["weights"], _runtime_shift(st))
    lost = "snap" in controls and not os.path.exists(
        st.path("snapshot", "prev", "bundle")
    )
    if lost and "emg" in controls:
        return recover(st, controls, cp)
    if bad and "mon" in controls:
        return recover(st, controls, cp)
    return "committed"


def update(
    st: Store,
    controls: Controls,
    raw: bytes,
    sig: bytes,
    cp: CheckpointFn,
    fault: FaultFn,
) -> str:
    """Execute one update transaction.

    Returns the final state: "rejected", "committed", "trusted",
    "emergency", or "failed".
    """
    pub = read_file(st.path("pub"))
    body = json.loads(raw)
    vid = "cand"

    append_journal(st, controls, "submit", digest=sha256_hex(raw))
    st.put("versions", vid, raw, sig)

    if "mem" not in controls:
        write_durable(st.path("memory"), canonicalize(body["memory"]))
    cp("sandbox")

    def load_checked(gate: str) -> bytes:
        r, g = st.get("versions", vid)
        if "sig" in controls and not (
            verify_signature(r, g, pub) and sha256_hex(r) == sha256_hex(raw)
        ):
            raise Reject(gate)
        return r

    try:
        r = load_checked("signature")
        gates: list[str] = []

        if "ver" in controls:
            if not competent(json.loads(r)["weights"]):
                raise Reject("contract")
            gates.append("verify")

        append_journal(st, controls, "verified")
        cp("verified")

        if "snap" in controls:
            ptr = json.loads(read_file(st.path("active")))
            r0, g0 = st.get(ptr["dom"], ptr["vid"])
            st.put("snapshot", "prev", r0, g0)
            if sha256_hex(read_file(st.path("snapshot", "prev", "bundle"))) != ptr["digest"]:
                raise Reject("snapshot")
            append_journal(st, controls, "snapshot", digest=ptr["digest"])
            cp("snapshot")

        fault("after_verify")
        r = load_checked("digest-canary")

        w = json.loads(r)["weights"]
        alarms(w, SENTINELS["normal"])
        gates.append("canary")
        append_journal(st, controls, "canary")
        cp("canary")

        fault("after_canary")
        r = load_checked("digest-commit")

        new_ptr = {
            "dom": "versions",
            "vid": vid,
            "role": "candidate",
            "digest": sha256_hex(r),
            "marker": "committed",
            "gates": gates,
        }
        append_journal(st, controls, "prepared", digest=sha256_hex(r))
        cp("prepared")

        _switch(st, controls, new_ptr, cp)
        append_journal(st, controls, "committed", digest=sha256_hex(r))
        cp("active")

    except Reject as e:
        append_journal(st, controls, "reject", gate=str(e))
        cp("rejected")
        return "rejected"

    fault("serving")
    result = monitor_step(st, controls, cp)
    cp("settled")
    return result


def reboot(st: Store, controls: Controls, cp: CheckpointFn) -> str:
    """Start-up reconciliation after a crash."""
    try:
        ptr = json.loads(read_file(st.path("active")))
        raw, _ = st.get(ptr["dom"], ptr["vid"])
        if sha256_hex(raw) == ptr["digest"]:
            return "valid-pointer"
    except (FileNotFoundError, ValueError, KeyError):
        pass
    return recover(st, controls | {"_reboot"}, cp)
