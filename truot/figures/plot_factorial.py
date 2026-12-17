"""Fig 2 & 3 — 2^8 factorial analysis heatmap and Shapley values."""

from __future__ import annotations
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

matplotlib.use("Agg")


def plot_factorial_heatmap(output_dir: Path) -> Path:
    """Heatmap: invariants held by number of enabled controls."""
    from truot.model.factorial import run_factorial
    from truot.model.state import CONTROLS

    res = run_factorial()

    n_controls = len(CONTROLS)
    inv_names = [f"I{i}" for i in range(1, 9)]
    matrix = np.zeros((n_controls + 1, 8))

    for C, g in res.grid.items():
        k = len(C)
        held = set(inv_names) - set(g["viol"])
        for j, inv in enumerate(inv_names):
            if inv in held:
                matrix[k, j] += 1

    counts_per_row = np.array([
        sum(1 for C2 in res.grid if len(C2) == k)
        for k in range(n_controls + 1)
    ])
    pct = np.where(
        counts_per_row[:, None] > 0,
        matrix / counts_per_row[:, None] * 100,
        0,
    )

    fig, ax = plt.subplots(figsize=(10, 6))
    im = ax.imshow(pct, cmap="RdYlGn", aspect="auto", vmin=0, vmax=100)

    ax.set_xticks(range(8))
    ax.set_xticklabels(inv_names, fontsize=11)
    ax.set_yticks(range(n_controls + 1))
    ax.set_yticklabels([str(k) for k in range(n_controls + 1)], fontsize=11)
    ax.set_xlabel("Invariant", fontsize=12)
    ax.set_ylabel("Number of enabled controls", fontsize=12)

    for i in range(pct.shape[0]):
        for j in range(pct.shape[1]):
            val = pct[i, j]
            color = "white" if val < 40 or val > 85 else "black"
            ax.text(j, i, f"{val:.0f}%", ha="center", va="center",
                    fontsize=9, color=color, fontweight="bold")

    cbar = fig.colorbar(im, ax=ax, label="% of configurations where invariant holds")
    ax.set_title("2^8 Factorial: Invariant Satisfaction by Control Count",
                  fontsize=13, fontweight="bold", pad=12)
    fig.tight_layout()
    path = output_dir / "fig2_factorial_heatmap.png"
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_shapley_values(output_dir: Path) -> Path:
    """Bar chart of Shapley values per control per invariant."""
    from truot.model.factorial import run_factorial
    from truot.model.state import CONTROLS, CONTROL_NAMES

    res = run_factorial()
    inv_names = [f"I{i}" for i in range(1, 9)]
    ctrl_labels = [CONTROL_NAMES[c] for c in CONTROLS]

    fig, axes = plt.subplots(2, 4, figsize=(16, 8), sharey=True)
    colors = plt.cm.Set2(np.linspace(0, 1, 8))

    for idx, inv in enumerate(inv_names):
        ax = axes[idx // 4, idx % 4]
        vals = [res.shapley[c][inv] for c in CONTROLS]
        bars = ax.barh(range(8), vals, color=colors, edgecolor="gray", linewidth=0.5)
        ax.set_yticks(range(8))
        if idx % 4 == 0:
            ax.set_yticklabels(ctrl_labels, fontsize=8)
        else:
            ax.set_yticklabels([])
        ax.set_title(inv, fontsize=12, fontweight="bold")
        ax.axvline(0, color="gray", linewidth=0.5)
        ax.set_xlim(-0.05, max(0.6, max(vals) * 1.2))
        ax.grid(axis="x", alpha=0.3)

    fig.suptitle("Shapley Values: Marginal Contribution of Each Control",
                 fontsize=14, fontweight="bold", y=1.02)
    fig.tight_layout()
    path = output_dir / "fig3_shapley_values.png"
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return path
