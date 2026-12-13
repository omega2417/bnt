"""Побудова рисунків 1–4 зі статті."""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

from .kaplan_maier import kaplan_maier
from .monte_karlo import (
    chastka_perevahy, riznytsia_vytrat, strok_okupnosti_masyvom,
)

KOLORY = {
    "chynnyi": "#7f7f7f",
    "servis": "#1f77b4",
    "vlasne": "#2ca02c",
}

plt.rcParams.update({
    "figure.dpi": 150,
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.labelsize": 9,
    "figure.figsize": (7, 3.6),
})


def rys1_raincloud(df_taryfy: pd.DataFrame, w: float,
                   shliakh: Path) -> None:
    """Рис. 1. Розподіл вартості токенів за постачальниками (raincloud)."""
    postachalnyki = df_taryfy["postachalnyk"].unique()
    fig, ax = plt.subplots(figsize=(7, 3.6))

    for i, prov in enumerate(postachalnyki):
        sub = df_taryfy[df_taryfy["postachalnyk"] == prov]["vartist_tokeniv"].values
        y_base = i
        jitter = np.random.default_rng(0).uniform(-0.08, 0.08, len(sub))
        ax.scatter(sub, y_base - 0.2 + jitter, s=12, alpha=0.5,
                   color="#444444", zorder=3)
        bp = ax.boxplot(sub, positions=[y_base + 0.15], vert=False,
                        widths=0.2, patch_artist=True,
                        boxprops=dict(facecolor="#cccccc", edgecolor="black"),
                        medianprops=dict(color="white", linewidth=1.5),
                        flierprops=dict(marker="", linewidth=0),
                        whiskerprops=dict(linewidth=0.8),
                        capprops=dict(linewidth=0.8))

    ax.set_yticks(range(len(postachalnyki)))
    ax.set_yticklabels(postachalnyki)
    ax.set_xlabel("Вартість токенів, грн/заявку")
    ax.set_title("Рис. 1. Розподіл вартості токенів однієї закупівельної заявки\n"
                 "за постачальниками мовних моделей, грудень 2026 р.")

    khv1 = w / 60
    khv4 = 4 * w / 60
    ax.axvline(khv1, color="red", ls="--", lw=0.8, label=f"1 хв праці ({khv1:.2f} грн)")
    ax.axvline(khv4, color="darkred", ls="--", lw=0.8, label=f"4 хв праці ({khv4:.2f} грн)")
    ax.legend(fontsize=7, loc="lower right")
    ax.set_xlim(-2, max(df_taryfy["vartist_tokeniv"]) * 1.05)

    fig.tight_layout()
    fig.savefig(shliakh, bbox_inches="tight")
    plt.close(fig)


def rys2_zona_perevahy(df_zarplaty: pd.DataFrame,
                       varianty: dict, shliakh: Path) -> None:
    """Рис. 2. Варіант із найменшими витратами (heatmap за Q і w)."""
    from .model_vytrat import zminni_vytrata, sukupni_vytrata

    Q_range = np.arange(100, 10_001, 50)
    w_range = np.linspace(150, 350, 200)

    zona = np.zeros((len(w_range), len(Q_range)))

    for j, Q in enumerate(Q_range):
        for i, w in enumerate(w_range):
            costs = {}
            for k, var in varianty.items():
                v_k = zminni_vytrata(var.a, var.t, w)
                costs[k] = sukupni_vytrata(var.I, var.F, v_k, Q)
            najdeshevshyi = min(costs, key=costs.get)
            zona[i, j] = {"chynnyi": 0, "servis": 1, "vlasne": 2}[najdeshevshyi]

    fig, ax = plt.subplots(figsize=(7, 3.6))
    from matplotlib.colors import ListedColormap
    cmap = ListedColormap([KOLORY["chynnyi"], KOLORY["servis"], KOLORY["vlasne"]])
    im = ax.imshow(zona, aspect="auto", origin="lower",
                   extent=[Q_range[0], Q_range[-1], w_range[0], w_range[-1]],
                   cmap=cmap, vmin=-0.5, vmax=2.5)

    for _, row in df_zarplaty.iterrows():
        ax.plot(Q_range[-1] + 150, row["w"], marker="<", color="black",
                markersize=4, clip_on=False)
        ax.annotate(row["misto"], (Q_range[-1] + 200, row["w"]),
                    fontsize=5, va="center", clip_on=False)

    w_serednia = df_zarplaty["w"].mean()
    ax.axhline(w_serednia, color="black", ls=":", lw=0.8)

    from matplotlib.patches import Patch
    handles = [Patch(facecolor=KOLORY["chynnyi"], label="Чинний процес"),
               Patch(facecolor=KOLORY["servis"], label="Зовнішній сервіс"),
               Patch(facecolor=KOLORY["vlasne"], label="Власне рішення")]
    ax.legend(handles=handles, fontsize=7, loc="upper left")

    ax.set_xlabel("Заявки на рік, Q")
    ax.set_ylabel("Повна вартість години праці, грн")
    ax.set_title("Рис. 2. Варіант із найменшими витратами першого року\n"
                 "залежно від обсягу заявок і вартості праці")

    fig.tight_layout()
    fig.savefig(shliakh, bbox_inches="tight")
    plt.close(fig)


