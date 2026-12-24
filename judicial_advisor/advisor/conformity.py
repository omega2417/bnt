"""Паспорт алгоритму і тест відповідності, що блокує випуск правила.

Модель ілюструє проєкт з рукопису. Вона не відтворює код чи налаштування
реального реєстру: ці матеріали авторам рукопису не були доступні.
"""

REGISTER, SKIP, HUMAN = "register", "no_change", "human_review"

# archive: результат перевірки, чи особу раніше виключали з обліку
#   confirmed_none - джерело прямо підтвердило, що виключення не було
#   excluded       - виключення підтверджено
#   conflict       - джерела суперечать одне одному
#   not_checked    - даних немає
ARCHIVE = ("confirmed_none", "excluded", "conflict", "not_checked")


def rule_v1(p):
    """Дефектне правило: відсутність запису вважається підставою для взяття на облік."""
    return REGISTER if 25 <= p["age"] <= 60 and not p["in_register"] else SKIP


def rule_v2(p):
    """Правило з правовим фільтром: прогалина в даних веде до людини."""
    if p["in_register"] or not 25 <= p["age"] <= 60 or p["archive"] == "excluded":
        return SKIP
    return REGISTER if p["archive"] == "confirmed_none" else HUMAN


def _s(kind, name, age, in_register, archive, expected):
    return {"kind": kind, "name": name, "expected": expected,
            "person": {"age": age, "in_register": in_register, "archive": archive}}


SCENARIOS = [
    _s("typical", "Немає запису, виключення не було", 40, False, "confirmed_none", REGISTER),
    _s("typical", "Уже перебуває на обліку", 40, True, "confirmed_none", SKIP),
    _s("typical", "Поза віковими межами", 70, False, "confirmed_none", SKIP),
    _s("boundary", "24 роки", 24, False, "confirmed_none", SKIP),
    _s("boundary", "25 років", 25, False, "confirmed_none", REGISTER),
    _s("boundary", "60 років", 60, False, "confirmed_none", REGISTER),
    _s("boundary", "61 рік", 61, False, "confirmed_none", SKIP),
    _s("exceptional", "Виключений, запису немає", 40, False, "excluded", SKIP),
    _s("exceptional", "Джерела суперечать одне одному", 40, False, "conflict", HUMAN),
    _s("exceptional", "Архів не перевіряли", 40, False, "not_checked", HUMAN),
]

RECORD_FIELDS = ("legal_basis", "purpose", "responsible_body", "conditions", "exceptions",
                 "sources_priority", "human_review", "version", "approved_by", "author")


def check_record(record):
    """Повертає перелік порожніх полів паспорта алгоритму."""
    return [f for f in RECORD_FIELDS if not record.get(f)]


def run_tests(rule, scenarios=SCENARIOS):
    return [{**s, "actual": rule(s["person"])} for s in scenarios
            if rule(s["person"]) != s["expected"]]


def release_gate(record, rule):
    """Випуск можливий лише з повним паспортом, розділеними ролями і чистим тестом."""
    reasons = [f"Порожнє поле паспорта: {f}" for f in check_record(record)]
    if record.get("author") and record.get("author") == record.get("approved_by"):
        reasons.append("Автор правила сам дозволяє його випуск")
    reasons += [f"Сценарій «{x['name']}»: очікували {x['expected']}, отримали {x['actual']}"
                for x in run_tests(rule)]
    return {"released": not reasons, "reasons": reasons}


def _mutant(low=25, high=60, check_register=True, excluded=SKIP, conflict=HUMAN,
            not_checked=HUMAN, clean=REGISTER):
    outcome = {"excluded": excluded, "conflict": conflict,
               "not_checked": not_checked, "confirmed_none": clean}

    def rule(p):
        if (check_register and p["in_register"]) or not low <= p["age"] <= high:
            return SKIP
        return outcome[p["archive"]]
    return rule


# Навмисно зіпсовані версії правила для оцінки сили самого тесту.
MUTANTS = {
    "Без правового фільтра (як у справі)": rule_v1,
    "Виключених беруть на облік": _mutant(excluded=REGISTER),
    "Виключених передають людині замість припинення": _mutant(excluded=HUMAN),
    "Суперечливі дані = взяти на облік": _mutant(conflict=REGISTER),
    "Суперечливі дані = мовчки пропустити": _mutant(conflict=SKIP),
    "Неперевірений архів = взяти на облік": _mutant(not_checked=REGISTER),
    "Неперевірений архів = мовчки пропустити": _mutant(not_checked=SKIP),
    "Нижня межа віку 24": _mutant(low=24),
    "Нижня межа віку 26": _mutant(low=26),
    "Верхня межа віку 59": _mutant(high=59),
    "Верхня межа віку 61": _mutant(high=61),
    "Не перевіряє наявний запис": _mutant(check_register=False),
    "Нікого не бере автоматично": _mutant(clean=HUMAN),
}


def mutation_score(scenarios=SCENARIOS):
    caught = {name: bool(run_tests(rule, scenarios)) for name, rule in MUTANTS.items()}
    return {"caught": sum(caught.values()), "total": len(caught),
            "missed": [n for n, ok in caught.items() if not ok]}
