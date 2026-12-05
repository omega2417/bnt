"""Верифікація кількісних тверджень і рисунків у звітах з кіберстійкості.

Пакет реалізує інформаційну технологію зі статті: реєстр простежуваності,
перевіряльники V0/V1/V2, мутаційне тестування та аудит рисунків.
"""

from .checker import (CONFIRMED, NOT_CONFIRMED, UNITS, UNTRACEABLE, STATUSES,
                      check_v0, check_v1, check_v2, recompute)
from .generator import ERROR_TYPES, ERROR_LABELS, Claim, make_report, make_table, mutate
from .stats import wilson

__all__ = [
    "CONFIRMED", "NOT_CONFIRMED", "UNITS", "UNTRACEABLE", "STATUSES",
    "check_v0", "check_v1", "check_v2", "recompute",
    "ERROR_TYPES", "ERROR_LABELS", "Claim", "make_report", "make_table", "mutate",
    "wilson",
]
