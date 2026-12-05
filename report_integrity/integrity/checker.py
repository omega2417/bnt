"""Перевіряльники тверджень: V0 (правдоподібність), V1 (простежуваність),
V2 (V1 + розпізнавання змішування одиниць)."""

from __future__ import annotations

import pandas as pd

from .generator import Claim, true_value

CONFIRMED = "підтверджено"
NOT_CONFIRMED = "не підтверджено"
UNITS = "одиниці"
UNTRACEABLE = "не простежується"
STATUSES = [CONFIRMED, NOT_CONFIRMED, UNITS, UNTRACEABLE]

EPS_ABS = 0.06    # округлення у звіті до 0,1
EPS_REL = 0.005

# Коефіцієнт u переведення (заявлена одиниця -> очікувана одиниця)
UNIT_FACTORS = {("год", "хв"): 60.0, ("с", "хв"): 1 / 60.0}

recompute = true_value


def within_tolerance(recomputed: float, claimed: float, u: float = 1.0,
                     eps_abs: float = EPS_ABS, eps_rel: float = EPS_REL) -> bool:
    """Критерій підтвердження — формула (2)."""
    return abs(recomputed - claimed * u) <= max(eps_abs, eps_rel * abs(recomputed))


def check_v0(table: pd.DataFrame, claim: Claim) -> str:
    """V0: лише правдоподібний діапазон колонки, без реєстру простежуваності."""
    if claim.expected_unit == "%":
        upper = 100.0
    elif claim.transform == "sum":
        upper = float(table[claim.column].sum())
    else:
        upper = float(table[claim.column].max())
    return CONFIRMED if 0.0 <= claim.value <= upper else NOT_CONFIRMED


def check_v1(table: pd.DataFrame, claim: Claim, eps_abs: float = EPS_ABS,
             eps_rel: float = EPS_REL) -> str:
    """V1: перерахунок за реєстром згідно з (1)–(2)."""
    recomputed = recompute(table, claim)
    if recomputed is None:
        return UNTRACEABLE
    ok = within_tolerance(recomputed, claim.value, 1.0, eps_abs, eps_rel)
    return CONFIRMED if ok else NOT_CONFIRMED


def check_v2(table: pd.DataFrame, claim: Claim, eps_abs: float = EPS_ABS,
             eps_rel: float = EPS_REL) -> str:
    """V2: V1 + статус «одиниці», якщо збіг досягається лише за u != 1."""
    status = check_v1(table, claim, eps_abs, eps_rel)
    if status != NOT_CONFIRMED:
        return status
    u = UNIT_FACTORS.get((claim.unit, claim.expected_unit))
    if u is not None and within_tolerance(recompute(table, claim), claim.value, u,
                                          eps_abs, eps_rel):
        return UNITS
    return NOT_CONFIRMED
