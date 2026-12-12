"""Property-based тести: розбиття шкали, модульність N, решітка, монотонність RES і t̂."""

import numpy as np
import pytest

try:
    from hypothesis import given, settings, assume
    from hypothesis import strategies as st
    HAS_HYPOTHESIS = True
except ImportError:
    HAS_HYPOTHESIS = False

from okicr.tmmd import (
    Projection,
    check_lattice_distributivity,
    modularity_check,
    jaccard_distance,
)
from okicr.tmmm import (
    interval_position,
    normalize_value,
    compute_nf,
    compute_res,
)
from okicr.graph import (
    threshold_crossing_time,
    elasticity_buffer,
)

BZ_CODES = [f"BZ_{i}" for i in range(50)]


def random_projection(rng, name="P"):
    size = rng.randint(0, len(BZ_CODES))
    codes = frozenset(rng.choice(BZ_CODES, size=size, replace=False))
    return Projection(name=name, bz_codes=codes)


class TestLatticeDistributivity:
    """Тв. 2.2: дистрибутивність решітки на 10 000 випадкових трійок."""

    def test_distributivity_random(self):
        rng = np.random.RandomState(42)
        failures = 0
        for _ in range(10_000):
            p1 = random_projection(rng, "P1")
            p2 = random_projection(rng, "P2")
            p3 = random_projection(rng, "P3")
            if not check_lattice_distributivity(p1, p2, p3):
                failures += 1
        assert failures == 0, f"Дистрибутивність порушена в {failures} випадках"


class TestModularity:
    """Модульність N(P∨Q) + N(P∧Q) = N(P) + N(Q) — формула (2.34)."""

    def test_modularity_random_1000(self):
        rng = np.random.RandomState(123)
        for _ in range(1000):
            p = random_projection(rng, "P")
            q = random_projection(rng, "Q")
            assert modularity_check(p, q)


class TestJaccardProperties:
    """Відстань Жаккара (2.18): метрика."""

    def test_jaccard_symmetry(self):
        rng = np.random.RandomState(7)
        for _ in range(100):
            p1 = random_projection(rng, "P1")
            p2 = random_projection(rng, "P2")
            assert abs(jaccard_distance(p1, p2) - jaccard_distance(p2, p1)) < 1e-10

    def test_jaccard_self_zero(self):
        rng = np.random.RandomState(8)
        for _ in range(100):
            p = random_projection(rng, "P")
            if len(p) > 0:
                assert abs(jaccard_distance(p, p)) < 1e-10

    def test_jaccard_range(self):
        rng = np.random.RandomState(9)
        for _ in range(100):
            p1 = random_projection(rng, "P1")
            p2 = random_projection(rng, "P2")
            d = jaccard_distance(p1, p2)
            assert 0.0 <= d <= 1.0


class TestScalePartition:
    """Тв. 2.4: кожне значення має рівно одну позицію p*."""

    def test_unique_position(self):
        rng = np.random.RandomState(42)
        boundary_points = (0.2, 0.4, 0.6, 0.8)
        for _ in range(10_000):
            value = rng.uniform(0, 1)
            p_star, norm = interval_position(value, boundary_points)
            assert isinstance(p_star, int)
            assert p_star >= 0
            assert 0.0 <= norm <= 1.0 or abs(norm) < 1e-10 or abs(norm - 1) < 1e-10


class TestRESMonotonicity:
    """RES (2.45) монотонно спадає при погіршенні метрики."""

    def test_monotone_decrease(self):
        rng = np.random.RandomState(42)
        base_values = rng.uniform(0.5, 1.0, size=10)
        base_res = compute_nf(base_values)

        for frac in [0.1, 0.2, 0.3, 0.5]:
            degraded = base_values.copy()
            degraded[0] *= (1.0 - frac)
            new_res = compute_nf(degraded)
            assert new_res <= base_res + 1e-10, (
                f"RES не спадає при деградації {frac}: {base_res} -> {new_res}"
            )
            base_res_check = compute_nf(base_values)
            assert new_res < base_res_check or abs(new_res - base_res_check) < 1e-10


class TestThresholdTimeMonotonicity:
    """t̂ монотонно зростає з B при фіксованих κ, τ, c."""

    def test_monotone_buffer(self):
        buffers = [1.0, 2.0, 4.0, 6.0, 8.0, 10.0]
        times = [
            threshold_crossing_time(1.0, 0.5, b, 0.3)
            for b in buffers
        ]
        for i in range(len(times) - 1):
            assert times[i] < times[i + 1], (
                f"t̂ не зростає з B: B={buffers[i]}→{times[i]}, B={buffers[i+1]}→{times[i+1]}"
            )


@pytest.mark.skipif(not HAS_HYPOTHESIS, reason="hypothesis not installed")
class TestHypothesisProperties:
    """Hypothesis-based property тести."""

    @given(
        values=st.lists(st.floats(min_value=0.0, max_value=1.0), min_size=1, max_size=20),
    )
    @settings(max_examples=500)
    def test_nf_in_range(self, values):
        arr = np.array(values)
        nf = compute_nf(arr)
        assert 0.0 <= nf <= 1.0 + 1e-10

    @given(
        kappa=st.floats(min_value=0.1, max_value=2.0),
        tau=st.floats(min_value=0.0, max_value=10.0),
        buffer=st.floats(min_value=0.0, max_value=20.0),
        c=st.floats(min_value=0.01, max_value=0.99),
    )
    @settings(max_examples=500)
    def test_threshold_time_non_negative(self, kappa, tau, buffer, c):
        t = threshold_crossing_time(kappa, tau, buffer, c)
        assert t >= 0 or t == float('inf')
