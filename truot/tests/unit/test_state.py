"""Tests for the TRU-OT state vector and domain definitions."""
from truot.model.state import (
    State, INIT, SS, SU, US, UU, NO_CANDIDATE,
    PHASE_IDLE, PHASE_SANDBOX,
    ROLE_TRUSTED, ROLE_CANDIDATE,
    is_safe, is_signed,
)


class TestState:
    def test_initial_state(self):
        s = INIT
        assert s.q == PHASE_IDLE
        assert s.a == ROLE_TRUSTED
        assert s.h == "safe"
        assert s.sig == 1
        assert s.c == NO_CANDIDATE
        assert s.v == 0
        assert s.k == 0
        assert s.r == 0
        assert s.m == "trusted"
        assert s.l == 1
        assert s.x == "stable"

    def test_state_replace(self):
        s = INIT
        s2 = s._replace(q=PHASE_SANDBOX, c=SS)
        assert s2.q == PHASE_SANDBOX
        assert s2.c == SS
        assert s.q == PHASE_IDLE

    def test_candidate_class_safe(self):
        assert is_safe(SS)
        assert is_safe(SU)
        assert not is_safe(US)
        assert not is_safe(UU)

    def test_candidate_class_signed(self):
        assert is_signed(SS)
        assert not is_signed(SU)
        assert is_signed(US)
        assert not is_signed(UU)
