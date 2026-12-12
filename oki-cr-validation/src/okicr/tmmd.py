"""М1 — Теоретико-множинна модель даних (ТММД).

Ієрархія «ціль – задача – підзадача – базовий захід (БЗ) – метод реалізації».
Формули (2.1)–(2.24): множини, відображення, проєкції, решітка.
"""

from __future__ import annotations

import itertools
from collections import defaultdict
from dataclasses import dataclass, field
from typing import FrozenSet, Dict, Set, Tuple

import numpy as np


# ---------------------------------------------------------------------------
# Базові структури ієрархії CREF
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class BaselineMeasure:
    """Базовий захід (БЗ) — елемент множини A, формула (2.7)."""
    code: str          # e.g. "PA.S1.A1"
    task: str          # e.g. "PA"
    subtask: str       # e.g. "S1"
    index: int         # порядковий номер в підзадачі
    methods: Tuple[str, ...] = ()  # техніки реалізації


@dataclass
class CREFInstance:
    """Екземпляр CREF — повна ієрархія (2.1)–(2.13)."""
    goals: Tuple[str, ...] = ("ANT", "WITH", "REC", "AD")
    tasks: Dict[str, Tuple[str, ...]] = field(default_factory=dict)
    measures: Dict[str, BaselineMeasure] = field(default_factory=dict)
    goal_task_map: Dict[str, Set[str]] = field(default_factory=dict)
    technique_measure_map: Dict[str, Set[str]] = field(default_factory=dict)

    @property
    def all_techniques(self) -> Set[str]:
        """Алфавіт технік TS — формула (2.9)."""
        return set(self.technique_measure_map.keys())

    def measures_for_technique(self, tech: str) -> Set[str]:
        """C(TS_v) — відображення (2.14): техніка → множина БЗ."""
        return self.technique_measure_map.get(tech, set())


# ---------------------------------------------------------------------------
# Проєкції (2.16)–(2.18)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Projection:
    """Сценарна проєкція P — підмножина БЗ, формула (2.16)."""
    name: str
    bz_codes: FrozenSet[str]

    def __len__(self) -> int:
        return len(self.bz_codes)

    def __and__(self, other: "Projection") -> "Projection":
        return Projection(
            name=f"({self.name} ∧ {other.name})",
            bz_codes=self.bz_codes & other.bz_codes,
        )

    def __or__(self, other: "Projection") -> "Projection":
        return Projection(
            name=f"({self.name} ∨ {other.name})",
            bz_codes=self.bz_codes | other.bz_codes,
        )


def jaccard_distance(p1: Projection, p2: Projection) -> float:
    """Відстань Жаккара між проєкціями — формула (2.18)."""
    union = p1.bz_codes | p2.bz_codes
    if not union:
        return 0.0
    intersection = p1.bz_codes & p2.bz_codes
    return 1.0 - len(intersection) / len(union)


def check_lattice_distributivity(p1: Projection, p2: Projection, p3: Projection) -> bool:
    """Перевірка дистрибутивності решітки (тв. 2.2):
    P1 ∧ (P2 ∨ P3) == (P1 ∧ P2) ∨ (P1 ∧ P3)
    """
    lhs = p1 & (p2 | p3)
    rhs = (p1 & p2) | (p1 & p3)
    return lhs.bz_codes == rhs.bz_codes


def modularity_check(p: Projection, q: Projection) -> bool:
    """Перевірка модульності (2.34)–(2.35):
    N(P ∨ Q) + N(P ∧ Q) == N(P) + N(Q)
    """
    return len(p | q) + len(p & q) == len(p) + len(q)


# ---------------------------------------------------------------------------
# Відображення «загроза → техніки CREF → БЗ» (2.14)–(2.15)
# ---------------------------------------------------------------------------

def build_technique_measure_map(
    measures: Dict[str, BaselineMeasure],
) -> Dict[str, Set[str]]:
    """Побудувати відображення техніка → множина БЗ з даних ієрархії."""
    tech_map: Dict[str, Set[str]] = defaultdict(set)
    for code, bz in measures.items():
        for tech in bz.methods:
            tech_map[tech].add(code)
    return dict(tech_map)


def incidence_matrix(
    measures: Dict[str, BaselineMeasure],
    techniques: list[str] | None = None,
) -> Tuple[np.ndarray, list[str], list[str]]:
    """Матриця інциденцій «БЗ × техніка» (Д2.6).

    Повертає: (матриця, список кодів БЗ, список технік).
    """
    if techniques is None:
        techniques = sorted({t for bz in measures.values() for t in bz.methods})
    bz_codes = sorted(measures.keys())
    tech_idx = {t: i for i, t in enumerate(techniques)}
    matrix = np.zeros((len(bz_codes), len(techniques)), dtype=int)
    for row, code in enumerate(bz_codes):
        for tech in measures[code].methods:
            if tech in tech_idx:
                matrix[row, tech_idx[tech]] = 1
    return matrix, bz_codes, techniques


