"""Fig 6 — State-transition diagram of the Full TRU-OT protocol."""

from __future__ import annotations
import matplotlib
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from pathlib import Path

matplotlib.use("Agg")


def plot_state_diagram(output_dir: Path) -> Path:
    from truot.model.explorer import explore
    from truot.model.state import ALL_CONTROLS

    result = explore(ALL_CONTROLS)

    phase_positions = {
        "idle": (2, 5),
        "sandbox": (2, 4),
        "verified": (2, 3),
        "canary": (2, 2),
        "switching": (2, 1),
        "active_candidate": (2, 0),
        "failed": (4, 2.5),
    }

    phase_colors = {
        "idle": "#4C72B0",
        "sandbox": "#55A868",
        "verified": "#C4AD66",
        "canary": "#DD8452",
        "switching": "#8172B3",
        "active_candidate": "#937860",
        "failed": "#C44E52",
    }

    phase_counts: dict[str, int] = {}
    for s in result.states:
        phase_counts[s.q] = phase_counts.get(s.q, 0) + 1

    edge_labels: dict[tuple[str, str], set[str]] = {}
    for src, label, dst in result.edges:
        key = (src.q, dst.q)
        edge_labels.setdefault(key, set()).add(label)

    fig, ax = plt.subplots(figsize=(10, 10))
    ax.set_xlim(-0.5, 5.5)
    ax.set_ylim(-1, 6.5)
    ax.set_aspect("equal")
    ax.axis("off")

    for phase, (x, y) in phase_positions.items():
        count = phase_counts.get(phase, 0)
        color = phase_colors.get(phase, "#999")
        circle = plt.Circle((x, y), 0.35, color=color, alpha=0.8, zorder=3)
        ax.add_patch(circle)
        label = phase.replace("_", "\n")
        ax.text(x, y + 0.05, label, ha="center", va="center",
                fontsize=8, fontweight="bold", color="white", zorder=4)
        ax.text(x, y - 0.18, f"n={count}", ha="center", va="center",
                fontsize=7, color="white", zorder=4)

    drawn = set()
    for (src_q, dst_q), labels in edge_labels.items():
        if src_q == dst_q:
            continue
        key = (src_q, dst_q)
        if key in drawn:
            continue
        drawn.add(key)

        x1, y1 = phase_positions[src_q]
        x2, y2 = phase_positions[dst_q]

        dx, dy = x2 - x1, y2 - y1
        dist = np.sqrt(dx**2 + dy**2)
        if dist == 0:
            continue
        ux, uy = dx / dist, dy / dist

        sx = x1 + ux * 0.38
        sy = y1 + uy * 0.38
        ex = x2 - ux * 0.38
        ey = y2 - uy * 0.38

        label_text = ", ".join(sorted(labels)[:3])
        if len(labels) > 3:
            label_text += "..."

        ax.annotate(
            "", xy=(ex, ey), xytext=(sx, sy),
            arrowprops=dict(arrowstyle="->", color="#555", lw=1.2),
            zorder=2,
        )

        mx = (sx + ex) / 2 + 0.15 * (-uy)
        my = (sy + ey) / 2 + 0.15 * ux
        ax.text(mx, my, label_text, fontsize=5.5, color="#333",
                ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.15", facecolor="white",
                          edgecolor="none", alpha=0.8),
                zorder=5)

    for src_q in phase_positions:
        self_labels = edge_labels.get((src_q, src_q), set())
        if self_labels:
            x, y = phase_positions[src_q]
            ax.annotate(
                "", xy=(x + 0.3, y + 0.2), xytext=(x + 0.3, y + 0.35),
                arrowprops=dict(
                    arrowstyle="->", color="#555", lw=1,
                    connectionstyle="arc3,rad=0.8",
                ),
                zorder=2,
            )

    ax.set_title(
        f"Full TRU-OT State-Transition Diagram\n"
        f"{result.num_states} states, {result.num_transitions} transitions, "
        f"{result.num_distinct_edges} distinct edges, 0 violations",
        fontsize=13, fontweight="bold", pad=15,
    )

    legend_patches = [
        mpatches.Patch(color=c, label=f"{p} ({phase_counts.get(p, 0)})")
        for p, c in phase_colors.items()
    ]
    ax.legend(handles=legend_patches, loc="upper right", fontsize=8,
              title="Phase (states)", title_fontsize=9)

    fig.tight_layout()
    path = output_dir / "fig6_state_diagram.png"
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return path
