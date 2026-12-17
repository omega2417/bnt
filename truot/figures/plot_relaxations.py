"""Fig 4 — Relaxed trust assumptions R1-R8: which invariants break."""

from __future__ import annotations
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

matplotlib.use("Agg")


def plot_relaxations(output_dir: Path) -> Path:
    from truot.model.relaxations import (
        explore_all_relaxations,
        RELAXATION_NAMES,
    )

    results = explore_all_relaxations()
    r_ids = list(RELAXATION_NAMES.keys())
    inv_names = [f"I{i}" for i in range(1, 9)]

    matrix = np.zeros((len(r_ids), 8))
    for i, R in enumerate(r_ids):
        v = results[R].violations()
        for j, inv in enumerate(inv_names):
            matrix[i, j] = len(v[inv])

    fig, ax = plt.subplots(figsize=(10, 6))
    im = ax.imshow(matrix > 0, cmap="RdYlGn_r", aspect="auto", vmin=0, vmax=1)

    ax.set_xticks(range(8))
    ax.set_xticklabels(inv_names, fontsize=11)
    ax.set_yticks(range(len(r_ids)))
    labels = [f"{R}: {RELAXATION_NAMES[R]}" for R in r_ids]
    ax.set_yticklabels(labels, fontsize=9)
    ax.set_xlabel("Invariant", fontsize=12)

    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            val = int(matrix[i, j])
            if val > 0:
                ax.text(j, i, str(val), ha="center", va="center",
                        fontsize=10, color="white", fontweight="bold")
            else:
                ax.text(j, i, "-", ha="center", va="center",
                        fontsize=10, color="#888")

    ax.set_title("Relaxed Trust Assumptions: Invariant Violations (Table 9)",
                  fontsize=13, fontweight="bold", pad=12)

    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor="#a50026", label="Violated"),
        Patch(facecolor="#006837", label="Holds"),
    ]
    ax.legend(handles=legend_elements, loc="lower right", fontsize=10)
    fig.tight_layout()
    path = output_dir / "fig4_relaxations.png"
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return path
