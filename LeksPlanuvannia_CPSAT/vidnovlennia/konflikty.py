"""Мінімальні набори конфліктних зобов'язань (формула (6)).

Для кожної послуги вводиться припущення b_i => C_i <= R_i.  Якщо модель з усіма
припущеннями недопустима, CP-SAT повертає достатню підмножину припущень; далі її
мінімізують послідовним вилученням по одному елементу, доки набір лишається
недопустимим.  Результат – мінімальна за включенням множина послуг, резервів
яких неможливо дотриматися одночасно за жодного розподілу бригад.
"""
from ortools.sat.python import cp_model

from .model import ModelRozkladu, _rozviazuvach


def _model_z_prypushchenniamy(d, w, R, brygad):
    mr = ModelRozkladu(d, w, R, brygad)
    b = [mr.m.NewBoolVar(f"b{i}") for i in range(mr.n)]
    for i in range(mr.n):
        mr.m.Add(mr.C[i] <= mr.R[i]).OnlyEnforceIf(b[i])
    return mr, b


def _dopustymyi(d, w, R, brygad, nabir, limit):
    """Чи можна одночасно дотриматися резервів послуг з набору `nabir`?
    Повертає (так/ні/None, якщо ліміт часу вичерпано; достатня підмножина)."""
    mr, b = _model_z_prypushchenniamy(d, w, R, brygad)
    mr.m.AddAssumptions([b[i] for i in nabir])
    s = _rozviazuvach(limit)
    st = s.Solve(mr.m)
    if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return True, None
    if st == cp_model.INFEASIBLE:
        idx = {v.Index(): i for i, v in enumerate(b)}
        yadro = sorted(idx[j] for j in s.SufficientAssumptionsForInfeasibility() if j in idx)
        return False, (yadro or sorted(nabir))
    return None, None


def minimalnyi_konflikt(d, w, R, brygad, limit=3.0):
    """Повернути мінімальний набір конфліктних зобов'язань (перелік індексів послуг)
    або порожній перелік, якщо всіх резервів можна дотриматися одночасно."""
    n = len(d)
    ok, yadro = _dopustymyi(d, w, R, brygad, list(range(n)), limit)
    if ok or ok is None:
        return []
    nabir = list(yadro)
    for i in list(nabir):                     # послідовне вилучення по одному елементу
        sproba = [j for j in nabir if j != i]
        if not sproba:
            continue
        ok, _ = _dopustymyi(d, w, R, brygad, sproba, limit)
        if ok is False:                       # без i набір і далі недопустимий – i зайвий
            nabir = sproba
    return sorted(nabir)
