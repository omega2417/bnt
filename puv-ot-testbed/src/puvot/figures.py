"""Generate Figures 2-6 from tabulated counts (Palatino/Pagella, 600 DPI).

Figures are reproduced from aggregate CSV data only.
evidence_mode = RETRO for Figures 2-5, UMSF for Figure 6b (when data exists).
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager as fm
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, PathPatch
from matplotlib.path import Path as MplPath
import numpy as np

# Try to load Pagella font
for f in fm.findSystemFonts():
    if "pagella" in f.lower() or "palatino" in f.lower():
        fm.fontManager.addfont(f)
        break

_font = "TeX Gyre Pagella" if any("pagella" in f.lower() for f in fm.findSystemFonts()) else "serif"
plt.rcParams.update({
    "font.family": _font, "font.size": 10, "axes.linewidth": 0.6,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "svg.fonttype": "none",
})

INK = "#1f2a36"
GRID = "#d9dee3"
COL = {"Full": "#2e7d32", "Repair": "#1b6f7a", "Hold": "#c0692b"}


def figure2_seed_contrasts(supplement_dir: Path, output_dir: Path) -> Path:
    """Figure 2: per-seed contrasts from Table 6."""
    with (supplement_dir / "Table_6.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))[1:]
    tgt_pp = [100 * int(r[3]) / 15 for r in rows]
    bd_pp = [100 * int(r[6]) / 145 for r in rows]

    fig, ax = plt.subplots(figsize=(6.6, 2.6))
    ys = list(range(5))[::-1]
    ax.axvline(0, color="#5a6470", lw=0.8)
    for x in range(-10, 71, 10):
        ax.axvline(x, color=GRID, lw=0.5, zorder=0)
    ax.scatter(tgt_pp, [y + 0.12 for y in ys], s=38, marker="o", color="#17557a",
               label="Targeted (15 positions/seed)", zorder=3)
    ax.scatter(bd_pp, [y - 0.12 for y in ys], s=40, marker="D", color="#a8572a",
               label="Clean-label backdoor (145 positions/seed)", zorder=3)
    ax.set_yticks(ys)
    ax.set_yticklabels([f"Seed {i}" for i in range(5)])
    ax.set_xlim(-10, 72)
    ax.set_ylim(-0.6, 4.6)
    ax.set_xlabel("Scenario minus matched clean diversion rate (pp)")
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.22), ncol=1, frameon=False, fontsize=8.8)

    out = output_dir / "Figure_2.png"
    fig.savefig(str(out), dpi=600, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)
    return out


def figure5_decomposition(supplement_dir: Path, output_dir: Path) -> Path:
    """Figure 5: repair/hold decomposition."""
    rows_data = [
        ("Targeted\n(75 pairs)", 18 / 75 * 100, 19 / 75 * 100),
        ("Clean-label\n(725 pairs)", 71 / 725 * 100, 23 / 725 * 100),
    ]
    fig, ax = plt.subplots(figsize=(6.6, 2.3))
    for x in range(0, 51, 10):
        ax.axvline(x, color=GRID, lw=0.5, zorder=0)
    for i, (lab, r, h) in enumerate(rows_data):
        y = 1 - i
        ax.barh(y, r, height=0.5, color=COL["Repair"],
                label="Verified repair" if i == 0 else None, zorder=2)
        ax.barh(y, h, left=r, height=0.5, color=COL["Hold"],
                label="Hold" if i == 0 else None, zorder=2)
        ax.text(r / 2, y, f"{r:.2f}", ha="center", va="center", color="white",
                fontsize=9, fontweight="bold")
        if h > 6:
            ax.text(r + h / 2, y, f"{h:.2f}", ha="center", va="center", color="white",
                    fontsize=9, fontweight="bold")
        else:
            ax.annotate(f"{h:.2f}", (r + h / 2, y + 0.25), (r + h / 2, y + 0.48),
                        ha="center", va="bottom", fontsize=9, color="#8a4316",
                        fontweight="bold",
                        arrowprops=dict(arrowstyle="-", color="#8a4316", lw=0.8))
        ax.text(r + h + 0.8, y, f"{r + h:.2f} pp", va="center", fontsize=9.5,
                fontweight="bold", color=INK)

    ax.set_yticks([1, 0])
    ax.set_yticklabels([d[0] for d in rows_data])
    ax.set_xlim(0, 56)
    ax.set_ylim(-0.5, 1.65)
    ax.set_xlabel("Excess diversion over matched clean feedback (pp)")
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.2), ncol=2, frameon=False, fontsize=9)

    out = output_dir / "Figure_5.png"
    fig.savefig(str(out), dpi=600, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)
    return out


def generate_all_figures(supplement_dir: Path, output_dir: Path) -> list[Path]:
    """Generate all reproducible figures from aggregate data."""
    output_dir.mkdir(parents=True, exist_ok=True)
    figs = []
    figs.append(figure2_seed_contrasts(supplement_dir, output_dir))
    figs.append(figure5_decomposition(supplement_dir, output_dir))
    return figs
