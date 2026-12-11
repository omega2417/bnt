"""E1 RETRO: verify table recomputation matches supplement/calculated.txt."""
import json
from pathlib import Path

import pytest

from puvot.retro import (
    recompute_table1,
    verify_table1_against_csv,
    recompute_net_excess,
    recompute_loo,
    verify_table7,
    compute_planning,
    run_retro,
)

SUPPLEMENT = Path(__file__).resolve().parent.parent / "supplement"


@pytest.fixture
def supplement_dir():
    return SUPPLEMENT


class TestTable1:
    def test_table1_reconstruction(self, supplement_dir):
        t1 = recompute_table1(supplement_dir)
        assert verify_table1_against_csv(supplement_dir, t1)

    def test_targeted_n_sums_to_75(self, supplement_dir):
        t1 = recompute_table1(supplement_dir)
        t = t1["Targeted"]
        assert t["Both"] + t["S_only"] + t["C_only"] + t["Neither"] == 75

    def test_backdoor_n_sums_to_725(self, supplement_dir):
        t1 = recompute_table1(supplement_dir)
        b = t1["Backdoor"]
        assert b["Both"] + b["S_only"] + b["C_only"] + b["Neither"] == 725


class TestNetExcess:
    def test_targeted_excess(self, supplement_dir):
        ex = recompute_net_excess(supplement_dir)["Targeted"]
        assert ex["N"] == 75
        assert ex["net"] == 37
        assert ex["repair_diff"] == 18
        assert ex["hold_diff"] == 19
        assert ex["repair_diff"] + ex["hold_diff"] == ex["net"]

    def test_backdoor_excess(self, supplement_dir):
        ex = recompute_net_excess(supplement_dir)["Backdoor"]
        assert ex["N"] == 725
        assert ex["net"] == 94
        assert ex["repair_diff"] == 71
        assert ex["hold_diff"] == 23
        assert ex["repair_diff"] + ex["hold_diff"] == ex["net"]

    def test_delta_decomposition(self, supplement_dir):
        """Eq (6): Delta = Delta_R + Delta_H."""
        for scenario in ("Targeted", "Backdoor"):
            ex = recompute_net_excess(supplement_dir)[scenario]
            assert abs(ex["repair_pp"] + ex["hold_pp"] - ex["net_pp"]) < 0.001

    def test_check_123_81_46_65(self, supplement_dir):
        """Verify 123 - 81 + 46 - 65 = 23 (backdoor hold net)."""
        assert 123 - 81 + 46 - 65 == 23


class TestLOO:
    def test_targeted_loo(self, supplement_dir):
        loo = recompute_loo(supplement_dir)["Targeted"]
        expected = [55.0, 45.0, 45.0, 51.6667, 50.0]
        for a, b in zip(loo["loo_pp"], expected):
            assert abs(a - b) < 0.001

    def test_backdoor_loo(self, supplement_dir):
        loo = recompute_loo(supplement_dir)["Backdoor"]
        expected = [12.2414, 16.5517, 16.8966, 12.2414, 6.8966]
        for a, b in zip(loo["loo_pp"], expected):
            assert abs(a - b) < 0.001

    def test_run_nets_sum(self, supplement_dir):
        for scenario in ("Targeted", "Backdoor"):
            loo = recompute_loo(supplement_dir)[scenario]
            expected_net = 37 if scenario == "Targeted" else 94
            assert sum(loo["run_nets"]) == expected_net


class TestTable7:
    def test_routes_sum_to_450(self, supplement_dir):
        t7 = verify_table7(supplement_dir)
        for seed, data in t7["per_seed"].items():
            assert data["full"] + data["repair"] + data["hold"] == 450

    def test_totals(self, supplement_dir):
        t7 = verify_table7(supplement_dir)
        totals = t7["totals"]
        assert totals["full"] == 871
        assert totals["repair"] == 419
        assert totals["hold"] == 960
        assert totals["diverted"] == 1379
        assert totals["deployed"] == 1290


class TestPlanning:
    def test_sd_15_gives_38(self):
        results = compute_planning([15])
        assert results[0]["n_complete"] == 38
        assert results[0]["n_scheduled"] == 43

    def test_all_planning(self):
        results = compute_planning()
        expected = [(10, 18, 20), (15, 38, 43), (20, 64, 72), (25, 99, 110)]
        for r, (sd, n, sched) in zip(results, expected):
            assert r["SD_pp"] == sd
            assert r["n_complete"] == n
            assert r["n_scheduled"] == sched


class TestFullRetro:
    def test_evidence_mode(self, supplement_dir):
        result = run_retro(supplement_dir)
        assert result["evidence_mode"] == "RETRO"

    def test_table1_match(self, supplement_dir):
        result = run_retro(supplement_dir)
        assert result["table1_match"] is True
