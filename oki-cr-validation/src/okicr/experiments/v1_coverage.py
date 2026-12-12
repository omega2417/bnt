"""V1 — Покриття загроз моделлю даних (М1).

Гіпотеза: для більшості технік ATT&CK, що трапляються в реальних інцидентах,
ТММД містить хоча б один БЗ, тобто C(TS_v) ≠ ∅ за (2.14).
"""

from __future__ import annotations

from typing import Dict, Set

import numpy as np

from okicr.tmmd import (
    build_reference_instance,
    build_projection,
    coverage_for_attack,
    jaccard_distance,
    check_lattice_distributivity,
    Projection,
)


def run_v1(
    incident_techniques: Dict[str, Set[str]] | None = None,
) -> Dict:
    """Виконати V1: покриття загроз.

    Параметри:
        incident_techniques: словник {id_інциденту: множина_технік_ATT&CK}.
            Якщо None, використовуються демонстраційні дані.
    """
    cref = build_reference_instance()
    results = {"checks": [], "coverage_by_tactic": {}, "gaps": []}

    # Демонстраційні техніки (з ATT&CK)
    if incident_techniques is None:
        incident_techniques = {
            "demo_ddos": {"AR", "CP", "AM", "SI", "RD"},
            "demo_phishing": {"CA", "AM", "DE", "SI", "PR"},
            "demo_ransomware": {"DP", "NP", "SG", "RL", "DV"},
        }

    # Покриття для кожного інциденту
    all_covered = set()
    all_uncovered = set()
    for inc_id, techniques in incident_techniques.items():
        frac, covered, uncovered = coverage_for_attack(techniques, cref)
        results["coverage_by_tactic"][inc_id] = {
            "fraction": frac,
            "covered": sorted(covered),
            "uncovered": sorted(uncovered),
            "n_techniques": len(techniques),
        }
        all_covered |= covered
        all_uncovered |= uncovered

    total_techs = all_covered | all_uncovered
    overall_coverage = len(all_covered) / len(total_techs) if total_techs else 0.0
    results["overall_coverage"] = overall_coverage
    results["gaps"] = sorted(all_uncovered)

    # Перевірка дистрибутивності решітки
    rng = np.random.RandomState(42)
    bz_codes = sorted(cref.measures.keys())
    lattice_failures = 0
    for _ in range(10_000):
        s1 = frozenset(rng.choice(bz_codes, size=rng.randint(1, 20), replace=False))
        s2 = frozenset(rng.choice(bz_codes, size=rng.randint(1, 20), replace=False))
        s3 = frozenset(rng.choice(bz_codes, size=rng.randint(1, 20), replace=False))
        p1 = Projection("P1", s1)
        p2 = Projection("P2", s2)
        p3 = Projection("P3", s3)
        if not check_lattice_distributivity(p1, p2, p3):
            lattice_failures += 1
    results["lattice_test"] = {
        "triples_tested": 10_000,
        "failures": lattice_failures,
        "passed": lattice_failures == 0,
    }

    return results


if __name__ == "__main__":
    r = run_v1()
    print(f"V1 Покриття загроз: {r['overall_coverage']:.1%}")
    print(f"Прогалини: {r['gaps']}")
    print(f"Решітка: {r['lattice_test']['failures']} порушень з {r['lattice_test']['triples_tested']}")
