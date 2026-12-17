"""Integration tests for the full update cycle."""
import os
import shutil
import tempfile
import pytest
from truot.prototype.crypto import Signer
from truot.prototype.storage import Store, init_site
from truot.prototype.detector import GOOD_WEIGHTS, BLIND_WEIGHTS
from truot.prototype.agent import update, reboot
from truot.prototype.observer import observe, check_invariants
from truot.model.state import CONTROLS


pytestmark = pytest.mark.integration
ALL_CONTROLS = frozenset(CONTROLS)


class TestUpdateCycle:
    def setup_method(self):
        self.tmpdir = tempfile.mkdtemp(prefix="truot_integ_")
        self.signer = Signer()

    def teardown_method(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _make_site(self):
        root = os.path.join(self.tmpdir, "site")
        return init_site(root, self.signer.public_bytes, self.signer)

    def test_full_protocol_safe_signed(self):
        st = self._make_site()
        from truot.prototype.crypto import make_bundle
        raw, sig = make_bundle(
            "cand", GOOD_WEIGHTS, [{"id": 0, "origin": "approved"}], self.signer
        )
        steps = []
        result = update(st, ALL_CONTROLS, raw, sig, lambda n: steps.append(n), lambda w: None)
        assert result == "committed"
        assert "sandbox" in steps
        assert "active" in steps

    def test_full_protocol_rejects_unsigned(self):
        st = self._make_site()
        rogue = Signer()
        from truot.prototype.crypto import make_bundle
        raw, sig = make_bundle(
            "cand", GOOD_WEIGHTS, [{"id": 0, "origin": "approved"}], rogue
        )
        steps = []
        result = update(st, ALL_CONTROLS, raw, sig, lambda n: steps.append(n), lambda w: None)
        assert result == "rejected"

    def test_full_protocol_rejects_incompetent(self):
        st = self._make_site()
        from truot.prototype.crypto import make_bundle
        raw, sig = make_bundle(
            "cand", BLIND_WEIGHTS, [{"id": 0, "origin": "approved"}], self.signer
        )
        steps = []
        result = update(st, ALL_CONTROLS, raw, sig, lambda n: steps.append(n), lambda w: None)
        assert result == "rejected"

    def test_observer_initial_state(self):
        st = self._make_site()
        obs = observe(st, {"expected_min": 0, "deferred": True})
        violations = check_invariants(obs)
        assert len(violations) == 0

    def test_reboot_on_valid_pointer(self):
        st = self._make_site()
        steps = []
        result = reboot(st, ALL_CONTROLS, lambda n: steps.append(n))
        assert result == "valid-pointer"
