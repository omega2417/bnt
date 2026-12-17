"""Tests for the TRU-OT invariant definitions."""
from truot.model.state import (
    INIT, ROLE_NONE, ROLE_CANDIDATE, ROLE_TRUSTED,
)
from truot.model.invariants import INVARIANTS, check_invariants, violated_invariants


class TestInvariants:
    def test_initial_state_satisfies_all(self):
        results = check_invariants(INIT)
        assert all(results.values())

    def test_violated_invariants_empty_for_init(self):
        assert violated_invariants(INIT) == []

    def test_i1_no_active_model(self):
        s = INIT._replace(a=ROLE_NONE)
        assert not INVARIANTS["I1"](s)

    def test_i2_unsafe_health(self):
        s = INIT._replace(h="unsafe")
        assert not INVARIANTS["I2"](s)

    def test_i3_invalid_signature(self):
        s = INIT._replace(sig=0)
        assert not INVARIANTS["I3"](s)

    def test_i4_candidate_without_gates(self):
        s = INIT._replace(a=ROLE_CANDIDATE, v=0, k=0, x="committed")
        assert not INVARIANTS["I4"](s)

    def test_i4_candidate_with_gates(self):
        s = INIT._replace(a=ROLE_CANDIDATE, v=1, k=1, x="committed")
        assert INVARIANTS["I4"](s)

    def test_i5_candidate_without_snapshot(self):
        s = INIT._replace(a=ROLE_CANDIDATE, v=1, k=1, r=0, x="committed")
        assert not INVARIANTS["I5"](s)

    def test_i6_tainted_memory(self):
        s = INIT._replace(m="tainted")
        assert not INVARIANTS["I6"](s)

    def test_i7_incomplete_journal(self):
        s = INIT._replace(l=0)
        assert not INVARIANTS["I7"](s)

    def test_i8_committed_not_candidate(self):
        s = INIT._replace(x="committed", a=ROLE_TRUSTED)
        assert not INVARIANTS["I8"](s)

    def test_i8_candidate_not_committed(self):
        s = INIT._replace(a=ROLE_CANDIDATE, x="stable", v=1, k=1, r=1)
        assert not INVARIANTS["I8"](s)
