"""Валідація радника і формування звіту."""

import random
from collections import Counter

from . import conformity, experiment
from .engine import CRITERIA, VALUES, assess, load
from .ledger import Ledger


def case_input(case):
    return {"title": case["title"],
            "facts": {k: {"value": v, "source": s} for k, (v, s) in case["facts"].items()}}


def retrospective():
    rows = []
    for case in load("cases"):
        result = assess(case_input(case))
        raised = {f["id"] for f in result["findings"] if f["status"] in ("defect", "warning")}
        critical = result["signal"] == "critical_defects"
        any_defect = result["signal"] in ("critical_defects", "defects")
        adverse = {"adverse": True, "upheld": False}.get(case["outcome"])
        rows.append({
            "id": case["id"], "title": case["title"], "outcome": case["outcome"],
            "note": case["outcome_note"], "source": case["source"], "signal": result["signal_text"],
            "raised": [g for g in case["grounds"] if g["criterion"] in raised],
            "grounds": case["grounds"],
            "consistent": None if adverse is None else critical == adverse,
            "baseline_consistent": None if adverse is None else any_defect == adverse,
            "gaps": sum(f["status"] == "gap" for f in result["findings"]),
        })
    return rows


def coverage():
    """Яку частку підстав, на які спиралися суди, охоплюють шість сфер рукопису."""
    grounds = [(c["id"], g) for c in load("cases") for g in c["grounds"]]
    foreign = [(c, g) for c, g in grounds if c != "UA"]
    missing = Counter(CRITERIA[g["criterion"]]["id"] for _, g in grounds if g["base"] is None)
    return {"total": len(grounds), "base": sum(g["base"] is not None for _, g in grounds),
            "foreign_total": len(foreign),
            "foreign_base": sum(g["base"] is not None for _, g in foreign),
            "missing": dict(missing)}


def table1_check():
    """Порівняння з таблицею 1: у сферах 2 і 5 суд висновку не робив."""
    ua = next(c for c in load("cases") if c["id"] == "UA")
    findings = assess(case_input(ua))["findings"]
    got = {a: any(f["status"] == "defect" for f in findings if f["area"] == a) for a in range(1, 7)}
    expected = {1: True, 2: False, 3: True, 4: True, 5: False, 6: True}
    return {"got": got, "expected": expected, "match": got == expected}


def properties(n=5000, seed=7):
    """Випадкова перевірка властивостей, які мають виконуватися завжди."""
    rng = random.Random(seed)
    rank = {"no_issues": 0, "evidence_gaps": 0, "defects": 1, "critical_defects": 2}
    failures = Counter()
    ids = [i for i in CRITERIA if i != "E1"]
    for _ in range(n):
        facts = {i: {"value": rng.choice(VALUES), "source": rng.choice(["", "арк. 1"])}
                 for i in CRITERIA}
        base = assess({"facts": facts})
        if assess({"facts": facts}) != base:
            failures["відтворюваність"] += 1
        # Усунення дефекту не може погіршити сигнал.
        cid = rng.choice(ids)
        better = assess({"facts": {**facts, cid: {"value": "yes", "source": "арк. 2"}}})
        if rank[better["signal"]] > rank[base["signal"]]:
            failures["монотонність"] += 1
        # Без джерел не може бути жодного дефекту.
        bare = assess({"facts": {k: {"value": v["value"], "source": ""} for k, v in facts.items()}})
        if any(f["status"] != "gap" for f in bare["findings"]):
            failures["дефект без джерела"] += 1
    return {"runs": n, "failures": dict(failures)}


def tamper(size=60):
    """Чи помічає журнал різні способи втручання."""
    def fresh():
        led = Ledger()
        for i in range(size):
            led.append("automated_operation", person_id=i, version="1.0", outcome="register")
        return led
    anchor = fresh().anchor()
    counts = {}

    def attack(name, change, positions):
        plain = anchored = 0
        for i in positions:
            led = fresh()
            change(led, i)
            plain += not led.verify()
            anchored += not led.verify(anchor)
        counts[name] = (plain, anchored, len(positions))

    def edit(led, i):
        led.entries[i]["data"]["outcome"] = "no_change"

    def rewrite(led, i):
        edit(led, i)
        old, led.entries = led.entries, []
        for e in old:
            led.append(e["kind"], **e["data"])

    attack("Зміна запису", edit, range(size))
    attack("Вилучення із середини", lambda led, i: led.entries.pop(i), range(size - 1))
    attack("Обрізання кінця", lambda led, i: led.entries.pop(), range(1))
    attack("Повне переписування адміністратором", rewrite, range(size))
    return counts


def kappa(a, b):
    """Каппа Коена для двох незалежних кодувальників (словники критерій -> значення)."""
    keys = sorted(set(a) & set(b))
    if not keys:
        raise ValueError("Немає спільних відповідей")
    observed = sum(a[k] == b[k] for k in keys) / len(keys)
    ca, cb = Counter(a[k] for k in keys), Counter(b[k] for k in keys)
    chance = sum(ca[v] * cb[v] for v in ca) / len(keys) ** 2
    return 1.0 if chance == 1 else (observed - chance) / (1 - chance)


def run_all():
    typical = [s for s in conformity.SCENARIOS if s["kind"] == "typical"]
    bounds = [s for s in conformity.SCENARIOS if s["kind"] != "exceptional"]
    return {"cases": retrospective(), "coverage": coverage(), "table1": table1_check(),
            "properties": properties(), "tamper": tamper(),
            "mutation": {"Лише типові сценарії": conformity.mutation_score(typical),
                         "Типові і граничні": conformity.mutation_score(bounds),
                         "Усі, разом із винятковими": conformity.mutation_score()},
            "experiment": experiment.run(), "loss": experiment.loss_sensitivity()}
