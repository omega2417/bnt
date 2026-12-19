"""Draw Figures 1-7 of the manuscript from data/ and results/.

Run after reproduce.py and interface.py. Needs Matplotlib, NumPy and Graphviz `dot`.
Each figure is written as PNG (600 dpi) and SVG to figures/.
"""
import csv
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
RES, FIG = ROOT / "results", ROOT / "figures"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "svg.fonttype": "none",
                     "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.labelcolor": INK, "text.color": INK})


def rows(name):
    with (RES / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def save(fig, name):
    for ext in ("png", "svg"):
        fig.savefig(FIG / f"{name}.{ext}", dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig1_system():
    dot = shutil.which("dot")
    if not dot:
        print("Graphviz `dot` not found: Figure 1 skipped"); return
    for ext in ("png", "svg"):
        subprocess.run([dot, "-T" + ext, "-Gdpi=600", "-o", str(FIG / f"fig1_system.{ext}"),
                        str(Path(__file__).with_name("system.dot"))], check=True)


def fig2_resilience_map():
    phases = ["Prepare", "Absorb", "Recover", "Adapt"]
    table = [
        ("Model factors (RQ1)", ["permissions\ntest", "strategy\ndependencies", "test\ndependencies", "stress\n(catalogue revision)"]),
        ("Notification interface (RQ2)", ["authorized,\ntested procedure M", "dispatch from the\nfirst bulletin", "B records notice;\nreceipt returns to A", "revise payload,\nbound H, threshold"]),
        ("Evidence of completion", ["authority and\ntest records", "A's dispatch record\n(t₀ + 12 min)", "B's acknowledgement\n(delays h, g)", "event traces of\nh, g and misses"]),
        ("Feedback loop", ["managerial", "incident", "incident /\nbehavioural", "managerial"]),
    ]
    fig, ax = plt.subplots(figsize=(7.4, 3.7))
    ax.set_xlim(0, 100); ax.set_ylim(0, 55); ax.axis("off")
    x0, cw, rh, top = 24, 19, 9.2, 43
    shades = ["#e8f1fc", "#fdeee6", "#e3f7f2", "#f2f2f2"]
    for j, p in enumerate(phases):
        x = x0 + j * cw
        ax.add_patch(FancyBboxPatch((x + .4, top), cw - .8, 5.2, boxstyle="round,pad=0,rounding_size=1",
                                    fc=[BLUE, ORANGE, AQUA, INK2][j], ec="none"))
        ax.text(x + cw / 2, top + 2.6, p, ha="center", va="center", color="white", fontsize=9.5, fontweight="bold")
        if j < 3:
            ax.annotate("", xy=(x + cw + .6, top + 2.6), xytext=(x + cw - 1.2, top + 2.6),
                        arrowprops=dict(arrowstyle="-|>", color=INK, lw=1))
    ax.annotate("", xy=(x0 + 1.5, top + 5.6), xytext=(x0 + 4 * cw - 1.5, top + 5.6),
                arrowprops=dict(arrowstyle="-|>", color=INK2, lw=.9, connectionstyle="arc3,rad=0.08"))
    ax.text(x0 + 2 * cw, top + 9.6, "lessons feed the next incident", ha="center", fontsize=7.5, color=INK2, style="italic")
    for i, (label, cells) in enumerate(table):
        y = top - (i + 1) * rh - .6
        ax.text(x0 - 1.2, y + rh / 2, label, ha="right", va="center", fontsize=8.5, fontweight="bold")
        for j, c in enumerate(cells):
            x = x0 + j * cw
            ax.add_patch(FancyBboxPatch((x + .5, y + .5), cw - 1, rh - 1, boxstyle="round,pad=0,rounding_size=.8",
                                        fc=shades[j], ec="white", lw=1.5))
            ax.text(x + cw / 2, y + rh / 2, c, ha="center", va="center", fontsize=7.0, linespacing=1.15)
    save(fig, "fig2_resilience_map")


def fig3_publication_gaps():
    ev = rows("event_replay.csv")
    fig, ax = plt.subplots(figsize=(7.6, 5.0), layout="constrained")
    for i, r in enumerate(ev):
        v = int(r["gap_min"]); col = AQUA if r["cohort"] == "2026" else BLUE
        ax.hlines(i, 1, v, color=col, alpha=.4, lw=1.5)
        ax.scatter(v, i, color=col, s=30, zorder=3, edgecolor="white", lw=.8)
        ax.annotate(str(v), (v, i), xytext=(6, 0), textcoords="offset points", va="center", fontsize=8)
    ax.axvline(11, ls="--", lw=1.4, color=INK); ax.text(11.6, -0.9, "latest permissible\nsecond bulletin (11 min)", fontsize=7.8, va="bottom")
    ax.axhline(10.5, color="#c8c8c8", lw=.8)
    ax.text(3900, 10.2, "2024–2025", ha="right", fontsize=7.8, color=BLUE)
    ax.text(3900, 10.85, "2026", ha="right", va="top", fontsize=7.8, color="#00876c")
    ax.set_xscale("log"); ax.set_xlim(1, 4200); ax.set_xticks([1, 5, 10, 30, 60, 300, 1000])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}"))
    ax.set_yticks(range(len(ev)), [r["date_pt"] for r in ev]); ax.set_ylim(len(ev) - .5, -1.3)
    ax.set_xlabel("Minutes between the first two archived updates (log scale)")
    ax.grid(axis="x", color=GRID, lw=.6); ax.set_axisbelow(True)
    save(fig, "fig3_publication_gaps")


def fig4_timeline():
    t = lambda hh, mm: (hh - 18) * 60 + mm - 46
    fig, ax = plt.subplots(figsize=(7.4, 2.9))
    def chain(y, pts, col, labels):
        for (a, b), lab in zip(zip(pts[:-1], pts[1:]), labels):
            ax.annotate("", xy=(b, y), xytext=(a, y), arrowprops=dict(arrowstyle="-|>", color=col, lw=2, shrinkA=4, shrinkB=4))
            ax.text((a + b) / 2, y + .17, lab, ha="center", fontsize=7.4)
        ax.scatter(pts, [y] * len(pts), s=38, color="white", edgecolor=col, lw=1.8, zorder=3)
    ax.scatter([t(18, 46), t(18, 59)], [3, 3], marker="D", s=40, color=INK, zorder=3)
    ax.scatter([t(19, 15)], [3], marker="D", s=40, facecolor="white", edgecolor=INK2, zorder=3)
    ax.text(0, 3.25, "1st bulletin 18:46", ha="center", fontsize=7.5)
    ax.text(13.4, 3.25, "2nd bulletin 18:59", ha="right", fontsize=7.5)
    ax.text(29, 3.25, "promised 19:15", ha="center", fontsize=7.5, color=INK2)
    chain(2, [0, 13, 17], BLUE, ["wait for update (r = 13)", "relay 4"])
    ax.text(17.8, 2, "dispatch 19:03 (−2 min)", va="center", fontsize=7.5)
    chain(1, [0, 12], ORANGE, ["manual notice 12 min"])
    ax.text(12.8, 1, "dispatch 18:58", va="center", fontsize=7.5)
    ax.add_patch(Rectangle((12, -.22), 3, .44, fc="#fdeee6", ec=ORANGE, lw=1, hatch="////"))
    ax.text(11.7, 0, "3-min budget for h", ha="right", va="center", fontsize=7.5)
    ax.plot([0, 0], [-.3, 3], color=GRID, lw=1, zorder=0)
    ax.axvline(15, color=INK, ls="--", lw=1.1)
    ax.text(15.3, -.75, "deadline 19:01", fontsize=7.8, fontweight="bold")
    ax.set_yticks([3, 2, 1, 0], ["Provider", "A: procedure W", "A: procedure M", "B: register"])
    ax.set_ylim(-.9, 3.6); ax.set_xlim(-1.5, 31)
    ax.set_xticks([0, 5, 10, 15, 20, 25, 29], ["18:46", "18:51", "18:56", "19:01", "19:06", "19:11", "19:15"])
    ax.set_xlabel("UTC, 12 June 2025 (provider timestamps observed; partner steps modeled)")
    ax.grid(axis="x", color=GRID, lw=.6); ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
    save(fig, "fig4_timeline_june2025")


def fig5_forecasts():
    pred = rows("predictions.csv"); score = rows("forecast_errors.csv")
    fig = plt.figure(figsize=(7.6, 5.0))
    gs = fig.add_gridspec(2, 2, width_ratios=[2.25, 1], hspace=.45, wspace=.28)
    ax = fig.add_subplot(gs[:, 0])
    meth = [("fixed", "fixed 2023 median", AQUA, "s"), ("last", "most recent event", ORANGE, "^"), ("roll5plus", "rolling median", BLUE, "o")]
    for i, r in enumerate(pred):
        obs = float(r["observed"]); roll = float(r["roll5plus"])
        ax.plot([roll, obs], [i, i], color=BLUE, lw=1.2, alpha=.55, zorder=1)
        for k, (key, _, col, mk) in enumerate(meth):
            ax.scatter(float(r[key]), i + (k - 1) * .18, marker=mk, s=20, color=col, zorder=2, edgecolor="white", lw=.5)
        ax.scatter(obs, i, marker="D", s=34, color=INK, zorder=3)
    ax.axvline(120, color=INK2, ls="--", lw=1)
    ax.axhline(10.5, color="#c8c8c8", lw=.8)
    ax.set_xscale("log"); ax.set_xlim(15, 15000)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}"))
    ax.set_yticks(range(len(pred)), [r["date_pt"] for r in pred]); ax.set_ylim(len(pred) - .5, -.7)
    ax.set_xlabel("Total displayed duration, minutes (log scale)")
    ax.grid(axis="x", color=GRID, lw=.6); ax.set_axisbelow(True)
    ax.set_title("A. Forecasts and outcome per incident", loc="left", fontsize=9.5)
    handles = [plt.Line2D([], [], marker="D", ls="", color=INK, label="observed")] + \
              [plt.Line2D([], [], marker=mk, ls="", color=col, label=lab) for _, lab, col, mk in meth] + \
              [plt.Line2D([], [], color=BLUE, alpha=.55, label="rolling error"),
               plt.Line2D([], [], color=INK2, ls="--", lw=1, label="threshold 120 min")]
    ax.legend(handles=handles, loc="lower right", fontsize=7, frameon=True, framealpha=.9, edgecolor="none")
    for p, metric, title in [(0, "MedAE", "B. Median absolute error"), (1, "MAE", "C. Mean absolute error")]:
        a = fig.add_subplot(gs[p, 1])
        vals = {}
        for key, lab, col, mk in meth:
            v = [float(s[metric]) for c in ("2024-25", "2026") for s in score if s["cohort"] == c and s["method"] == key]
            a.plot([0, 1], v, color=col, lw=2, marker=mk, ms=5, markeredgecolor="white")
            vals[key] = v
        for end, x, ha in ((0, -.07, "right"), (1, 1.07, "left")):
            pos = sorted((np.log10(v[end]), v[end]) for v in vals.values())
            placed = []
            for lv, raw in pos:
                y = lv if not placed or lv - placed[-1] >= .09 else placed[-1] + .09
                placed.append(y)
                a.text(x, 10 ** y, f"{raw:.0f}", va="center", ha=ha, fontsize=7.2, color=INK)
        a.set_yscale("log"); a.set_xlim(-.45, 1.45)
        a.yaxis.set_minor_formatter(FuncFormatter(lambda v, p: ""))
        lo, hi = a.get_ylim(); a.set_ylim(lo * .85, hi * 1.25)
        a.set_xticks([0, 1], ["2024–25\n(n = 11)", "2026\n(n = 3)"], fontsize=7.5)
        a.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}")); a.tick_params(axis="y", labelsize=7)
        a.set_title(title + ", min", loc="left", fontsize=8.5); a.grid(axis="y", color=GRID, lw=.6)
    save(fig, "fig5_forecast_errors")


