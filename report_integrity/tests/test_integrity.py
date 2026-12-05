import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from integrity import checker, figure_audit  # noqa: E402
from integrity.experiment import detection_table, run_mutation_testing  # noqa: E402
from integrity.generator import Claim, is_equivalent, make_claims, make_table, mutate  # noqa: E402
from integrity.stats import wilson  # noqa: E402

TABLE = pd.DataFrame({
    "scenario": ["S01", "S02", "S03"],
    "sector": ["фінанси", "фінанси", "транспорт"],
    "events": [100, 300, 50],
    "missed": [10, 20, 5],
    "mttr_min": [60, 120, 240],
})


def claim(**kw):
    base = dict(claim_id="C", kind="", value=0.0, unit="хв", expected_unit="хв",
                filter_col="sector", filter_val="фінанси", column="mttr_min", transform="mean")
    return Claim(**{**base, **kw})


def test_ratio_uses_register_denominator():
    c = claim(value=7.5, unit="%", expected_unit="%", column="missed", transform="ratio",
              denom_column="events")
    assert checker.recompute(TABLE, c) == pytest.approx(7.5)
    assert checker.check_v1(TABLE, c) == checker.CONFIRMED


def test_statuses():
    assert checker.check_v2(TABLE, claim(value=90.0)) == checker.CONFIRMED
    assert checker.check_v2(TABLE, claim(value=95.0)) == checker.NOT_CONFIRMED
    assert checker.check_v1(TABLE, claim(value=1.5, unit="год")) == checker.NOT_CONFIRMED
    assert checker.check_v2(TABLE, claim(value=1.5, unit="год")) == checker.UNITS
    missing = claim(value=90.0, filter_col="scenario", filter_val="S77")
    assert checker.check_v2(TABLE, missing) == checker.UNTRACEABLE
    assert checker.check_v0(TABLE, missing) == checker.CONFIRMED  # V0 не бачить вигаданий рядок


def test_tolerance_matches_rounding():
    c = claim(value=33.3, filter_col=None, filter_val=None, column="missed", transform="max")
    table = TABLE.assign(missed=[33.34, 1, 2])
    assert checker.check_v1(table, c, eps_abs=0.06) == checker.CONFIRMED
    assert checker.check_v1(table, c, eps_abs=0.01, eps_rel=0.001) == checker.NOT_CONFIRMED


def test_equivalent_mutant_on_single_row():
    c = claim(value=240.0, filter_val="транспорт")
    assert is_equivalent(c, mutate(np.random.default_rng(0), TABLE, c, "denominator"))


def test_generated_claims_are_correct():
    rng = np.random.default_rng(1)
    for _ in range(20):
        table = make_table(rng)
        claims = make_claims(rng, table)
        assert len(claims) == 10
        assert all(checker.check_v2(table, c) == checker.CONFIRMED for c in claims)


def test_wilson():
    lo, hi = wilson(0, 2222)
    assert lo == 0 and hi == pytest.approx(0.0017, abs=2e-4)
    lo, hi = wilson(337, 339)
    assert (round(lo * 100, 1), round(hi * 100, 1)) == (97.9, 99.8)


def test_lie_factor_and_smoothing():
    assert figure_audit.lie_factor(100, 120, 80) == pytest.approx(5)
    assert figure_audit.lie_factor_ok(figure_audit.lie_factor(100, 120, 0))
    x = figure_audit.incident_series(np.random.default_rng(3), duration=2)
    assert figure_audit.hidden_peak_share(x, 1) == pytest.approx(0)
    assert figure_audit.hidden_peak_share(x, 25) > 0.8


def test_hypothesis_holds_on_small_run():
    claims, _, _ = run_mutation_testing(n_reports=60, seed=1)
    t = detection_table(claims).set_index(["error_type", "config"])["share"]
    assert t["correct", "V0"] == t["correct", "V1"] == t["correct", "V2"] == 0
    assert t["missing_row", "V0"] == 0 and t["missing_row", "V1"] == 1
    for etype in ("denominator", "units", "arithmetic", "subtle"):
        assert t[etype, "V1"] > 0.95 > t[etype, "V0"]
