"""Experiment B: switch-mechanism comparison under random process kills.

Measures the gap duration (time without a valid active version) and the
failure rate after SIGKILL for three switch mechanisms:
  - stop, copy, start (always has a gap)
  - in-place pointer rewrite (gap reduced but still present)
  - atomic rename via os.replace (no gap observed)

Each mechanism is tested at three bundle sizes (0.1, 1, 10 MB) in a
balanced 3x3 design.  A concurrent reader process polls the active pointer
continuously to detect and measure any gap.
"""

from __future__ import annotations

import json
import os
import platform
import random
import shutil
import signal
import tempfile
import time
from pathlib import Path
from typing import Any

from truot.prototype.crypto import canonicalize
from truot.prototype.storage import (
    fsync_dir,
    read_file,
    replace_durable,
    write_durable,
)

MECHANISMS = ("stop-copy-start", "in-place pointer", "atomic rename")
SIZES: dict[str, int] = {
    "0.1 MB": 100_000,
    "1 MB": 1_000_000,
    "10 MB": 10_000_000,
}

_now = time.monotonic_ns


def _init_site(root: str, size: int) -> None:
    os.makedirs(root + "/versions/v1")
    write_durable(root + "/versions/v1/bundle", os.urandom(size))
    write_durable(root + "/incoming", os.urandom(size))
    os.makedirs(root + "/emergency")
    write_durable(root + "/emergency/bundle", os.urandom(50_000))
    replace_durable(
        root + "/active",
        canonicalize({"path": "versions/v1/bundle", "n": size, "tx": 0}),
    )


def _serving(root: str) -> bool:
    try:
        p = json.loads(read_file(root + "/active"))
        return os.stat(f"{root}/{p['path']}").st_size == p["n"]
    except (FileNotFoundError, ValueError, KeyError):
        return False


def _do_switch(root: str, mech: str, size: int) -> None:
    new = canonicalize({"path": "versions/v2/bundle", "n": size, "tx": 1})
    v2 = root + "/versions/v2"

    def stage() -> None:
        os.mkdir(v2)
        write_durable(v2 + "/bundle", read_file(root + "/incoming"))
        fsync_dir(v2)
        fsync_dir(root + "/versions")

    if mech == "stop-copy-start":
        os.unlink(root + "/active")
        fsync_dir(root)
        stage()
        write_durable(root + "/active", new)
        fsync_dir(root)
    elif mech == "in-place pointer":
        stage()
        write_durable(root + "/active", new)
    else:
        stage()
        replace_durable(root + "/active", new)


def _run_cell(
    root: str,
    mech: str,
    size: int,
    kill_after_ns: int | None = None,
) -> dict[str, Any]:
    _init_site(root, size)
    r0, w0 = os.pipe()
    r1, w1 = os.pipe()

    pid = os.fork()
    if pid == 0:
        os.read(r0, 1)
        t = _now()
        _do_switch(root, mech, size)
        os.write(w1, str(_now() - t).encode())
        os._exit(0)

    polls = miss = 0
    first = last = None
    gap = 0
    t0 = _now()
    prev_ok = t0
    os.write(w0, b"g")
    done = False
    end = None
    sig = False

    while True:
        ok = _serving(root)
        t = _now()
        polls += 1

        if not ok:
            miss += 1
            if first is None:
                first = prev_ok if polls > 1 else t0
        elif first is not None:
            gap = max(gap, t - first)
            first = None

        if ok:
            prev_ok = t

        if kill_after_ns is not None and not done and end is None:
            if t - t0 >= kill_after_ns:
                os.kill(pid, signal.SIGKILL)
                done = True

        if end is None:
            p, stt = os.waitpid(pid, os.WNOHANG)
            if p:
                end = polls + 3
                sig = os.WIFSIGNALED(stt)
        elif polls >= end:
            break

    dur = None if sig else int(os.read(r1, 64))
    for fd in (r0, w0, r1, w1):
        os.close(fd)

    ok = _serving(root)
    rec = None
    if not ok:
        t = _now()
        replace_durable(
            root + "/active",
            canonicalize({"path": "emergency/bundle", "n": 50_000, "tx": 2}),
        )
        rec = _now() - t

    shutil.rmtree(root)
    return {
        "dur": dur,
        "polls": polls,
        "miss": miss,
        "gap": gap,
        "killed": sig,
        "valid_after": ok,
        "rec": rec,
    }


def run_experiment_b(
    n_uninterrupted: int = 300,
    n_kills: int = 600,
    seed: int = 20261217,
    output_dir: Path | str = Path("."),
) -> dict[str, Any]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    base = tempfile.mkdtemp(
        prefix="trub_", dir=os.environ.get("TRUOT_TMP")
    )
    rng = random.Random(seed)
    t0 = time.time()

    cells = [(m, s) for m in MECHANISMS for s in SIZES]
    trials_path = output_dir / "exp_b_trials.jsonl"
    durs: dict[tuple[str, str], list[int]] = {c: [] for c in cells}
    i = 0

    with open(trials_path, "w") as out:
        for rep in range(n_uninterrupted):
            order = cells[:]
            rng.shuffle(order)
            for m, s in order:
                i += 1
                r = _run_cell(f"{base}/r{i}", m, SIZES[s])
                if r["dur"] is not None:
                    durs[(m, s)].append(r["dur"])
                out.write(
                    json.dumps({"part": "gap", "mech": m, "size": s, "rep": rep, **r})
                    + "\n"
                )

        medians = {
            c: sorted(v)[len(v) // 2] if v else 1
            for c, v in durs.items()
        }

        for rep in range(n_kills):
            u = rng.random()
            order = cells[:]
            rng.shuffle(order)
            for m, s in order:
                i += 1
                kill_ns = int(u * medians[(m, s)])
                r = _run_cell(f"{base}/r{i}", m, SIZES[s], kill_ns)
                out.write(
                    json.dumps({
                        "part": "kill", "mech": m, "size": s,
                        "rep": rep, "u": u, **r,
                    }) + "\n"
                )

    shutil.rmtree(base, ignore_errors=True)
    elapsed = round(time.time() - t0, 1)

    meta = {
        "NU": n_uninterrupted,
        "NK": n_kills,
        "seed": seed,
        "seconds": elapsed,
        "python": platform.python_version(),
        "kernel": platform.release(),
        "median_update_ms": {
            f"{m}|{s}": v / 1e6 for (m, s), v in medians.items()
        },
    }
    with open(output_dir / "exp_b_meta.json", "w") as f:
        json.dump(meta, f, indent=1)

    print(f"Experiment B: {i} runs in {elapsed} s")
    return meta
