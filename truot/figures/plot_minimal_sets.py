"""Fig 5 — Minimal sufficient control sets per invariant (Table 8)."""

from __future__ import annotations
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

matplotlib.use("Agg")


def plot_minimal_sets(output_dir: Path) -> Path:
    from truot.model.factorial import run_factorial
    from truot.model.state import CONTROLS, CONTROL_NAMES

    res = run_factorial()
    inv_names = [f"I{i}" for i in range(1, 9)]
    ctrl_labels = [CONTROL_NAMES[c] for c in CONTROLS]

    fig, ax = plt.subplots(figsize=(12, 8))

    matrix = np.zeros((8, 8))
    for j, inv in enumerate(inv_names):
        mins = res.minimal[inv]
        for ctrl_set in mins:
            for c in ctrl_set:
                i = CONTROLS.index(c)
                matrix[i, j] += 1

    im = ax.imshow(matrix, cmap="Blues", aspect="auto")

    ax.set_xticks(range(8))
    ax.set_xticklabels(inv_names, fontsize=11)
    ax.set_yticks(range(8))
    ax.set_yticklabels(ctrl_labels, fontsize=10)
    ax.set_xlabel("Invariant", fontsize=12)
    ax.set_ylabel("Control", fontsize=12)

    for i in range(8):
        for j in range(8):
            val = int(matrix[i, j])
            if val > 0:
                ax.text(j, i, str(val), ha="center", va="center",
                        fontsize=11, fontweight="bold",
                        color="white" if val > matrix.max() * 0.6 else "black")

    ax.set_title("Minimal Sufficient Control Sets per Invariant (Table 8)",
                  fontsize=13, fontweight="bold", pad=12)
    fig.colorbar(im, ax=ax, label="Appearances in minimal sets")

    text_lines = []
    for inv in inv_names:
        mins = res.minimal[inv]
        if not mins:
            text_lines.append(f"{inv}: always holds (no controls needed)")
        elif mins == [[]]:
            text_lines.append(f"{inv}: always holds (empty set sufficient)")
        else:
            sets_str = "; ".join("{" + ",".join(s) + "}" for s in mins[:4])
            if len(mins) > 4:
                sets_str += f" ... ({len(mins)} total)"
            text_lines.append(f"{inv}: {sets_str}")

    fig.text(0.02, -0.02, "\n".join(text_lines),
             fontsize=7.5, family="monospace", va="top",
             transform=ax.transAxes)

    fig.tight_layout()
    path = output_dir / "fig5_minimal_sets.png"
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return path
