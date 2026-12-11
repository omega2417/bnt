"""Mode A: RETRO -- recompute Tables 1, 2, 5-9 and LOO from aggregate CSVs.

No model execution, no field data. All numbers come from supplement tables.
evidence_mode = RETRO
"""
import csv
from math import ceil, sqrt
from pathlib import Path
from scipy.stats import t as t_dist


def _rows(supplement_dir: Path, num: int) -> list[list[str]]:
    with (supplement_dir / f"Table_{num}.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.reader(f))[1:]


def recompute_table1(supplement_dir: Path) -> dict:
    """Reconstruct Table 1 from Table 5 (3x3 route matrix)."""
    results = {}
    for scenario in ("Targeted", "Backdoor"):
        matrix = [[int(v) for v in x[2:5]] for x in _rows(supplement_dir, 5) if x[0] == scenario]
        m = matrix
        both = m[0][0] + m[1][1] + m[2][2]
        # Cell mapping: Both, S_only, C_only, Neither
        s_only = sum(sum(row[1:]) for row in m[1:])
        c_only = m[1][0] + m[2][0]
        neither = sum(m[0][1:])
        # Actually, the mapping from Table 5:
        # Both = diversions on both runs
        both_div = s_only  # sum of off-diagonal scenario rows
        # Let's follow check_aggregates.py exactly
        cell = [
            sum(sum(row[1:]) for row in m[1:]),  # Both diverted? No -- S only
            m[1][0] + m[2][0],                    # C only? No -- S only scenario
            sum(m[0][1:]),                         # C only
            m[0][0],                               # Neither
        ]
        # Reorder to match Table 1: Both, S only, C only, Neither
        # From check_aggregates: cell = [sum(sum(row[1:]) for row in m[1:]), m[1][0]+m[2][0], sum(m[0][1:]), m[0][0]]
        # This gives: n_11 (both diverted), n_10 (S only), n_01 (C only), n_00 (neither)
        # Wait, let me re-read check_aggregates more carefully
        # cell=[sum(sum(row[1:]) for row in m[1:]),m[1][0]+m[2][0],sum(m[0][1:]),m[0][0]]
        # m rows = scenario routes (Full, Repair, Hold), cols = clean routes (full, repair, hold)
        # Both diverted = scenario NOT full AND clean NOT full = rows 1,2 cols 1,2
        n_11 = sum(sum(row[1:]) for row in m[1:])
        # S only = scenario diverted, clean full = rows 1,2, col 0
        n_10 = m[1][0] + m[2][0]
        # C only = scenario full, clean diverted = row 0, cols 1,2
        n_01 = sum(m[0][1:])
        # Neither = both full = row 0, col 0
        n_00 = m[0][0]

        N = n_11 + n_10 + n_01 + n_00
        I_s = 100 * (n_11 + n_10) / N
        I_c = 100 * (n_11 + n_01) / N
        delta = round(I_s - I_c, 1)

        results[scenario] = {
            "Both": n_11, "S_only": n_10, "C_only": n_01, "Neither": n_00,
            "N": N, "S_pct": round(I_s, 1), "C_pct": round(I_c, 1), "Delta_pp": delta,
        }
    return results


def verify_table1_against_csv(supplement_dir: Path, recomputed: dict) -> bool:
    """Check recomputed Table 1 matches the CSV."""
    for row in _rows(supplement_dir, 1):
        if row[1] != "PUV-OT":
            continue
        scenario = row[0]
        expected = list(map(int, row[2:6]))
        got = [recomputed[scenario][k] for k in ("Both", "S_only", "C_only", "Neither")]
        if got != expected:
            return False
    return True


def recompute_net_excess(supplement_dir: Path) -> dict:
    """Recompute net excess and decomposition from Table 5."""
    results = {}
    for scenario in ("Targeted", "Backdoor"):
        matrix = [[int(v) for v in x[2:5]] for x in _rows(supplement_dir, 5) if x[0] == scenario]
        m = matrix
        n_10 = m[1][0] + m[2][0]
        n_01 = sum(m[0][1:])
        N = sum(sum(row) for row in m)
        net = n_10 - n_01
        # Decompose: repair and hold contributions
        repair_s = sum(m[1])  # scenario repair total
        repair_c = sum(row[1] for row in m)  # clean repair total
        hold_s = sum(m[2])
        hold_c = sum(row[2] for row in m)
        rd = repair_s - repair_c
        hd = hold_s - hold_c
        results[scenario] = {
            "N": N, "net": net,
            "repair_diff": rd, "hold_diff": hd,
            "net_pp": round(100 * net / N, 4),
            "repair_pp": round(100 * rd / N, 4),
            "hold_pp": round(100 * hd / N, 4),
            "repair_share_pct": round(100 * rd / net, 4) if net > 0 else None,
        }
    return results


def recompute_loo(supplement_dir: Path) -> dict:
    """Leave-one-run-out from Table 6."""
    results = {}
    for j, scenario in enumerate(("Targeted", "Backdoor")):
        runs = [int(row[3 + 3 * j]) for row in _rows(supplement_dir, 6)]
        net = sum(runs)
        N_per_seed = 15 if scenario == "Targeted" else 145
        total_N = N_per_seed * len(runs)
        loo = []
        for i, d in enumerate(runs):
            remaining_N = total_N - N_per_seed
            remaining_net = net - d
            loo.append(round(100 * remaining_net / remaining_N, 4))
        results[scenario] = {"run_nets": runs, "total_net": net, "loo_pp": loo}
    return results


def verify_table7(supplement_dir: Path) -> dict:
    """Verify Table 7 internal consistency."""
    routes = _rows(supplement_dir, 7)
    per_seed = {}
    for r in routes[:-1]:
        seed = int(r[0])
        full, repair, hold = int(r[1]), int(r[2]), int(r[3])
        diverted = int(r[4])
        deployed = int(r[5])
        assert full + repair + hold == 450, f"Seed {seed}: routes don't sum to 450"
        assert repair + hold == diverted, f"Seed {seed}: diverted != repair+hold"
        assert full + repair == deployed, f"Seed {seed}: deployed != full+repair"
        per_seed[seed] = {"full": full, "repair": repair, "hold": hold,
                          "diverted": diverted, "deployed": deployed}
    totals = routes[-1]
    assert totals[0] == "All"
    expected_sums = [sum(per_seed[s][k] for s in per_seed)
                     for k in ("full", "repair", "hold", "diverted", "deployed")]
    actual_sums = list(map(int, totals[1:]))
    assert expected_sums == actual_sums
    return {"per_seed": per_seed, "totals": dict(zip(
        ["full", "repair", "hold", "diverted", "deployed"], actual_sums))}


def compute_planning(sd_values: list[int] = None) -> list[dict]:
    """Eq (8)-(9) planning calculations."""
    if sd_values is None:
        sd_values = [10, 15, 20, 25]
    results = []
    for sd in sd_values:
        for n in range(3, 1000):
            hw = t_dist.ppf(0.975, n - 1) * sd / sqrt(n)
            if hw <= 5:
                scheduled = ceil(n / 0.90)
                results.append({"SD_pp": sd, "n_complete": n,
                                "half_width": round(hw, 5), "n_scheduled": scheduled})
                break
    return results


def run_retro(supplement_dir: Path) -> dict:
    """Full RETRO pipeline: recompute all tables and checks."""
    t1 = recompute_table1(supplement_dir)
    t1_ok = verify_table1_against_csv(supplement_dir, t1)
    excess = recompute_net_excess(supplement_dir)
    loo = recompute_loo(supplement_dir)
    t7 = verify_table7(supplement_dir)
    planning = compute_planning()

    return {
        "evidence_mode": "RETRO",
        "table1": t1,
        "table1_match": t1_ok,
        "net_excess": excess,
        "loo": loo,
        "table7": t7,
        "planning": planning,
    }
