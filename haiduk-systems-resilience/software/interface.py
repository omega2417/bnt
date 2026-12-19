"""Resilience profile of the notification interface (Section 2.5, Section 3.7, Table 8).

For procedure p, handoff delay h and deadline D the empirical on-time share is
    Phi_p(D, h) = (1/n) * sum_i 1[T_p(r_i) + h <= D],
with T_W(r) = r + 4 (relay the second bulletin) and T_M = 12 (manual notice).
Inputs are the observed first-to-second bulletin gaps r_i in results/event_replay.csv.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
RELAY_MIN, MANUAL_MIN = 4, 12
DEADLINES = (15, 20, 30, 45, 60, 120)
DELAYS = (0, 2, 3, 4)


def dispatch_time(procedure, r):
    if procedure == "W":
        return r + RELAY_MIN
    if procedure == "M":
        return MANUAL_MIN
    raise ValueError(procedure)


def on_time(procedure, gaps, deadline, h):
    return sum(dispatch_time(procedure, r) + h <= deadline for r in gaps)


def contract_holds_for_M(deadline, bound_h):
    """Composite assume-guarantee check: T_M + H <= D."""
    return MANUAL_MIN + bound_h <= deadline


def deadline_for_share(gaps, share, h=0):
    """Smallest integer deadline at which W is on time for at least `share` of traces."""
    need = -(-len(gaps) * share // 1)
    return sorted(r + RELAY_MIN + h for r in gaps)[int(need) - 1]


def load_gaps():
    with (OUT / "event_replay.csv").open(encoding="utf-8", newline="") as f:
        return [int(r["gap_min"]) for r in csv.DictReader(f)]


def main():
    gaps = load_gaps()
    rows = []
    for d in DEADLINES:
        for h in DELAYS:
            rows.append(dict(deadline=d, h=h, n=len(gaps),
                             timely_W=on_time("W", gaps, d, h), timely_M=on_time("M", gaps, d, h)))
    with (OUT / "interface_resilience.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    print(f"n = {len(gaps)} traces; shortest gap = {min(gaps)} min")
    print("Contract for M at D=15 holds for H<=3:", contract_holds_for_M(15, 3), "| H=4:", contract_holds_for_M(15, 4))
    print("Deadline for W to reach 50% (h=0):", deadline_for_share(gaps, 0.5), "min")


if __name__ == "__main__":
    main()
