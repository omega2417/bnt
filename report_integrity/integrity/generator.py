"""Генератор синтетичних звітів і мутантів (помилок з відомою істиною)."""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

SECTORS = ["енергетика", "фінанси", "транспорт", "зв'язок"]

ERROR_TYPES = ["correct", "denominator", "units", "missing_row", "arithmetic", "subtle"]
MUTATIONS = ERROR_TYPES[1:]
ERROR_LABELS = {
    "correct": "правильне",
    "denominator": "знаменник",
    "units": "одиниці",
    "missing_row": "неіснуючий рядок",
    "arithmetic": "арифметика 5–20 %",
    "subtle": "тонке 1–3 %",
}


@dataclass(frozen=True)
class Claim:
    """Кількісне твердження разом із записом реєстру простежуваності.

    value/unit — те, що написано у звіті; решта полів — реєстр: де у вихідній
    таблиці лежить це число і як його перерахувати.
    """

    claim_id: str
    kind: str
    value: float
    unit: str
    expected_unit: str
    filter_col: str | None      # None — уся таблиця
    filter_val: str | None
    column: str
    transform: str              # value | mean | sum | max | ratio
    denom_column: str | None = None
    error_type: str = "correct"  # істина, відома лише генератору


def _rows(table: pd.DataFrame, claim: Claim) -> pd.DataFrame:
    if claim.filter_col is None:
        return table
    return table[table[claim.filter_col] == claim.filter_val]


def true_value(table: pd.DataFrame, claim: Claim) -> float | None:
    """Перерахунок значення за реєстром — формула (1). None, якщо фільтр порожній."""
    rows = _rows(table, claim)
    if rows.empty:
        return None
    col = rows[claim.column].to_numpy(dtype=float)
    if claim.transform == "ratio":
        scale = 100.0 if claim.expected_unit == "%" else 1.0
        return float(scale * col.sum() / rows[claim.denom_column].to_numpy(dtype=float).sum())
    if claim.transform == "sum":
        return float(col.sum())
    if claim.transform == "max":
        return float(col.max())
    return float(col.mean())  # mean; value — середнє за єдиним рядком


def make_table(rng: np.random.Generator) -> pd.DataFrame:
    """Таблиця з 8–12 сценаріями експерименту з кіберстійкості."""
    n = int(rng.integers(8, 13))
    events = rng.integers(40, 400, size=n)
    missed = rng.binomial(events, rng.uniform(0.02, 0.25, size=n))
    return pd.DataFrame({
        "scenario": [f"S{i + 1:02d}" for i in range(n)],
        "sector": rng.choice(SECTORS, size=n),
        "events": events,
        "missed": missed,
        "mttr_min": rng.integers(20, 480, size=n),
    })


def make_claims(rng: np.random.Generator, table: pd.DataFrame) -> list[Claim]:
    """10 правильних тверджень п'яти видів (по два), округлених до 0,1."""
    sectors = list(pd.unique(table["sector"]))

    def two_sectors() -> list[str]:
        return list(rng.choice(sectors, size=2, replace=len(sectors) < 2))

    specs: list[dict] = []
    for s in two_sectors():
        specs.append(dict(kind="miss_share", unit="%", filter_col="sector", filter_val=s,
                          column="missed", transform="ratio", denom_column="events"))
    for s in two_sectors():
        specs.append(dict(kind="mean_mttr", unit="хв", filter_col="sector", filter_val=s,
                          column="mttr_min", transform="mean"))
    specs.append(dict(kind="max_mttr", unit="хв", filter_col=None, filter_val=None,
                      column="mttr_min", transform="max"))
    specs.append(dict(kind="max_mttr", unit="хв", filter_col="sector",
                      filter_val=str(rng.choice(sectors)), column="mttr_min", transform="max"))
    specs.append(dict(kind="sum_events", unit="подій", filter_col=None, filter_val=None,
                      column="events", transform="sum"))
    specs.append(dict(kind="sum_events", unit="подій", filter_col="sector",
                      filter_val=str(rng.choice(sectors)), column="events", transform="sum"))
    for sc in rng.choice(table["scenario"], size=2, replace=False):
        column = str(rng.choice(["mttr_min", "events", "missed"]))
        specs.append(dict(kind="scenario_value", unit="хв" if column == "mttr_min" else "подій",
                          filter_col="scenario", filter_val=str(sc), column=column,
                          transform="value"))

    claims = []
    for i, spec in enumerate(specs):
        draft = Claim(claim_id=f"C{i + 1:02d}", value=0.0, expected_unit=spec["unit"], **spec)
        claims.append(replace(draft, value=round(true_value(table, draft), 1)))
    return claims


def mutate(rng: np.random.Generator, table: pd.DataFrame, claim: Claim,
           mtype: str) -> Claim | None:
    """Внести у твердження помилку типу mtype. None — тип незастосовний."""
    rows = _rows(table, claim)
    v = claim.value

    if mtype == "denominator":
        col = rows[claim.column].to_numpy(dtype=float)
        if claim.transform == "ratio":      # частка від кількості сценаріїв
            new = 100.0 * col.sum() / len(rows)
        elif claim.transform == "sum":      # середнє подано як суму
            new = col.mean()
        elif claim.transform in ("mean", "value"):  # сума подана як середнє
            new = col.sum()
        else:
            return None
        return replace(claim, value=round(float(new), 1), error_type=mtype)

    if mtype == "units":
        if claim.expected_unit == "хв":     # хвилини подано як години
            return replace(claim, value=round(v / 60.0, 3), unit="год", error_type=mtype)
        if claim.expected_unit == "%":      # відсотки подано як частку
            return replace(claim, value=round(v / 100.0, 3), unit="частка", error_type=mtype)
        return None

    if mtype == "missing_row":              # посилання на сценарій, якого немає
        return replace(claim, filter_col="scenario",
                       filter_val=f"S{int(rng.integers(40, 99))}", error_type=mtype)

    lo, hi = (0.05, 0.20) if mtype == "arithmetic" else (0.01, 0.03)
    factor = 1.0 + float(rng.choice([-1.0, 1.0])) * float(rng.uniform(lo, hi))
    return replace(claim, value=round(v * factor, 1), error_type=mtype)


def is_equivalent(original: Claim, mutant: Claim) -> bool:
    """Еквівалентний мутант: значення, фільтр та одиниця не змінилися."""
    return (mutant.value == original.value and mutant.unit == original.unit
            and mutant.filter_col == original.filter_col
            and mutant.filter_val == original.filter_val)


def make_report(rng: np.random.Generator, p_error: float = 0.45
                ) -> tuple[pd.DataFrame, list[Claim], int]:
    """Звіт: таблиця, твердження (частина — мутанти) і кількість вилучених
    еквівалентних мутантів."""
    table = make_table(rng)
    claims, n_equivalent = [], 0
    for claim in make_claims(rng, table):
        if rng.random() >= p_error:
            claims.append(claim)
            continue
        mutant = None
        while mutant is None:               # незастосовний тип — обираємо інший
            mutant = mutate(rng, table, claim, str(rng.choice(MUTATIONS)))
        if is_equivalent(claim, mutant):
            n_equivalent += 1
        else:
            claims.append(mutant)
    return table, claims, n_equivalent
