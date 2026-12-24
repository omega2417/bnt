"""Builds and executes notebooks/demo.ipynb. Needs requirements-demo.txt."""

from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

ROOT = Path(__file__).resolve().parents[1]
CELLS = [
("md", """# Advisor for judicial review of automated decisions

This notebook demonstrates a research prototype that checks whether every relevant question has been asked about a digital rule that automatically changed a person's legal status. It implements the framework of a manuscript on Ukrainian public registers: six areas of oversight, three linked records, an algorithm record and a conformity test.

The advisor **does not suggest an outcome**, does not weigh evidence and contains no AI. An answer without a cited source is an evidence gap, not a fact.

**Read the results with these limits in mind**

- The developer coded the cases knowing their outcomes, so agreement with them shows internal consistency, not predictive accuracy.
- The linked-records experiment is a simulation with assumed parameters and a programmed reviewer.
- Most international sources were checked only through search excerpts.
- No judges have tested the tool.

To run the notebook: `pip install -r requirements-demo.txt`, then `jupyter lab notebooks/demo.ipynb`."""),
("code", """import sys
from pathlib import Path

ROOT = next(p for p in (Path.cwd(), *Path.cwd().parents) if (p / "advisor").is_dir())
sys.path.insert(0, str(ROOT))

import matplotlib.pyplot as plt
import pandas as pd
from IPython.display import display

from advisor import conformity, figures, tables, validation
from advisor.engine import assess, load
from advisor.ledger import Ledger, affected, trace

EN = load("en")
pd.set_option("display.max_colwidth", None)


def show(table):
    header, rows = table
    display(pd.DataFrame(rows, columns=header).style.hide(axis="index")
            .format(precision=3).set_properties(**{"text-align": "left"})
            .set_table_styles([{"selector": "th", "props": "text-align: left"}]))


def plot(name):
    display(figures.draw(name, results))
    plt.close("all")


results = validation.run_all()
results_tables = tables.build(results)
print("Validation finished:", len(results_tables), "tables")"""),
("md", """## 1. Assess one case

Each criterion takes a value (`yes`, `no`, `partial`, `disputed`, `unknown`) and a source. Below is the Ukrainian case on automatic military registration, coded from the manuscript."""),
("code", """case = validation.case_input(next(c for c in load("cases") if c["id"] == "UA"))
result = assess(case)
print("Signal:", EN["signal"][result["signal"]])
for d in result["derived"]:
    print(f"- {d['id']} (from {', '.join(d['based_on'])}): {EN['derived'][d['id']]}")
show(tables.assessment(result))"""),
("md", """### An unsourced claim is not a finding

The same answers without sources produce no defects at all. This mirrors the point of the case: a gap in the data does not prove a legal fact."""),
("code", """unsourced = {"facts": {k: {"value": f["value"], "source": ""} for k, f in case["facts"].items()}}
print("With sources:   ", EN["signal"][result["signal"]])
print("Without sources:", EN["signal"][assess(unsourced)["signal"]])"""),
("md", """### Try your own case

Change the values and rerun the cell."""),
("code", """my_case = {"title": "Hypothetical benefit rule", "facts": {
    "E1": {"value": "yes", "source": "file, p. 3"},
    "S1": {"value": "yes", "source": "algorithm record"},
    "R1": {"value": "no", "source": "file, p. 12"},
    "R2": {"value": "no", "source": "file, p. 14"},
}}
r = assess(my_case)
print("Signal:", EN["signal"][r["signal"]])
for d in r["derived"]:
    print(f"- {d['id']}: {EN['derived'][d['id']]}")
print("Next questions:")
for q in r["next_questions"][:5]:
    print(f"- {q['id']}: {EN['criteria'][q['id']][1]}")"""),
("md", """## 2. Release gate and conformity test

Version 1.0 treats a missing entry as a ground for registration. Version 2.0 adds a legal filter. The age limits 25 and 60, inclusive, are a modelling assumption. The rules illustrate the manuscript's design and do not reconstruct the real register."""),
("code", """rows = []
for s in conformity.SCENARIOS:
    v1, v2 = conformity.rule_v1(s["person"]), conformity.rule_v2(s["person"])
    rows.append([EN["scenarios"][s["name"]], s["kind"], s["expected"], v1, v2,
                 "pass" if v1 == s["expected"] else "FAIL", "pass" if v2 == s["expected"] else "FAIL"])
show((["Scenario", "Kind", "Expected", "v1.0 result", "v2.0 result", "v1.0", "v2.0"], rows))

record = {f: "completed" for f in conformity.RECORD_FIELDS} | {"author": "Team A", "approved_by": "Board B"}
print("v1.0 released:", conformity.release_gate(record, conformity.rule_v1)["released"])
print("v2.0 released:", conformity.release_gate(record, conformity.rule_v2)["released"])
print("v2.0 released if its author also approves it:",
      conformity.release_gate(record | {"approved_by": "Team A"}, conformity.rule_v2)["released"])"""),
("md", "How strong is the test itself? We break the rule on purpose in 13 ways and count how many broken versions the test stops."),
("code", """plot("fig3_conformity_test")
show(results_tables["04_conformity_test"])"""),
("md", """## 3. Linked records

From a disputed entry to the rule version, to the person who approved it, and to everyone else affected."""),
("code", """ledger = Ledger()
ledger.append("system_change", version="1.0", author="Team A", approved_by="Board B", legal_basis="Resolution X, para. 17-1")
for pid in (101, 102, 103):
    ledger.append("automated_operation", person_id=pid, version="1.0", outcome="register")

path = trace(ledger, 102)
print("Rule version:", path["version"])
print("Approved by: ", path["change"]["approved_by"], "| legal basis:", path["change"]["legal_basis"])
print("All persons registered by this version:", affected(ledger, "1.0"))

anchor = ledger.anchor()  # kept by an independent body
print("Log intact:", ledger.verify(anchor))
ledger.entries[2]["data"]["outcome"] = "no_change"  # someone edits the log
print("After an edit:", ledger.verify(anchor))"""),
("md", "An administrator who rewrites the whole log is caught only if an independent body holds the control hash."),
("code", """show(results_tables["08_log_tampering"])"""),
("md", """## 4. Validation on nine cases

The signal is consistent when a critical defect is found where the rule was held unlawful and is absent where it was allowed. The two EU rulings interpret a norm, so consistency does not apply to them."""),
("code", """show(results_tables["01_case_validation"])
plot("fig1_case_findings")"""),
("md", """## 5. Is the manuscript framework complete?

Grounds in orange are not named in the six areas of the manuscript. The advisor adds a criterion for each. These criteria were added after reading the same cases, so their full coverage is not independent confirmation."""),
("code", """plot("fig2_ground_coverage")
show(results_tables["03_ground_coverage"])"""),
("md", """## 6. Simulation: do linked records help a reviewer?

This is a synthetic version of the study proposed at the end of the manuscript. The 100% values follow from complete records in the model. The second figure shows what happens when records are lost."""),
("code", """plot("fig4_linked_records")
plot("fig5_record_loss")
show(results_tables["05_linked_records"])
show(results_tables["06_record_loss"])
show(results_tables["07_rule_versions"])
e = results["experiment"]
print(f"Cost of the legal filter: {e['human_review_v2']} of {e['total_v2']} version 2.0 cases go to a human.")"""),
("md", "Version 2.0 makes no errors here because the model assumes that the archive is right whenever it confirms that a person was never excluded. Real archives may not be."),
("md", """## 7. International comparison

The table is the developer's summary and needs checking by a lawyer. A question mark means that no confirmation was found in the material reviewed. It does not mean that the requirement is absent."""),
("code", """plot("fig6_international_comparison")"""),
("md", "Sources and how far each one was checked:"),
("code", """level = {"manuscript": "As stated in the manuscript", "search": "Search excerpts only, full text not opened",
         "unverified": "Not confirmed in this work"}
src = load("sources")["sources"]
show((["Code", "Verification", "Link"], [[k, level[s["level"]], s["url"] or "n/a"] for k, s in src.items()]))"""),
("md", """## 8. Next step

The main gap is independent validation. `docs/coding_protocol.md` (in Ukrainian) describes blind coding of new cases by two lawyers, followed by a study with judges. The tables above are saved in `reports/tables/` as CSV and the figures in `reports/figures/` as PNG and SVG."""),
]

nb = new_notebook(metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
for i, (kind, text) in enumerate(CELLS):
    cell = (new_markdown_cell if kind == "md" else new_code_cell)(text)
    cell["id"] = f"cell-{i:02d}"
    nb.cells.append(cell)
NotebookClient(nb, timeout=300, record_timing=False,
               resources={"metadata": {"path": str(ROOT / "notebooks")}}).execute()
nbformat.validate(nb)
nbformat.write(nb, ROOT / "notebooks" / "demo.ipynb")
print("notebooks/demo.ipynb")
