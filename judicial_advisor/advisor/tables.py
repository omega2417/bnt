"""Validation results as English tables: {name: (header, rows)}. Standard library only."""

import csv
from pathlib import Path

from .engine import CRITERIA, assess, load
from .validation import case_input

EN = load("en")


def short(cid):
    return EN["criteria"][cid][0]


def case_statuses():
    """{case id: {criterion id: status}} for the nine coded cases."""
    return {c["id"]: {f["id"]: f["status"] for f in assess(case_input(c))["findings"]}
            for c in load("cases")}


def practice():
    p = load("practice")
    return ([EN["practice_columns"][c["id"]] for c in p["columns"]],
            EN["practice_rows"], [r["cells"] for r in p["rows"]])


def assessment(result):
    return (["Criterion", "Question", "Status", "Severity"],
            [[f["id"], EN["criteria"][f["id"]][1], EN["status"][f["status"]], f["severity"]]
             for f in result["findings"]])


def build(v):
    yes = {True: "yes", False: "no", None: "n/a"}
    signal = {c["id"]: assess(case_input(c))["signal"] for c in load("cases")}
    ex, statuses = v["experiment"], case_statuses()
    cols, rows, cells = practice()
    keys = ("version", "approver", "exception")
    names = ["Rule version identified", "Approver found", "Exception recognized"]
    grounds = [(c["id"], g) for c in v["cases"] for g in c["grounds"]]
    return {
        "01_case_validation": (
            ["Case", "Outcome", "Note", "Advisor signal", "Grounds raised", "Grounds total", "Consistent"],
            [[EN["cases"][c["id"]][0], EN["outcome"][c["outcome"]], EN["cases"][c["id"]][1],
              EN["signal"][signal[c["id"]]], len(c["raised"]), len(c["grounds"]),
              yes[c["consistent"]]] for c in v["cases"]]),
        "02_case_criteria": (
            ["Criterion", "Name"] + list(statuses),
            [[k, short(k)] + [EN["status"][s[k]] for s in statuses.values()]
             for k in CRITERIA if k != "E1"]),
        "03_ground_coverage": (
            ["Criterion", "Name", "Cases relying on it", "Covered by the manuscript framework"],
            sorted(([k, short(k), n := sum(g["criterion"] == k for _, g in grounds),
                     yes[CRITERIA[k]["origin"] == "manuscript"]]
                    for k in dict.fromkeys(g["criterion"] for _, g in grounds)),
                   key=lambda r: (-r[2], r[0]))),
        "04_conformity_test": (
            ["Scenario set", "Broken versions caught", "Broken versions total", "Missed"],
            [[EN["scenario_sets"][n], m["caught"], m["total"],
              "; ".join(EN["mutants"][x] for x in m["missed"]) or "none"]
             for n, m in v["mutation"].items()]),
        "05_linked_records": (
            ["Records available"] + names,
            [[EN["configs"][n]] + [round(r[k], 3) for k in keys] for n, r in ex["configs"].items()]),
        "06_record_loss": (
            ["Share of records lost"] + names,
            [[lv] + [round(r[k], 3) for k in keys] for lv, r in v["loss"].items()]),
        "07_rule_versions": (
            ["Rule version", "Excluded persons processed", "Wrongly registered"],
            [["1.0, no legal filter", ex["exposed"]["1.0"], ex["wrong"]["1.0"]],
             ["2.0, with legal filter", ex["exposed"]["2.0"], ex["wrong"]["2.0"]]]),
        "08_log_tampering": (
            ["Interference", "Attempts", "Detected without external hash", "Detected with external hash"],
            [[EN["tamper"][n], t, a, b] for n, (a, b, t) in v["tamper"].items()]),
        "09_international_comparison": (
            ["Requirement"] + cols,
            [[r] + [EN["practice_legend"][c] for c in line] for r, line in zip(rows, cells)]),
    }


def write(v, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, (header, rows) in build(v).items():
        with open(folder / f"{name}.csv", "w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows([header, *rows])
