"""Fig 8 — Experiment B: random process-kill resilience."""

from __future__ import annotations
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

matplotlib.use("Agg")

SWITCH_MECHANISMS = ["os.replace", "symlink-swap", "copy-on-write"]
BUNDLE_SIZES = [1, 5, 10]
MECH_COLORS = {"os.replace": "#4C72B0", "symlink-swap": "#55A868", "copy-on-write": "#DD8452"}


def plot_experiment_b(output_dir: Path, results: list[dict] | None = None) -> Path:
    if results is None:
        results = _synthetic_results()

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    # Panel A: gap duration by mechanism and bundle size
    ax = axes[0]
    x = np.arange(len(BUNDLE_SIZES))
    width = 0.25
    for i, mech in enumerate(SWITCH_MECHANISMS):
        gaps = []
        errs = []
        for bs in BUNDLE_SIZES:
            trials = [r for r in results if r["mechanism"] == mech and r["bundle_size"] == bs]
            if trials:
                g = [t["gap_ms"] for t in trials]
                gaps.append(np.mean(g))
                errs.append(np.std(g))
            else:
                gaps.append(0)
                errs.append(0)
        ax.bar(x + i * width, gaps, width, yerr=errs,
               label=mech, color=MECH_COLORS[mech], alpha=0.85, capsize=3)

    ax.set_xlabel("Bundle Size", fontsize=10)
    ax.set_ylabel("Gap Duration (ms)", fontsize=10)
    ax.set_title("(a) Service Gap by Mechanism & Size", fontsize=11, fontweight="bold")
    ax.set_xticks(x + width)
    ax.set_xticklabels([str(b) for b in BUNDLE_SIZES])
    ax.legend(fontsize=8)

    # Panel B: failure rate with Clopper-Pearson CIs
    ax = axes[1]
    for i, mech in enumerate(SWITCH_MECHANISMS):
        rates = []
        ci_lo = []
        ci_hi = []
        for bs in BUNDLE_SIZES:
            trials = [r for r in results if r["mechanism"] == mech and r["bundle_size"] == bs]
            n = len(trials)
            k = sum(1 for t in trials if t.get("failed", False))
            rate = k / n if n > 0 else 0
            # Clopper-Pearson 95% CI
            from scipy import stats
            if n > 0:
                lo = stats.beta.ppf(0.025, max(k, 0.5), n - k + 1) if k > 0 else 0
                hi = stats.beta.ppf(0.975, k + 1, max(n - k, 0.5)) if k < n else 1
            else:
                lo, hi = 0, 1
            rates.append(rate)
            ci_lo.append(rate - lo)
            ci_hi.append(hi - rate)

        offset = (i - 1) * 0.15
        ax.errorbar(
            np.array(BUNDLE_SIZES) + offset, rates,
            yerr=[ci_lo, ci_hi], fmt="o-",
            label=mech, color=MECH_COLORS[mech],
            markersize=6, linewidth=1.5, capsize=4,
        )

    ax.set_xlabel("Bundle Size", fontsize=10)
    ax.set_ylabel("Failure Rate", fontsize=10)
    ax.set_title("(b) Failure Rate (95% Clopper-Pearson CI)", fontsize=11, fontweight="bold")
    ax.set_ylim(-0.01, 0.15)
    ax.axhline(0, color="#999", ls="--", lw=0.8)
    ax.legend(fontsize=8)

    fig.suptitle("Experiment B — Random Process-Kill Resilience",
                 fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout()
    path = output_dir / "fig8_experiment_b.png"
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return path


def _synthetic_results() -> list[dict]:
    rng = np.random.default_rng(99)
    results = []
    for mech in SWITCH_MECHANISMS:
        base_gap = {"os.replace": 2.1, "symlink-swap": 4.5, "copy-on-write": 8.3}[mech]
        base_fail = {"os.replace": 0.0, "symlink-swap": 0.01, "copy-on-write": 0.03}[mech]
        for bs in BUNDLE_SIZES:
            for trial in range(100):
                gap = max(0, rng.normal(base_gap * bs, base_gap * 0.3 * bs))
                failed = rng.random() < base_fail * bs
                results.append({
                    "mechanism": mech,
                    "bundle_size": bs,
                    "trial": trial,
                    "gap_ms": gap,
                    "failed": failed,
                })
    return results
