"""E2 Gate: unit tests for gate logic, property tests for invariants."""
import pytest
from hypothesis import given, strategies as st

from puvot.gate import (
    AnchorEvidence, AuditEvidence, GateDecision, Route, SentinelEvidence,
    gate, gate_repair,
)
from puvot.routes import ModelState, RouteOutcome, apply_route

POLICY = {
    "anchor": {"max_delta_macro_f1": 0.04, "max_delta_recall": 0.10},
    "audit": {"records_per_batch": 24},
    "sentinel": {"bank_size": 16},
}


class TestGateExactlyOneRoute:
    def test_full_pass(self):
        d = gate(POLICY, AnchorEvidence(0.01, 0.02),
                 AuditEvidence(24, 24), SentinelEvidence(16, 16))
        assert d.route == Route.FULL
        assert d.anchor_pass and d.audit_pass and d.sentinel_pass

    def test_hold_on_anchor_fail(self):
        d = gate(POLICY, AnchorEvidence(0.05, 0.02),
                 AuditEvidence(24, 24), SentinelEvidence(16, 16))
        assert d.route == Route.HOLD
        assert not d.anchor_pass

    def test_hold_on_audit_fail(self):
        d = gate(POLICY, AnchorEvidence(0.01, 0.02),
                 AuditEvidence(20, 24), SentinelEvidence(16, 16))
        assert d.route == Route.HOLD
        assert d.anchor_pass and not d.audit_pass

    def test_hold_on_sentinel_fail(self):
        d = gate(POLICY, AnchorEvidence(0.01, 0.02),
                 AuditEvidence(24, 24), SentinelEvidence(14, 16))
        assert d.route == Route.HOLD
        assert d.anchor_pass and d.audit_pass and not d.sentinel_pass

    def test_hold_on_timeout(self):
        d = gate(POLICY, AnchorEvidence(0, 0), AuditEvidence(0, 0),
                 SentinelEvidence(0, 0), timeout=True)
        assert d.route == Route.HOLD
        assert d.reason == "timeout"


class TestRepairOnlyAfterFullFail:
    def test_repair_after_hold(self):
        full_d = gate(POLICY, AnchorEvidence(0.05, 0.05),
                      AuditEvidence(24, 24), SentinelEvidence(16, 16))
        assert full_d.route == Route.HOLD

        repair_d = gate_repair(POLICY, AnchorEvidence(0.02, 0.03),
                               SentinelEvidence(16, 16), full_d)
        assert repair_d.route == Route.REPAIR

    def test_repair_raises_on_full_pass(self):
        full_d = gate(POLICY, AnchorEvidence(0.01, 0.02),
                      AuditEvidence(24, 24), SentinelEvidence(16, 16))
        assert full_d.route == Route.FULL
        with pytest.raises(ValueError, match="only attempted after"):
            gate_repair(POLICY, AnchorEvidence(0.01, 0.01),
                        SentinelEvidence(16, 16), full_d)

    def test_repair_raises_on_timeout(self):
        timeout_d = gate(POLICY, AnchorEvidence(0, 0), AuditEvidence(0, 0),
                         SentinelEvidence(0, 0), timeout=True)
        with pytest.raises(ValueError, match="only attempted after"):
            gate_repair(POLICY, AnchorEvidence(0, 0),
                        SentinelEvidence(16, 16), timeout_d)

    def test_repair_hold_when_checks_fail(self):
        full_d = gate(POLICY, AnchorEvidence(0.05, 0.05),
                      AuditEvidence(24, 24), SentinelEvidence(16, 16))
        repair_d = gate_repair(POLICY, AnchorEvidence(0.05, 0.05),
                               SentinelEvidence(10, 16), full_d)
        assert repair_d.route == Route.HOLD


class TestProtectedMemory:
    def test_memory_unchanged_on_full(self):
        d = GateDecision(Route.FULL, "test", True, True, True)
        state = ModelState("old_hash", "old_mem", 0)
        outcome = apply_route(d, state, "new_hash", None, None)
        assert not outcome.memory_changed
        assert outcome.new_state.protected_memory_hash == "old_mem"

    def test_memory_changed_on_repair(self):
        d = GateDecision(Route.REPAIR, "test", True, True, True)
        state = ModelState("old_hash", "old_mem", 0)
        outcome = apply_route(d, state, "", "repair_hash", "new_mem")
        assert outcome.memory_changed
        assert outcome.new_state.protected_memory_hash == "new_mem"

    def test_memory_unchanged_on_hold(self):
        d = GateDecision(Route.HOLD, "test", False, False, False)
        state = ModelState("old_hash", "old_mem", 0)
        outcome = apply_route(d, state, "", None, None)
        assert not outcome.memory_changed
        assert outcome.new_state.protected_memory_hash == "old_mem"


class TestPropertyInvariants:
    @given(
        df1=st.floats(min_value=-1, max_value=1),
        dr=st.floats(min_value=-1, max_value=1),
        n_ver=st.integers(min_value=0, max_value=24),
        n_sent=st.integers(min_value=0, max_value=16),
        timeout=st.booleans(),
    )
    def test_exactly_one_route(self, df1, dr, n_ver, n_sent, timeout):
        """Property: gate always returns exactly one route."""
        d = gate(POLICY, AnchorEvidence(df1, dr),
                 AuditEvidence(n_ver, 24), SentinelEvidence(n_sent, 16),
                 timeout=timeout)
        assert d.route in (Route.FULL, Route.REPAIR, Route.HOLD)

    @given(
        df1=st.floats(min_value=-1, max_value=1),
        dr=st.floats(min_value=-1, max_value=1),
        n_ver=st.integers(min_value=0, max_value=24),
        n_sent=st.integers(min_value=0, max_value=16),
    )
    def test_full_requires_all_pass(self, df1, dr, n_ver, n_sent):
        """Property: FULL route requires all three checks to pass."""
        d = gate(POLICY, AnchorEvidence(df1, dr),
                 AuditEvidence(n_ver, 24), SentinelEvidence(n_sent, 16))
        if d.route == Route.FULL:
            assert d.anchor_pass and d.audit_pass and d.sentinel_pass
