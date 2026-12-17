"""Tests for the BFS explorer and reported verification counts."""
import pytest
from truot.model.explorer import explore, CONFIGS, REPORTED_COUNTS
from truot.model.state import ALL_CONTROLS


class TestExplorer:
    @pytest.mark.parametrize("name", list(REPORTED_COUNTS.keys()))
    def test_reported_counts(self, name):
        controls = CONFIGS[name]
        result = explore(controls)
        expected = REPORTED_COUNTS[name]
        actual = result.summary()
        assert actual == expected, (
            f"{name}: got {actual}, expected {expected}"
        )

    def test_full_protocol_no_violations(self):
        result = explore(ALL_CONTROLS)
        v = result.violations()
        for inv_name, bad_states in v.items():
            assert len(bad_states) == 0, f"{inv_name} violated in {len(bad_states)} states"

    def test_trace_to_violation(self):
        result = explore(frozenset())  # naive replacement
        v = result.violations()
        assert v["I1"]  # I1 must be violated
        bad = v["I1"][0]
        t = result.trace_to(bad)
        assert len(t) > 0

    def test_distinct_edges_full(self):
        result = explore(ALL_CONTROLS)
        assert result.num_distinct_edges == 34
