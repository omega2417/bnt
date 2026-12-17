"""Fig 1 — Model checker results: state counts and invariant violations
across all 11 named configurations from the manuscript (Table 7)."""

from __future__ import annotations
import matplotlib.pyplot as plt
import matplotlib
import numpy as np
from pathlib import Path

matplotlib.use("Agg")


def plot_model_check(output_dir: Path) -> Path:
    from truot.model.explorer import explore, CONFIGS, REPORTED_COUNTS

    names, states, trans, n_viol = [], [], [], []
    for name, C in CONFIGS.items():
        r = explore(C)
        s = r.summary()
        names.append(name.replace("No ", "No\n"))
        states.append(s[0])
        trans.append(s[1])
        n_viol.append(len(r.violated_names()))

    x = np.arange(len(names))
    w = 0.28

    fig, ax1 = plt.subplots(figsize=(14, 6))
    ax1.bar(x - w, states, w, label="Reachable states", color="#4C72B0", zorder=3)
    ax1.bar(x, trans, w, label="Transitions", color="#55A868", zorder=3)
    ax1.set_ylabel("Count", fontsize=12)
    ax1.set_xticks(x)
    ax1.set_xticklabels(names, fontsize=9, ha="center")
    ax1.legend(loc="upper left", fontsize=10)
    ax1.grid(axis="y", alpha=0.3, zorder=0)

    ax2 = ax1.twinx()
    ax2.bar(x + w, n_viol, w, label="Violated invariants", color="#C44E52", zorder=3)
    ax2.set_ylabel("Violated invariants", fontsize=12, color="#C44E52")
    ax2.set_ylim(0, 9)
    ax2.legend(loc="upper right", fontsize=10)

    for i, name in enumerate(CONFIGS):
        expected = REPORTED_COUNTS[name]
        r = explore(CONFIGS[name])
        actual = r.summary()
        status = "OK" if actual == expected else "DIFF"
        ax1.text(i, max(states[i], trans[i]) + 1, status,
                 ha="center", fontsize=7, fontweight="bold",
                 color="#2ca02c" if status == "OK" else "red")

    ax1.set_title("TRU-OT Model Checker: 11 Configurations (Table 7)",
                   fontsize=13, fontweight="bold", pad=12)
    fig.tight_layout()
    path = output_dir / "fig1_model_check.png"
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return path