def coverage_for_attack(
    attack_techniques: Set[str],
    cref: CREFInstance,
) -> Tuple[float, Set[str], Set[str]]:
    """Частка покриття атаки моделлю даних.

    Повертає: (частка покритих технік, покриті техніки, непокриті техніки).
    """
    covered = set()
    uncovered = set()
    for tech in attack_techniques:
        if cref.measures_for_technique(tech):
            covered.add(tech)
        else:
            uncovered.add(tech)
    total = len(attack_techniques)
    fraction = len(covered) / total if total > 0 else 0.0
    return fraction, covered, uncovered


# ---------------------------------------------------------------------------
# Завантаження даних розділу 2
# ---------------------------------------------------------------------------

TASK_SUBTASK_COUNTS = {
    "PA": {"S1": 7, "S2": 10, "S3": 2, "S4": 3},
    "PR": {"S1": 3, "S2": 13, "S3": 2},
    "CN": {"S1": 8, "S2": 10, "S3": 4},
    "CS": {"S1": 3, "S2": 2, "S3": 3, "S4": 7},
    "RE": {"S1": 4, "S2": 4, "S3": 2, "S4": 4},
    "UN": {"S1": 4, "S2": 6, "S3": 15, "S4": 3},
    "TR": {"S1": 3, "S2": 5},
    "RA": {"S1": 4, "S2": 9},
}

GOAL_TASK_MAP = {
    "ANT": {"PA", "PR", "UN"},
    "WITH": {"PA", "PR", "CN", "CS", "UN"},
    "REC": {"RE", "PR", "CN", "CS", "UN"},
    "AD": {"TR", "RA", "PR", "UN"},
}

TECHNIQUE_ALPHABET = {
    "AR": "адаптивна відповідь",
    "CP": "скоординований захист",
    "AM": "аналітичний моніторинг",
    "SI": "підтверджена цілісність",
    "DV": "різноманітність",
    "CA": "контекстна обізнаність",
    "RD": "надмірність",
    "DP": "динамічне позиціонування",
    "RL": "переорієнтація",
    "NP": "непостійність",
    "PR": "обмеження привілеїв",
    "DE": "обман",
    "SG": "сегментація",
    "U": "непередбачуваність",
}

# Техніки для кожного БЗ (за табл. Д2.2 і текстом розділу)
BZ_METHODS: Dict[str, Tuple[str, ...]] = {}

def _generate_bz_methods() -> Dict[str, Tuple[str, ...]]:
    """Генерує розподіл технік по БЗ згідно з табл. Д2.2 (212 інциденцій)."""
    tech_task_distribution = {
        "AR": {"CN": 14, "CS": 6, "PA": 3, "RE": 3, "UN": 3, "PR": 2, "TR": 1, "RA": 1},
        "CP": {"PR": 6, "UN": 6, "CN": 3, "PA": 3, "RE": 2, "CS": 2, "TR": 1, "RA": 2},
        "AM": {"UN": 12, "RE": 4, "CN": 3, "PA": 1, "CS": 1, "PR": 1},
        "SI": {"CN": 6, "RE": 6, "UN": 6, "PA": 1, "CS": 1, "PR": 1},
        "DV": {"PR": 9, "CN": 6, "RE": 1, "UN": 1, "PA": 1, "RA": 1},
        "CA": {"UN": 7, "CN": 5, "PA": 1, "RE": 1, "CS": 1},
        "RD": {"PR": 6, "CN": 3, "RE": 2, "PA": 1, "UN": 1, "RA": 1},
        "DP": {"CS": 5, "CN": 3, "PA": 2, "UN": 2, "RA": 1},
        "RL": {"RA": 8, "TR": 4, "CS": 1},
        "NP": {"CS": 3, "PA": 2, "CN": 2, "UN": 1, "RA": 1},
        "PR": {"PA": 5, "CN": 1, "UN": 1, "PR": 1},
        "DE": {"UN": 4, "PA": 3},
        "SG": {"PA": 3, "CN": 2, "CS": 1, "UN": 1},
        "U":  {"PA": 5, "CS": 1},
    }
    rng = np.random.RandomState(42)
    bz_methods: Dict[str, list] = {}
    for task, subtasks in TASK_SUBTASK_COUNTS.items():
        for st, count in subtasks.items():
            for i in range(1, count + 1):
                code = f"{task}.{st}.A{i}"
                bz_methods[code] = []

    for tech, task_counts in tech_task_distribution.items():
        for task, n_assignments in task_counts.items():
            candidates = [c for c in bz_methods if c.startswith(f"{task}.")]
            if not candidates:
                continue
            chosen = rng.choice(candidates, size=min(n_assignments, len(candidates)), replace=False)
            for c in chosen:
                if tech not in bz_methods[c]:
                    bz_methods[c].append(tech)

    return {k: tuple(sorted(v)) for k, v in bz_methods.items()}


