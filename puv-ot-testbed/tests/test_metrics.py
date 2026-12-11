"""Tests for equations (1)-(9) implementation."""
import pytest

from puvot.metrics import (
    indicator_diverted,
    contingency_table,
    marginal_rates,
    delta_pp,
    disagreement_rate,
    decompose_delta,
    leave_one_run_out,
    session_interaction,
    t_interval,
    plan_sample_size,
    missing_data_bounds,
)


class TestEquations:
    def test_indicator_diverted(self):
        assert indicator_diverted("full") == 0
        assert indicator_diverted("repair") == 1
        assert indicator_diverted("hold") == 1

    def test_contingency_table(self):
        s = ["repair", "hold", "full", "full"]
        c = ["full", "full", "repair", "full"]
        tab = contingency_table(s, c)
        assert tab["n_10"] == 2  # S diverted, C not
        assert tab["n_01"] == 1  # C diverted, S not
        assert tab["n_00"] == 1  # both full
        assert tab["n_11"] == 0

    def test_targeted_delta(self):
        tab = {"n_11": 22, "n_10": 43, "n_01": 6, "n_00": 4}
        assert abs(delta_pp(tab) - 49.3333) < 0.01

    def test_backdoor_delta(self):
        tab = {"n_11": 231, "n_10": 222, "n_01": 128, "n_00": 144}
        assert abs(delta_pp(tab) - 12.9655) < 0.01

    def test_decompose_targeted(self):
        dr, dh, total = decompose_delta(34, 16, 31, 12, 75)
        assert abs(dr - 24.0) < 0.01
        assert abs(dh - 25.3333) < 0.01
        assert abs(total - 49.3333) < 0.01

    def test_decompose_backdoor(self):
        dr, dh, total = decompose_delta(199, 128, 254, 231, 725)
        assert abs(dr - 9.7931) < 0.01
        assert abs(dh - 3.1724) < 0.01

    def test_loo_targeted(self):
        nets = [4, 10, 10, 6, 7]
        exposed = [15, 15, 15, 15, 15]
        loo = leave_one_run_out(nets, exposed)
        expected = [55.0, 45.0, 45.0, 51.6667, 50.0]
        for a, b in zip(loo, expected):
            assert abs(a - b) < 0.001

    def test_plan_sd_15(self):
        n, hw, sched = plan_sample_size(15.0, target_hw=5.0, attrition=0.10)
        assert n == 38
        assert sched == 43
        assert hw < 5.0

    def test_missing_bounds(self):
        lo, hi = missing_data_bounds(100.0, 43, 38)
        assert lo < hi
        expected_lo = (100.0 - 200 * 5) / 43
        expected_hi = (100.0 + 200 * 5) / 43
        assert abs(lo - expected_lo) < 0.001
        assert abs(hi - expected_hi) < 0.001
