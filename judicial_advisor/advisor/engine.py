"""Ядро радника: прозорі правила без навчання і без прогнозу результату справи.

Відповідь без джерела завжди стає прогалиною в доказах. Так радник не повторює
помилку, описану в рукописі: відсутність даних не є доказом юридичного факту.
"""

import hashlib
import json
from pathlib import Path

from . import __version__

DATA = Path(__file__).parent / "data"
VALUES = ("yes", "no", "partial", "disputed", "unknown")
STATUS_UK = {
    "ok": "ознак дефекту немає",
    "defect": "ознака дефекту",
    "warning": "виконано частково",
    "conflict": "сторони сперечаються, оцінює суд",
    "gap": "бракує доказів",
}
SIGNAL_UK = {
    "critical_defects": "Є ознаки критичних дефектів",
    "defects": "Є ознаки дефектів, критичних не виявлено",
    "evidence_gaps": "Дефектів не виявлено, але доказів недостатньо",
    "no_issues": "За наданими доказами ознак дефектів не виявлено",
}
BOUNDARY = (
    "Радник не оцінює достовірність доказів, не пропонує задовольнити чи відхилити "
    "позов і не прогнозує рішення. Він показує, які питання перевірено, які ні та "
    "чого бракує. Оцінка доказів і рішення належать виключно судді."
)


class InputError(ValueError):
    """Некоректні вхідні дані."""


def load(name):
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


CATALOGUE = load("criteria")
CRITERIA = {c["id"]: c for c in CATALOGUE["criteria"]}


def digest(obj):
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def normalise(facts):
    """Перевіряє факти; невідомі ключі та значення відхиляє, а не ігнорує."""
    if not isinstance(facts, dict):
        raise InputError("facts має бути об'єктом")
    extra = set(facts) - set(CRITERIA)
    if extra:
        raise InputError(f"Невідомі критерії: {', '.join(sorted(extra))}")
    clean = {}
    for cid in CRITERIA:
        item = facts.get(cid) or {}
        if not isinstance(item, dict):
            raise InputError(f"{cid}: очікується об'єкт з value і source")
        value, source = item.get("value", "unknown"), item.get("source") or ""
        if value not in VALUES:
            raise InputError(f"{cid}: недопустиме значення {value!r}")
        if not isinstance(source, str):
            raise InputError(f"{cid}: source має бути рядком")
        clean[cid] = {"value": value, "source": source.strip()}
    return clean


def _finding(criterion, fact, legal_effect):
    value, source = fact["value"], fact["source"]
    if value == "unknown":
        status, why = "gap", "Відповіді немає."
    elif not source:
        status, why = "gap", f"Заявлено «{value}», але джерело не вказано."
    else:
        status = {"yes": "ok", "no": "defect", "partial": "warning",
                  "disputed": "conflict"}[value]
        why = f"Джерело: {source}"
    severity = criterion["severity"]
    # Інтенсивність контролю залежить від правового ефекту (рукопис, розділ 4).
    if severity == "critical" and not legal_effect:
        severity = "significant"
    return {"id": criterion["id"], "area": criterion["area"], "status": status,
            "severity": severity, "question": criterion["question"], "why": why,
            "evidence_needed": criterion["evidence"] if status != "ok" else None}


def _derived(state, severity):
    """Висновки, що випливають лише з поєднання відповідей."""
    out = []

    def bad(cid):
        return state[cid] == "defect"

    if bad("R1") and bad("R2"):
        out.append(("K1", severity, ["R1", "R2"],
                    "Особу не повідомили і логіку не пояснили: формальне право на "
                    "оскарження може бути недієвим."))
    if bad("D1") and bad("S1"):
        out.append(("K2", severity, ["D1", "S1"],
                    "Прогалину в даних прирівняно до юридичного факту, а винятків "
                    "немає: помилка повторюється для всіх осіб у такій ситуації."))
    if state["S3"] != "ok" and state["T2"] != "ok":
        out.append(("K3", "significant", ["S3", "T2"],
                    "За наданими матеріалами не можна надійно встановити, яка версія правила "
                    "діяла і коли, а отже й коло осіб, яких вона стосувалася."))
    return [{"id": i, "severity": s, "based_on": b, "text": t} for i, s, b, t in out]


def assess(case):
    """Повертає структурований висновок. Однакові дані дають однаковий результат."""
    if not isinstance(case, dict):
        raise InputError("Справа має бути об'єктом")
    facts = normalise(case.get("facts", {}))
    e1 = facts["E1"]
    # Лише підтверджене джерелом «ні» дозволяє спрощений контроль.
    legal_effect = not (e1["value"] == "no" and e1["source"])
    findings = [_finding(c, facts[cid], legal_effect)
                for cid, c in CRITERIA.items() if cid != "E1"]
    state = {f["id"]: f["status"] for f in findings}
    derived = _derived(state, "critical" if legal_effect else "significant")

    defects = [f for f in findings if f["status"] == "defect"]
    confirmed = [d for d in derived if all(state[b] == "defect" for b in d["based_on"])]
    open_items = [f for f in findings if f["status"] in ("gap", "warning", "conflict")]
    if any(x["severity"] == "critical" for x in defects + confirmed):
        signal = "critical_defects"
    elif defects:
        signal = "defects"
    elif open_items or not (e1["value"] in ("yes", "no") and e1["source"]):
        signal = "evidence_gaps"
    else:
        signal = "no_issues"

    questions = sorted(open_items, key=lambda f: (f["severity"] != "critical", f["area"]))
    return {
        "title": str(case.get("title", "")),
        "signal": signal, "signal_text": SIGNAL_UK[signal],
        "threshold": {"full_control": legal_effect,
                      "confirmed": bool(e1["source"]) and e1["value"] in ("yes", "no")},
        "findings": findings, "derived": derived,
        "next_questions": [{"id": f["id"], "question": f["question"],
                            "evidence_needed": f["evidence_needed"]} for f in questions],
        "boundary": BOUNDARY,
        "trace": {"engine_version": __version__, "criteria_sha256": digest(CATALOGUE),
                  "input_sha256": digest(facts)},
    }