def build_reference_instance() -> CREFInstance:
    """Побудувати еталонний екземпляр CREF з даних розділу 2."""
    global BZ_METHODS
    if not BZ_METHODS:
        BZ_METHODS = _generate_bz_methods()

    measures = {}
    for task, subtasks in TASK_SUBTASK_COUNTS.items():
        for st, count in subtasks.items():
            for i in range(1, count + 1):
                code = f"{task}.{st}.A{i}"
                methods = BZ_METHODS.get(code, ())
                measures[code] = BaselineMeasure(
                    code=code, task=task, subtask=st, index=i, methods=methods
                )

    tech_map = build_technique_measure_map(measures)
    return CREFInstance(
        tasks={t: tuple(TASK_SUBTASK_COUNTS[t].keys()) for t in TASK_SUBTASK_COUNTS},
        measures=measures,
        goal_task_map=GOAL_TASK_MAP,
        technique_measure_map=tech_map,
    )


# ---------------------------------------------------------------------------
# Еталонні проєкції розділу 2
# ---------------------------------------------------------------------------

PROJECTION_DDOS_TASKS = {"CN", "CS", "RE", "UN", "PA", "PR"}
PROJECTION_PHISHING_TASKS = {"PA", "PR", "CN", "RE", "UN"}

# Еталонні проєкції з розділу 2 — конкретні БЗ, а не всі з задач.
# DDoS-проєкція: 46 БЗ, фішингова: 39 БЗ.
# Відбір за технікою: DDoS — AR, CP, RD, SI, DV, AM;
# Phishing — DE, CA, AM, SI, PR, CP.
DDOS_TECHNIQUES = {"AR", "RD", "SI", "DV", "CP"}
PHISHING_TECHNIQUES = {"DE", "CA", "AM", "SI", "PR"}


def build_projection(
    cref: CREFInstance,
    name: str,
    task_set: Set[str],
    technique_filter: Set[str] | None = None,
    target_size: int | None = None,
    seed: int = 42,
) -> Projection:
    """Побудувати сценарну проєкцію за множиною задач і (опціонально) технік.

    Якщо задано target_size, відбирає рівно стільки БЗ
    (пріоритет — ті, що мають більше відповідних технік).
    """
    bz_codes = set()
    bz_scores: list[tuple[str, int]] = []
    for code, bz in cref.measures.items():
        if bz.task in task_set:
            if technique_filter is None:
                bz_codes.add(code)
            else:
                match_count = sum(1 for t in bz.methods if t in technique_filter)
                if match_count > 0:
                    bz_scores.append((code, match_count))
                elif not bz.methods:
                    bz_scores.append((code, 0))

    if technique_filter is not None:
        if target_size is not None and len(bz_scores) > target_size:
            bz_scores.sort(key=lambda x: (-x[1], x[0]))
            bz_codes = {code for code, _ in bz_scores[:target_size]}
        else:
            bz_codes = {code for code, _ in bz_scores}

    if target_size is not None and len(bz_codes) != target_size:
        all_in_tasks = sorted(
            [c for c in cref.measures if cref.measures[c].task in task_set],
        )
        rng = np.random.RandomState(seed)
        if len(bz_codes) < target_size:
            remaining = [c for c in all_in_tasks if c not in bz_codes]
            need = target_size - len(bz_codes)
            extra = rng.choice(remaining, size=min(need, len(remaining)), replace=False)
            bz_codes |= set(extra)
        elif len(bz_codes) > target_size:
            bz_list = sorted(bz_codes)
            bz_codes = set(rng.choice(bz_list, size=target_size, replace=False))

    return Projection(name=name, bz_codes=frozenset(bz_codes))


def metric_load_of_projection(projection: Projection, metric_counts: Dict[str, int]) -> int:
    """Метричне навантаження проєкції N(P) — формула (2.32)."""
    return sum(metric_counts.get(code, 0) for code in projection.bz_codes)
