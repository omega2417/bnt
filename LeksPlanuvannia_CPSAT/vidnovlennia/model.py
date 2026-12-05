"""Моделі CP-SAT для розподілу бригад відновлення.

Обмеження (1): кожну роботу виконує рівно одна бригада, роботи однієї бригади
не перетинаються (NoOverlap над необов'язковими інтервальними змінними).
Величини (2): l_i = [C_i > R_i] – порушення мінімуму, o_i = max(0, C_i - R_i).
Цілі: базова  min Σ w_i C_i  та лексикографічна (3):
    1) min Σ w_i l_i;  2) min max_i o_i;  3) min Σ w_i C_i.
"""
from dataclasses import dataclass

from ortools.sat.python import cp_model

LIMIT_SEK = 3.0     # ліміт часу на одну задачу, с
ZERNO_ROZVIAZUVACHA = 1


@dataclass
class Plan:
    """Розклад: для кожної бригади – упорядкований перелік робіт."""
    cherhy: list            # cherhy[k] = [i1, i2, ...] – порядок робіт бригади k
    z_porush: int = None    # планова зважена кількість порушень Σ w·l
    z_perev: int = None     # планове найбільше перевищення резерву, кроки
    z_prostii: int = None   # плановий зважений простій Σ w·C, кроки
    optymalnyi: bool = True # чи доведено оптимальність на всіх рівнях
    chas: float = 0.0       # сумарний час розв'язування, с


def _rozviazuvach(limit=LIMIT_SEK):
    s = cp_model.CpSolver()
    s.parameters.num_search_workers = 1          # один потік – відтворюваність
    s.parameters.random_seed = ZERNO_ROZVIAZUVACHA
    s.parameters.max_time_in_seconds = limit
    return s


class ModelRozkladu:
    """Спільна частина моделі: змінні, обмеження (1) і величини (2)."""

    def __init__(self, d, w, R, brygad):
        self.d = [int(v) for v in d]
        self.w = [int(v) for v in w]
        self.R = [int(v) for v in R]
        self.n = len(self.d)
        self.K = int(brygad)
        self.horyzont = sum(self.d)
        m = self.m = cp_model.CpModel()
        n, K, H = self.n, self.K, self.horyzont
        self.S = [m.NewIntVar(0, H, f"S{i}") for i in range(n)]
        self.C = [m.NewIntVar(0, H, f"C{i}") for i in range(n)]
        self.x = [[m.NewBoolVar(f"x{i}_{k}") for k in range(K)] for i in range(n)]
        for i in range(n):
            m.Add(self.C[i] == self.S[i] + self.d[i])
            m.AddExactlyOne(self.x[i])
        for k in range(K):
            m.AddNoOverlap([
                m.NewOptionalIntervalVar(self.S[i], self.d[i], self.C[i], self.x[i][k], f"I{i}_{k}")
                for i in range(n)])
        # бригади однакові: перша послуга – завжди на бригаді 0 (усунення симетрії)
        m.Add(self.x[0][0] == 1)
        # l_i = 1, якщо резерв вичерпано;  o_i – перевищення резерву
        self.l = [m.NewBoolVar(f"l{i}") for i in range(n)]
        self.o = [m.NewIntVar(0, H, f"o{i}") for i in range(n)]
        for i in range(n):
            m.Add(self.C[i] <= self.R[i]).OnlyEnforceIf(self.l[i].Not())
            m.Add(self.C[i] >= self.R[i] + 1).OnlyEnforceIf(self.l[i])
            m.Add(self.o[i] >= self.C[i] - self.R[i])
        self.o_max = m.NewIntVar(0, H, "o_max")
        m.AddMaxEquality(self.o_max, self.o)
        self.porush = sum(self.w[i] * self.l[i] for i in range(n))
        self.prostii = sum(self.w[i] * self.C[i] for i in range(n))

    def cherhy(self, solver):
        """Зчитати з розв'язку порядок робіт кожної бригади."""
        res = [[] for _ in range(self.K)]
        for i in range(self.n):
            k = next(k for k in range(self.K) if solver.Value(self.x[i][k]))
            res[k].append((solver.Value(self.S[i]), i))
        return [[i for _, i in sorted(q)] for q in res]


def _minimizuvaty(mr, vyraz, limit, pidkazka=None):
    """Мінімізувати вираз; повернути (розв'язувач, статус)."""
    mr.m.ClearHints()
    if pidkazka is not None:
        for zm, val in pidkazka:
            mr.m.AddHint(zm, val)
    mr.m.Minimize(vyraz)
    s = _rozviazuvach(limit)
    st = s.Solve(mr.m)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise RuntimeError("CP-SAT не знайшов розкладу: " + s.StatusName(st))
    return s, st


def _pidkazka(mr, s):
    zm = mr.S + [v for row in mr.x for v in row]
    return [(v, s.Value(v)) for v in zm]


def plan_min_prostii(d, w, R, brygad, limit=LIMIT_SEK, eps_porush=None):
    """Базова ціль: min Σ w·C.  Якщо задано eps_porush – за умови Σ w·l <= eps_porush
    (метод ε-обмежень для фронту Парето)."""
    mr = ModelRozkladu(d, w, R, brygad)
    if eps_porush is not None:
        mr.m.Add(mr.porush <= int(eps_porush))
    s, st = _minimizuvaty(mr, mr.prostii, limit)
    return Plan(mr.cherhy(s), s.Value(mr.porush), s.Value(mr.o_max), s.Value(mr.prostii),
                st == cp_model.OPTIMAL, s.WallTime())


def plan_leks(d, w, R, brygad, limit=LIMIT_SEK):
    """Лексикографічна ціль (3): три послідовні задачі; оптимум кожного рівня
    фіксується як обмеження для наступного."""
    mr = ModelRozkladu(d, w, R, brygad)
    s1, st1 = _minimizuvaty(mr, mr.porush, limit)
    z1 = s1.Value(mr.porush)
    mr.m.Add(mr.porush <= z1)
    s2, st2 = _minimizuvaty(mr, mr.o_max, limit, _pidkazka(mr, s1))
    z2 = s2.Value(mr.o_max)
    mr.m.Add(mr.o_max <= z2)
    s3, st3 = _minimizuvaty(mr, mr.prostii, limit, _pidkazka(mr, s2))
    opt = all(st == cp_model.OPTIMAL for st in (st1, st2, st3))
    return Plan(mr.cherhy(s3), z1, z2, s3.Value(mr.prostii), opt,
                s1.WallTime() + s2.WallTime() + s3.WallTime())