def fig6_contract_region():
    gaps = [(int(r["gap_min"]), r["cohort"]) for r in rows("event_replay.csv")]
    fig, ax = plt.subplots(figsize=(7.0, 3.6))
    ax.add_patch(Polygon([[0, 0], [11, 0], [0, 11]], closed=True, fc="#d3e5f9", ec=BLUE, lw=1.4))
    ax.annotate("W meets the deadline\nwhen r + 4 + h ≤ 15", xy=(3.5, 5.5), xytext=(18, 7.5), fontsize=8,
                arrowprops=dict(arrowstyle="-", color=BLUE, lw=.9))
    ax.add_patch(Rectangle((0, 0), 80, 3, fc=ORANGE, alpha=.18, ec="none")); ax.axhline(3, color=ORANGE, lw=1.4)
    ax.text(79, 3.3, "M meets the deadline for any r when h ≤ 3 (12 + h ≤ 15)", ha="right", fontsize=8)
    for r, c in gaps:
        x = min(r, 78)
        ax.plot([x, x], [-1.3, -.35], color=AQUA if c == "2026" else BLUE, lw=1.6, solid_capstyle="round")
    ax.text(78, -2.0, "1934 →", ha="center", fontsize=7.5, color=INK2)
    ax.text(.3, -2.0, "Ticks: observed r, blue 2024–2025 (n = 11), green 2026 (n = 3)", fontsize=7.5, color=INK2)
    ax.axvline(12, color=INK2, ls=":", lw=1); ax.text(12.4, 11.2, "shortest observed\nr = 12", fontsize=7.5, color=INK2)
    ax.set_xlim(0, 80); ax.set_ylim(-2.5, 12.5); ax.set_yticks([0, 3, 6, 9, 12]); ax.axhline(0, color=INK2, lw=.8)
    ax.set_xlabel("r: minutes from the first to the next provider bulletin"); ax.set_ylabel("h: handoff delay to B, min")
    ax.spines["bottom"].set_visible(False)
    save(fig, "fig6_contract_region")


