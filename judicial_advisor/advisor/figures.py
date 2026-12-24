"""Figures in English. Needs matplotlib; the advisor itself does not."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle

from .engine import CRITERIA
from .tables import EN, case_statuses, practice, short

INK, MUTED, GRID, PAPER = "#191919", "#666666", "#e4e4e4", "#ffffff"
BLUE, ORANGE = "#257de0", "#f47230"
STATUS = {"defect": ("#dc3c3d", "×", "white"), "warning": ("#fbb315", "~", INK),
          "ok": ("#0aac23", "✓", INK), "gap": ("#efefef", "", INK)}
# Ordered by strength; "not established" is a missing finding, so it is grey.
PRACTICE = {"full": ("#1757ac", "Yes", "white"), "part": ("#84b9f3", "Partly", INK),
            "none": ("#ffffff", "No", INK), "na": ("#efefef", "?", MUTED)}
CASE = {"UA": "Ukraine", "AU": "Australia\nRobodebt", "NL": "Netherl.\nSyRI", "UK": "UK\nBridges",
        "IT": "Italy\n8472/2019", "US": "US\nLoomis", "FR": "France\n2018-765",
        "EU1": "EU\nSCHUFA", "EU2": "EU\nD&B"}
STYLE = {"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
         "axes.labelcolor": MUTED, "axes.edgecolor": GRID, "xtick.color": MUTED,
         "ytick.color": INK, "figure.facecolor": PAPER, "axes.facecolor": PAPER,
         "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
         "svg.hashsalt": "advisor"}


def _frame(size, title, subtitle, cols=1, top=0.82):
    fig, axes = plt.subplots(1, cols, figsize=size, sharey=cols > 1, squeeze=False)
    h = size[1]
    fig.text(0.02, 1 - 0.16 / h, title, fontsize=13, fontweight="bold", va="top")
    fig.text(0.02, 1 - 0.50 / h, subtitle, fontsize=9.5, color=MUTED, va="top")
    fig.subplots_adjust(top=top)
    return fig, axes[0]


def _bars(ax, labels, values, text, limit, color=BLUE):
    ax.barh(range(len(labels)), values, height=0.5, color=color)
    for i, v in enumerate(values):
        ax.text(v + limit * 0.015, i, text(v), va="center", fontsize=9.5)
    ax.set_yticks(range(len(labels)), labels)
    ax.set_xlim(0, limit)
    ax.tick_params(length=0)
    ax.spines["bottom"].set_visible(False)
    ax.set_xticks([])


def _grid(ax, rows, cols, cell):
    for y in range(len(rows)):
        for x in range(len(cols)):
            color, mark, ink = cell(y, x)
            edge = "#b8b8b8" if color == PAPER else PAPER
            ax.add_patch(Rectangle((x + .03, y + .05), .94, .9, facecolor=color, edgecolor=edge, lw=.8))
            ax.text(x + .5, y + .5, mark, ha="center", va="center", color=ink, fontsize=9)
    ax.set_xlim(0, len(cols))
    ax.set_ylim(len(rows), 0)
    ax.set_yticks([i + .5 for i in range(len(rows))], rows)
    ax.set_xticks([i + .5 for i in range(len(cols))], cols)
    ax.xaxis.tick_top()
    ax.tick_params(length=0, colors=INK)
    for s in ax.spines.values():
        s.set_visible(False)


def fig_cases(v):
    data = case_statuses()
    ids = [k for k in CRITERIA if k != "E1"]
    fig, (ax,) = _frame((9.4, 8.2), "What the advisor finds in nine cases",
                        "Status of each criterion. Blank cells are evidence gaps, not findings. Cases coded by the developer.",
                        top=0.84)
    _grid(ax, [f"{k}  {short(k)}" for k in ids], [CASE[c] for c in data],
          lambda y, x: STATUS[list(data.values())[x][ids[y]]])
    fig.legend(handles=[Patch(facecolor=STATUS[s][0], label=f"{STATUS[s][1]} {EN['status'][s]}".strip())
                        for s in STATUS], loc="lower center", ncol=4, frameon=False, fontsize=9)
    fig.subplots_adjust(left=0.31, right=0.98, bottom=0.07)
    return fig


def fig_coverage(v):
    count = {}
    for c in v["cases"]:
        for g in c["grounds"]:
            count[g["criterion"]] = count.get(g["criterion"], 0) + 1
    ids = sorted(count, key=lambda k: (count[k], k))
    cov = v["coverage"]
    fig, (ax,) = _frame((8.6, 5.4),
                        f"The manuscript framework covers {cov['base']} of {cov['total']} grounds",
                        "Number of cases in which a court or commission relied on each ground")
    _bars(ax, [f"{k}  {short(k)}" for k in ids], [count[k] for k in ids], str,
          max(count.values()) * 1.1,
          [BLUE if CRITERIA[k]["origin"] == "manuscript" else ORANGE for k in ids])
    ax.legend(handles=[Patch(color=BLUE, label="Named in the manuscript"),
                       Patch(color=ORANGE, label="Added by the advisor")],
              loc="lower right", frameon=False, fontsize=9)
    fig.subplots_adjust(left=0.34, right=0.97, bottom=0.04)
    return fig


def fig_conformity(v):
    m = v["mutation"]
    total = next(iter(m.values()))["total"]
    fig, (ax,) = _frame((8.6, 2.6), "Only exceptional scenarios expose the missing legal filter",
                        f"Deliberately broken rule versions caught by the conformity test, out of {total}", top=0.7)
    names = list(m)[::-1]
    _bars(ax, [EN["scenario_sets"][n] for n in names], [m[n]["caught"] for n in names], str, total * 1.08)
    fig.subplots_adjust(left=0.28, right=0.97, bottom=0.05)
    return fig


def fig_records(v):
    cfg = v["experiment"]["configs"]
    names = list(cfg)[::-1]
    fig, axes = _frame((10, 3.7), "The approver is found only when the records are linked",
                       f"Simulation, {v['experiment']['contested']} contested entries, programmed reviewer. "
                       "Share of entries for which each fact is recovered", cols=3, top=0.7)
    for ax, (key, title) in zip(axes, (("version", "Rule version"), ("approver", "Approver"),
                                       ("exception", "Exception"))):
        _bars(ax, [EN["configs"][n] for n in names], [cfg[n][key] for n in names],
              lambda x: f"{x:.0%}", 1.2)
        ax.set_title(title, fontsize=10, loc="left", color=INK)
    fig.subplots_adjust(left=0.23, right=0.99, bottom=0.04, wspace=0.08)
    return fig


def fig_loss(v):
    x = [float(k) for k in v["loss"]]
    fig, (ax,) = _frame((8.6, 4.2), "Losing records cuts the path to the approver fastest",
                        "Simulation. Share of contested entries for which the fact is recovered, all three record types kept", top=0.8)
    for key, color, name in (("exception", ORANGE, "Exception recognized"),
                             ("approver", BLUE, "Version and approver found")):
        y = [r[key] for r in v["loss"].values()]
        ax.plot(x, y, color=color, lw=2, marker="o", ms=8, mec=PAPER, mew=1.5, clip_on=False)
        ax.text(x[-1] + .012, y[-1], f"{name}\n{y[-1]:.0%}", va="center", fontsize=9.5)
    ax.set_xlim(0, 0.5)
    ax.set_ylim(0, 1)
    ax.set_xticks(x, [f"{i:.0%}" for i in x])
    ax.set_yticks([0, .25, .5, .75, 1], ["0%", "25%", "50%", "75%", "100%"])
    ax.set_xlabel("Share of operation and official-action records lost")
    ax.grid(axis="y", color=GRID, lw=.8)
    ax.tick_params(length=0, colors=MUTED, pad=8)
    ax.spines["left"].set_visible(False)
    fig.subplots_adjust(left=0.08, right=0.74, bottom=0.14)
    return fig


def fig_practice(v):
    cols, rows, cells = practice()
    fig, (ax,) = _frame((11, 6.4), "The advisor against international practice",
                        "Developer's summary, to be checked by a lawyer. '?' means no confirmation was found, not that the requirement is absent.",
                        top=0.8)
    _grid(ax, rows, [c.replace(" ", "\n", 1) for c in cols], lambda y, x: PRACTICE[cells[y][x]])
    fig.legend(handles=[Patch(facecolor=PRACTICE[k][0], edgecolor="#b8b8b8",
                              label=f"{PRACTICE[k][1]}: {n.lower()}" if k in ("none", "na") else n)
                        for k, n in EN["practice_legend"].items()],
               loc="lower center", ncol=4, frameon=False, fontsize=9)
    fig.subplots_adjust(left=0.34, right=0.98, bottom=0.08)
    return fig


FIGURES = {"fig1_case_findings": fig_cases, "fig2_ground_coverage": fig_coverage,
           "fig3_conformity_test": fig_conformity, "fig4_linked_records": fig_records,
           "fig5_record_loss": fig_loss, "fig6_international_comparison": fig_practice}


def draw(name, v):
    with plt.rc_context(STYLE):
        return FIGURES[name](v)


def write(v, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name in FIGURES:
        with plt.rc_context(STYLE):
            fig = FIGURES[name](v)
            fig.savefig(folder / f"{name}.png", dpi=200, metadata={"Software": None})
            fig.savefig(folder / f"{name}.svg", metadata={"Date": None})
        plt.close(fig)
