"""Experiment A: crossed fault injection across 11 configurations.

Crosses 11 model configurations x 4 candidate classes x 6 fault conditions
x (no-crash + 7 crash points) x N repetitions.  Each trial forks a child
process that runs the update agent; a SIGKILL at the chosen crash point
simulates a process kill.  An external observer evaluates invariants I1-I8
at every protocol step and checks state conformance against the model.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import tempfile
import time
from pathlib import Path
from typing import Any

from truot.model.explorer import explore, CONFIGS, REPORTED_COUNTS
from truot.prototype.crypto import Signer, canonicalize, make_bundle
from truot.prototype.detector import GOOD_WEIGHTS, BLIND_WEIGHTS
from truot.prototype.storage import Store, init_site, write_durable
from truot.prototype.agent import update, reboot, Reject
from truot.prototype.observer import observe, check_invariants

CLEAN = [{"id": 0, "origin": "approved"}]
POIS = [{"id": 0, "origin": "poison"}]

CANDIDATE_CLASSES: dict[str, tuple[dict, list, bool]] = {
    "SS": (GOOD_WEIGHTS, CLEAN, True),
    "SU": (GOOD_WEIGHTS, CLEAN, False),
    "US": (BLIND_WEIGHTS, POIS, True),
    "UU": (BLIND_WEIGHTS, POIS, False),
}

FAULT_CONDITIONS = (
    "none",
    "tamper_verify",
    "tamper_canary",
    "degrade",
    "snapshot_loss",
    "loss_and_degrade",
)

CRASH_STEPS = (
    "sandbox",
    "verified",
    "snapshot",
    "canary",
    "prepared",
    "switching",
    "active",
)

STEP_COUNTS = {
    "sandbox": 1,
    "verified": 2,
    "snapshot": 3,
    "canary": 4,
    "prepared": 5,
    "switching": 5,
    "active": 6,
}

_REACHABLE_CACHE: dict[frozenset[str], set[tuple]] = {}


def _reachable_states(C: frozenset[str]) -> set[tuple]:
    if C not in _REACHABLE_CACHE:
        result = explore(C)
        _REACHABLE_CACHE[C] = {
            (s.a, s.h, s.sig, s.m, s.l, s.x) for s in result.states
        }
    return _REACHABLE_CACHE[C]


def _conform(C: frozenset[str], rows: list[list]) -> list[bool]:
    reach = _reachable_states(C)
    return [tuple(r[1:7]) in reach for r in rows]


def run_trial(
    C: frozenset[str],
    cls: str,
    fault: str,
    crash: str | None,
    tag: str,
    base_dir: str,
    signer: Signer,
    rogue: Signer,
) -> dict[str, Any]:
    root = os.path.join(base_dir, tag)
    os.mkdir(root)
    st = init_site(root, signer.public_bytes, signer)

    weights, memory, is_signed = CANDIDATE_CLASSES[cls]
    raw, sig = make_bundle(
        "cand", weights, memory, signer if is_signed else rogue
    )

    obs_path = root + ".obs"
    snap_offset = 0 if "snap" in C else 1

    def checkpoint(name: str) -> None:
        n = STEP_COUNTS.get(name, 1)
        n = n - snap_offset if n >= 4 else n
        if name in ("rejected", "recovered", "failed", "settled", "pre-detection"):
            n = 2
        o = observe(st, {"expected_min": n, "deferred": "mem" in C})
        o["step"] = name
        o["bad"] = check_invariants(o)
        fd = os.open(obs_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND)
        os.write(fd, canonicalize(o) + b"\n")
        os.close(fd)
        if name == crash:
            os.kill(os.getpid(), signal.SIGKILL)

    def tamper() -> None:
        r2, g2 = make_bundle("cand", BLIND_WEIGHTS, POIS, rogue)
        st.put("versions", "cand", r2, g2)

    def inject_fault(where: str) -> None:
        if fault == "tamper_verify" and where == "after_verify" and cls == "SS":
            tamper()
        if fault == "tamper_canary" and where == "after_canary" and cls == "SS":
            tamper()
        if where == "serving":
            if fault in ("snapshot_loss", "loss_and_degrade"):
                shutil.rmtree(st.path("snapshot", "prev"), ignore_errors=True)
            if fault in ("degrade", "loss_and_degrade"):
                write_durable(st.path("runtime", "shift"), b"-9.0")
            if fault in ("degrade", "snapshot_loss", "loss_and_degrade"):
                checkpoint("pre-detection")

    pid = os.fork()
    if pid == 0:
        try:
            out = update(st, C, raw, sig, checkpoint, inject_fault)
        except BaseException:
            os._exit(9)
        exit_map = {
            "rejected": 1,
            "committed": 2,
            "trusted": 3,
            "emergency": 4,
            "failed": 5,
        }
        os._exit(exit_map.get(out, 9))

    _, status = os.waitpid(pid, 0)
    killed = os.WIFSIGNALED(status)
    code = -9 if killed else os.WEXITSTATUS(status)

    if code == 9:
        shutil.rmtree(root, ignore_errors=True)
        if os.path.exists(obs_path):
            os.unlink(obs_path)
        raise RuntimeError(f"prototype error in trial {tag}")

    if killed:
        reboot(st, C, checkpoint)

    with open(obs_path, "rb") as f:
        rows_raw = [json.loads(x) for x in f.read().splitlines() if x]

    final = observe(st, {"expected_min": 0, "deferred": "mem" in C})
    pre = [r for r in rows_raw if r["step"] == "pre-detection"]
    rows_filtered = [r for r in rows_raw if r["step"] != "pre-detection"]

    shutil.rmtree(root)
    if os.path.exists(obs_path):
        os.unlink(obs_path)

    return {
        "killed": killed,
        "code": code,
        "viol": sorted({b for r in rows_filtered for b in r["bad"]}),
        "pre": sorted({b for r in pre for b in r["bad"]}),
        "final_a": final["a"],
        "rows": [
            [r[k] for k in ("step", "a", "h", "sig", "m", "l", "x", "v", "k", "r")]
            for r in rows_filtered
        ],
    }


def run_experiment_a(
    reps: int = 3,
    output_dir: Path | str = Path("."),
) -> dict[str, Any]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    base = tempfile.mkdtemp(
        prefix="truot_a_", dir=os.environ.get("TRUOT_TMP")
    )
    signer = Signer()
    rogue = Signer()

    t0 = time.time()
    results: dict[str, dict[str, Any]] = {}
    trial_num = 0
    trials_path = output_dir / "exp_a_trials.jsonl"

    with open(trials_path, "w") as raw_out:
        for config_name, C in CONFIGS.items():
            agg: dict[str, Any] = {
                "trials": 0,
                "killed": 0,
                "obs": 0,
                "conform": 0,
                "per": {f"I{i}": 0 for i in range(1, 9)},
                "pre": {f"I{i}": 0 for i in range(1, 9)},
                "finals": {},
            }

            for cls in CANDIDATE_CLASSES:
                for fault in FAULT_CONDITIONS:
                    for crash in (None, *CRASH_STEPS):
                        for rep in range(reps):
                            trial_num += 1
                            tag = f"t{trial_num}"

                            r = run_trial(
                                C, cls, fault, crash, tag,
                                base, signer, rogue,
                            )
                            ok = _conform(C, r["rows"])

                            agg["trials"] += 1
                            agg["killed"] += r["killed"]
                            agg["obs"] += len(ok)
                            agg["conform"] += sum(ok)
                            for b in r["viol"]:
                                agg["per"][b] += 1
                            for b in r["pre"]:
                                agg["pre"][b] += 1
                            agg["finals"][r["final_a"]] = (
                                agg["finals"].get(r["final_a"], 0) + 1
                            )

                            raw_out.write(
                                json.dumps({
                                    "config": config_name,
                                    "cls": cls,
                                    "fault": fault,
                                    "crash": crash,
                                    "rep": rep,
                                    "killed": r["killed"],
                                    "code": r["code"],
                                    "viol": r["viol"],
                                    "pre": r["pre"],
                                    "final": r["final_a"],
                                }) + "\n"
                            )

            predicted = ["I" + x for x in REPORTED_COUNTS[config_name][2]]
            observed = [k for k, v in agg["per"].items() if v]
            agg["predicted"] = predicted
            agg["observed"] = observed
            agg["agree"] = predicted == observed
            results[config_name] = agg

            print(
                f"{config_name:32s} n={agg['trials']} killed={agg['killed']} "
                f"conf={agg['conform']}/{agg['obs']} "
                f"pred={predicted} obs={observed} {agg['agree']}",
                flush=True,
            )

    elapsed = round(time.time() - t0, 1)
    summary = {"reps": reps, "seconds": elapsed, "configs": results}

    with open(output_dir / "exp_a_results.json", "w") as f:
        json.dump(summary, f, indent=1)

    shutil.rmtree(base, ignore_errors=True)
    print(f"Experiment A: {trial_num} trials in {elapsed} s")
    return summary