def fig7_resilience_curve():
    g = np.array([int(r["gap_min"]) for r in rows("event_replay.csv")])
    D = np.arange(10, 2100)
    fig, ax = plt.subplots(figsize=(7.0, 3.4))
    for h, ls in [(0, "-"), (3, "--")]:
        ax.step(D, [(g + 4 + h <= d).mean() for d in D], where="post", color=BLUE, lw=2, ls=ls, label=f"W, relay second bulletin (h = {h})")
        ax.step(D, [float(12 + h <= d) for d in D], where="post", color=ORANGE, lw=2, ls=ls, label=f"M, manual notice (h = {h})")
    ax.axvline(15, color=INK, lw=1, ls=":"); ax.text(16.2, .55, "15-min\ntarget", fontsize=7.8)
    for d in (30, 60, 120):
        v = (g + 4 <= d).mean()
        ax.scatter([d], [v], color=BLUE, s=22, zorder=3, edgecolor="white", lw=1)
        ax.annotate(f"{round(v * len(g))}/{len(g)}", (d, v), xytext=(4, -11), textcoords="offset points", fontsize=7.5)
    ax.set_xscale("log"); ax.set_xlim(10, 2100)
    ax.set_xticks([10, 15, 30, 60, 120, 300, 1000, 2000], ["10", "15", "30", "60", "120", "300", "1000", "2000"])
    ax.set_ylim(-.03, 1.05); ax.set_yticks([0, .25, .5, .75, 1], ["0%", "25%", "50%", "75%", "100%"])
    ax.set_xlabel("Deadline D at B, minutes after the first bulletin (log scale)")
    ax.set_ylabel(f"Share of the {len(g)} traces on time")
    ax.grid(color=GRID, lw=.6); ax.set_axisbelow(True); ax.legend(loc="center right", frameon=False, fontsize=7.6)
    save(fig, "fig7_resilience_curve")


def main():
    FIG.mkdir(exist_ok=True)
    for f in (fig1_system, fig2_resilience_map, fig3_publication_gaps, fig4_timeline,
              fig5_forecasts, fig6_contract_region, fig7_resilience_curve):
        f(); print("drawn:", f.__name__)


if __name__ == "__main__":
    main()
