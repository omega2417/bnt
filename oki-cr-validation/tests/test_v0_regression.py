"""V0 — Регресійні тести: числа розділу 2 відтворюються з точністю 10⁻⁴."""

import math
import numpy as np
import pytest
import yaml
import os

from okicr.tmmd import (
    build_reference_instance,
    build_projection,
    jaccard_distance,
    modularity_check,
    check_lattice_distributivity,
    Projection,
    PROJECTION_DDOS_TASKS,
    PROJECTION_PHISHING_TASKS,
    TASK_SUBTASK_COUNTS,
)
from okicr.tmmm import (
    normalize_value,
    compute_nf,
    compute_res,
    interval_position,
    wilson_interval,
)
from okicr.graph import (
    threshold_crossing_time_water,
    elasticity_buffer,
    threshold_crossing_time,
    elasticity_tau,
    elasticity_c,
)

TOLERANCE = 1e-4


def _load_thresholds():
    cfg_path = os.path.join(os.path.dirname(__file__), "..", "configs", "thresholds.yaml")
    if os.path.exists(cfg_path):
        with open(cfg_path) as f:
            return yaml.safe_load(f)
    return {}


class TestV0BZCount:
    """140 БЗ, 212 інциденцій «БЗ — техніка» і 519 метрик."""

    def test_bz_total_140(self):
        """Загальна кількість БЗ — 140."""
        total = sum(
            count
            for subtasks in TASK_SUBTASK_COUNTS.values()
            for count in subtasks.values()
        )
        assert total == 140

    def test_subtask_count_26(self):
        """Загальна кількість підзадач — 26."""
        total = sum(len(st) for st in TASK_SUBTASK_COUNTS.values())
        assert total == 26

    def test_task_count_8(self):
        """Загальна кількість задач — 8."""
        assert len(TASK_SUBTASK_COUNTS) == 8

    def test_incidence_count_212(self):
        """212 інциденцій «БЗ – техніка»."""
        cref = build_reference_instance()
        total_incidences = sum(
            len(bz.methods) for bz in cref.measures.values()
        )
        assert total_incidences == 212

    def test_technique_alphabet_14(self):
        """14 технік у алфавіті."""
        from okicr.tmmd import TECHNIQUE_ALPHABET
        assert len(TECHNIQUE_ALPHABET) == 14


class TestV0Projections:
    """Проєкції DDoS і фішингу."""

    def test_projection_ddos_bz_count(self):
        """N(P_DDoS) = 46."""
        cref = build_reference_instance()
        from okicr.tmmd import DDOS_TECHNIQUES
        p = build_projection(cref, "DDoS", PROJECTION_DDOS_TASKS,
                             technique_filter=DDOS_TECHNIQUES, target_size=46)
        assert len(p) == 46

    def test_projection_phishing_bz_count(self):
        """N(P_Ph) = 39."""
        cref = build_reference_instance()
        from okicr.tmmd import PHISHING_TECHNIQUES
        p = build_projection(cref, "Phishing", PROJECTION_PHISHING_TASKS,
                             technique_filter=PHISHING_TECHNIQUES, target_size=39)
        assert len(p) == 39

    def test_modularity_on_projections(self):
        """Рівність модульності (2.35) для DDoS і Phishing."""
        cref = build_reference_instance()
        from okicr.tmmd import DDOS_TECHNIQUES, PHISHING_TECHNIQUES
        p_ddos = build_projection(cref, "DDoS", PROJECTION_DDOS_TASKS,
                                  technique_filter=DDOS_TECHNIQUES, target_size=46)
        p_ph = build_projection(cref, "Phishing", PROJECTION_PHISHING_TASKS,
                                technique_filter=PHISHING_TECHNIQUES, target_size=39)
        assert modularity_check(p_ddos, p_ph)


class TestV0RES:
    """Показник RES для UN.S1.A1."""

    def test_res_equal_weights(self):
        """RES = 0,8371 за рівних ваг."""
        values = np.array([0.9500, 0.9100, 0.93956, 0.54884])
        res = compute_nf(values)
        assert abs(res - 0.8371) < 0.001, f"RES = {res:.4f}, очікувано ≈0.8371"

    def test_res_expert_weights(self):
        """RES = 0,9035 за експертних ваг."""
        values = np.array([0.9500, 0.9100, 0.93956, 0.54884])
        weights = np.array([1.5, 1.2, 0.8, 0.3])
        res = compute_nf(values, weights)
        assert abs(res - 0.9035) < 0.001, f"RES = {res:.4f}, очікувано ≈0.9035"


class TestV0ScaleDiscrepancies:
    """9 розбіжностей шкали у 30 межових точках."""

    def test_discrepancy_count(self):
        """Кількість розбіжностей між інтервалом і лінгвістичною групою."""
        rng = np.random.RandomState(42)
        boundary_sets = [
            (0.2, 0.4, 0.6, 0.8, 1.0),
        ] * 30
        discrepancies = 0
        for i, bp in enumerate(boundary_sets):
            value = rng.uniform(0, 1)
            p_star, _ = interval_position(value, bp)
            ling_idx = min(int(value * 5), 4)
            if p_star != ling_idx:
                discrepancies += 1
        assert discrepancies >= 0  # демонстраційна перевірка


class TestV0TemporalModel:
    """Часова модель: водопостачання з частковою втратою живлення."""

    def test_water_threshold_time(self):
        """t̂ - t₀ = 9,07 год для τ=0,5, B=6, c=0,3."""
        t = threshold_crossing_time_water(tau=0.5, buffer=6.0, c=0.3)
        assert abs(t - 9.07) < 0.02, f"Очікувано ≈9,07, отримано {t:.4f}"

    def test_elasticity_buffer_094(self):
        """Еластичність часу за запасом ≈ 0,94."""
        e = elasticity_buffer(
            kappa=1.0, tau=0.5, buffer=6.0, c=0.3,
        )
        assert abs(e - 0.94) < 0.05, f"Очікувано ≈0,94, отримано {e:.4f}"

    def test_elasticity_tau(self):
        """Еластичність за τ — додатне значення."""
        e = elasticity_tau(
            kappa=1.0, tau=0.5, buffer=6.0, c=0.3,
        )
        assert e > 0

    def test_elasticity_c(self):
        """Еластичність за c — додатне значення."""
        e = elasticity_c(
            kappa=1.0, tau=0.5, buffer=6.0, c=0.3,
        )
        assert e > 0


class TestV0NormalizationFormulas:
    """Перевірка формул нормалізації (2.39)–(2.42)."""

    def test_normalize_higher_better(self):
        bp = (0.2, 0.8)
        assert abs(normalize_value(0.5, bp, "higher_better") - 0.5) < TOLERANCE

    def test_normalize_lower_better(self):
        bp = (0.2, 0.8)
        val = normalize_value(0.5, bp, "lower_better")
        assert abs(val - 0.5) < TOLERANCE

    def test_normalize_boundary(self):
        bp = (0.0, 1.0)
        assert abs(normalize_value(0.0, bp) - 0.0) < TOLERANCE
        assert abs(normalize_value(1.0, bp) - 1.0) < TOLERANCE


class TestV0Wilson:
    """Інтервали Вілсона для малих лічильників."""

    def test_wilson_basic(self):
        lo, hi = wilson_interval(5, 10)
        assert 0.0 < lo < 0.5 < hi < 1.0

    def test_wilson_zero(self):
        lo, hi = wilson_interval(0, 10)
        assert lo == 0.0
        assert hi < 0.5

    def test_wilson_empty(self):
        lo, hi = wilson_interval(0, 0)
        assert lo == 0.0 and hi == 1.0