def rys3_monte_karlo(rez_mk: pd.DataFrame, shliakh: Path) -> None:
    """Рис. 3. Різниця витрат (а) і ймовірність найменших витрат (б)."""
    Q_range = np.arange(500, 10_001, 50)

    df_rizn = riznytsia_vytrat(rez_mk, Q_range)
    df_chastka = chastka_perevahy(rez_mk, Q_range)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.6))

    ax1.fill_between(df_rizn["Q"], df_rizn["p05"], df_rizn["p95"],
                     alpha=0.15, color="gray", label="5–95 %")
    ax1.fill_between(df_rizn["Q"], df_rizn["p25"], df_rizn["p75"],
                     alpha=0.3, color="gray", label="25–75 %")
    ax1.plot(df_rizn["Q"], df_rizn["mediana"], color="black", lw=1.2,
             label="Медіана")
    ax1.axhline(0, color="red", ls="--", lw=0.7)
    ax1.set_xlabel("Заявки на рік, Q")
    ax1.set_ylabel("C_сервіс − C_власне, грн")
    ax1.set_title("(а) Різниця витрат")
    ax1.legend(fontsize=7)
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x/1000:.0f} тис."))

    ax2.plot(df_chastka["Q"], df_chastka["p_chynnyi"],
             color=KOLORY["chynnyi"], lw=1.5, label="Чинний процес")
    ax2.plot(df_chastka["Q"], df_chastka["p_servis"],
             color=KOLORY["servis"], lw=1.5, label="Зовнішній сервіс")
    ax2.plot(df_chastka["Q"], df_chastka["p_vlasne"],
             color=KOLORY["vlasne"], lw=1.5, label="Власне рішення")
    ax2.set_xlabel("Заявки на рік, Q")
    ax2.set_ylabel("Імовірність найменших витрат")
    ax2.set_title("(б) Криві переваги")
    ax2.legend(fontsize=7)
    ax2.set_ylim(-0.02, 1.02)

    fig.suptitle("Рис. 3. Результати Монте-Карло (20 000 прогонів)", fontsize=10, y=1.02)
    fig.tight_layout()
    fig.savefig(shliakh, bbox_inches="tight")
    plt.close(fig)


def rys4_kaplan_maier(rez_mk: pd.DataFrame, shliakh: Path) -> None:
    """Рис. 4. Частка ще не окуплених проєктів (оцінка Каплана–Маєра)."""
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.2), sharey=True)
    Q_vals = [1500, 3000, 5000]

    for ax, Q in zip(axes, Q_vals):
        for var, nazva, kolir in [("servis", "Сервіс", KOLORY["servis"]),
                                   ("vlasne", "Власне рішення", KOLORY["vlasne"])]:
            stroky = strok_okupnosti_masyvom(rez_mk, Q, var)
            t, S = kaplan_maier(stroky)
            ax.step(t, S, where="post", color=kolir, lw=1.5, label=nazva)

        ax.set_xlabel("Місяці від запуску")
        ax.set_title(f"Q = {Q:,}".replace(",", " "))
        ax.set_xlim(0, 36)
        ax.set_ylim(-0.02, 1.02)
        ax.axhline(0.5, color="gray", ls=":", lw=0.6)
        ax.legend(fontsize=6)

    axes[0].set_ylabel("Частка не окуплених")
    fig.suptitle("Рис. 4. Частка ще не окуплених проєктів за місяцями від запуску\n"
                 "(оцінка Каплана–Маєра)", fontsize=10, y=1.04)
    fig.tight_layout()
    fig.savefig(shliakh, bbox_inches="tight")
    plt.close(fig)
