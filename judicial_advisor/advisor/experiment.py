"""Синтетичний варіант експерименту, запропонованого в кінці рукопису.

Перевіряльнику дають спірні записи з пов'язаними записами і без них та
вимірюють, чи встановлено версію правила, чи розпізнано виняток, чи правильний
результат. Перевіряльник тут є програмною процедурою, а не людиною, а всі
частки в PARAMS є припущеннями. Тому результат показує, що дозволяють зробити
дані, а не те, як працюватимуть реальні посадові особи чи судді.
"""

import random

from .conformity import REGISTER, rule_v1, rule_v2
from .ledger import Ledger, affected

PARAMS = {"population": 4000, "seed": 20261224, "p_excluded": 0.25,
          "p_archive_found": 0.6, "p_archive_conflict": 0.15, "p_paper": 0.7,
          "p_v1_period": 0.5}
CONFIGS = {
    "Без записів": (),
    "Лише дії посадових осіб": ("official_action",),
    "Лише автоматизовані операції": ("automated_operation",),
    "Лише зміни системи": ("system_change",),
    "Усі три записи": ("official_action", "automated_operation", "system_change"),
}


def simulate(params=PARAMS):
    rng = random.Random(params["seed"])
    ledger, people = Ledger(), {}
    for version, author in (("1.0", "автор-1"), ("2.0", "автор-2")):
        ledger.append("system_change", version=version, author=author,
                      approved_by=f"дозвіл-{version}", legal_basis="норма (умовна)")
    for pid in range(params["population"]):
        excluded = rng.random() < params["p_excluded"]
        archive = "confirmed_none"
        if excluded:
            r = rng.random()
            found = params["p_archive_found"]
            archive = ("excluded" if r < found else "conflict"
                       if r < found + params["p_archive_conflict"] else "not_checked")
        person = {"age": rng.randint(25, 60), "in_register": False, "archive": archive}
        version = "1.0" if rng.random() < params["p_v1_period"] else "2.0"
        outcome = (rule_v1 if version == "1.0" else rule_v2)(person)
        people[pid] = {"excluded": excluded, "paper": excluded and rng.random() < params["p_paper"],
                       "version": version, "outcome": outcome}
        if excluded and archive != "not_checked":
            ledger.append("official_action", person_id=pid, action="exclusion_entered")
        ledger.append("automated_operation", person_id=pid, version=version,
                      archive=archive, outcome=outcome)
    return ledger, people


def review(pid, person, index, kinds, lost):
    """Що може встановити перевіряльник, маючи лише дозволені види записів."""
    def get(kind, key):
        return None if kind not in kinds or (kind, key) in lost else index.get((kind, key))
    op = get("automated_operation", pid)
    version = op["version"] if op else None
    change = get("system_change", version) if version else None
    exception = (person["paper"] or get("official_action", pid) is not None
                 or bool(op and op["archive"] in ("excluded", "conflict")))
    return {"version": version == person["version"], "approver": change is not None,
            "exception": exception}


def run(params=PARAMS, loss=0.0, configs=CONFIGS):
    ledger, people = simulate(params)
    index = {(e["kind"], e["data"].get("person_id", e["data"].get("version"))): e["data"]
             for e in ledger.entries}
    rng = random.Random(params["seed"] + 1)
    lost = {k for k in index if k[0] != "system_change" and rng.random() < loss}
    # Спірні записи: виключених осіб помилково взято на облік.
    contested = [p for p, x in people.items() if x["excluded"] and x["outcome"] == REGISTER]
    rows = {}
    for name, kinds in configs.items():
        res = [review(p, people[p], index, kinds, lost) for p in contested]
        rows[name] = {k: sum(r[k] for r in res) / len(res)
                      for k in ("version", "approver", "exception")}
    wrong = {v: sum(x["excluded"] and x["outcome"] == REGISTER and x["version"] == v
                    for x in people.values()) for v in ("1.0", "2.0")}
    exposed = {v: sum(x["excluded"] and x["version"] == v for x in people.values())
               for v in ("1.0", "2.0")}
    human = sum(x["outcome"] == "human_review" for x in people.values() if x["version"] == "2.0")
    return {"contested": len(contested), "configs": rows, "wrong": wrong, "exposed": exposed,
            "human_review_v2": human,
            "total_v2": sum(x["version"] == "2.0" for x in people.values()),
            "reach_v1": len(affected(ledger, "1.0"))}


def loss_sensitivity(levels=(0.0, 0.1, 0.25, 0.5)):
    full = {"Усі три записи": CONFIGS["Усі три записи"]}
    return {lv: run(loss=lv, configs=full)["configs"]["Усі три записи"] for lv in levels}
