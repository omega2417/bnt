"""Три пов'язані записи: дії посадових осіб, автоматизовані операції, зміни системи.

Кожен запис містить хеш попереднього. Зміну, вилучення чи перестановку видно
одразу. Обрізання кінця або повне переписування журналу адміністратором видно
лише тоді, коли контрольний хеш (anchor) зберігає незалежна установа.
"""

from .engine import digest

KINDS = ("official_action", "automated_operation", "system_change")
GENESIS = "0" * 64


class Ledger:
    def __init__(self):
        self.entries = []

    def append(self, kind, **data):
        if kind not in KINDS:
            raise ValueError(f"Невідомий вид запису: {kind}")
        body = {"seq": len(self.entries), "kind": kind, "data": data, "prev": self.anchor()}
        self.entries.append({**body, "hash": digest(body)})
        return body["seq"]

    def anchor(self):
        return self.entries[-1]["hash"] if self.entries else GENESIS

    def verify(self, anchor=None):
        prev = GENESIS
        for i, e in enumerate(self.entries):
            body = {k: v for k, v in e.items() if k != "hash"}
            if e["seq"] != i or e["prev"] != prev or digest(body) != e["hash"]:
                return False
            prev = e["hash"]
        return anchor is None or prev == anchor

    def find(self, kind, **match):
        return [e["data"] for e in self.entries if e["kind"] == kind
                and all(e["data"].get(k) == v for k, v in match.items())]


def trace(ledger, person_id):
    """Шлях від спірного запису до версії правила і тих, хто її дозволив."""
    ops = ledger.find("automated_operation", person_id=person_id)
    if not ops:
        return {"operation": None, "version": None, "change": None}
    changes = ledger.find("system_change", version=ops[-1].get("version"))
    return {"operation": ops[-1], "version": ops[-1].get("version"),
            "change": changes[-1] if changes else None}


def affected(ledger, version):
    """Усі особи, статус яких змінила певна версія правила."""
    return sorted({o["person_id"] for o in ledger.find("automated_operation", version=version)
                   if o["outcome"] == "register"})
