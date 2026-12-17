"""Tests for the synthetic detector and sentinel contract."""
import numpy as np
from truot.prototype.detector import (
    telemetry,
    competent,
    GOOD_WEIGHTS,
    BLIND_WEIGHTS,
    _build_sentinels,
)


class TestDetector:
    def test_good_weights_pass_contract(self):
        assert competent(GOOD_WEIGHTS)

    def test_blind_weights_fail_contract(self):
        assert not competent(BLIND_WEIGHTS)

    def test_telemetry_shape(self):
        rng = np.random.default_rng(42)
        X = telemetry(rng, 100, "normal")
        assert X.shape == (100, 4)

    def test_injection_telemetry(self):
        rng = np.random.default_rng(42)
        X = telemetry(rng, 1000, "injection")
        assert X[:, 1].mean() > 4.0

    def test_flatline_telemetry(self):
        rng = np.random.default_rng(42)
        X = telemetry(rng, 1000, "flatline")
        assert X[:, 3].mean() > 4.0

    def test_sentinels_cached(self):
        s1 = _build_sentinels(seed=7)
        s2 = _build_sentinels(seed=7)
        assert set(s1.keys()) == {"normal", "injection", "flatline"}
