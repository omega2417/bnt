"""Рисунки статті та додаткові візуалізації. Кожна функція будує рисунок
лише з таблиць результатів (out_a5/*.csv), тому його можна відтворити й перевірити."""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle

from . import figure_audit
from .checker import CONFIRMED, NOT_CONFIRMED, STATUSES, UNITS, UNTRACEABLE
from .generator import ERROR_LABELS, ERROR_TYPES

INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUE, ORANGE, AQUA, YELLOW, VIOLET = "#257de0", "#f47230", "#00b894", "#f2a600", "#6a4ce2"
STATUS_COLORS = {CONFIRMED: AQUA, NOT_CONFIRMED: ORANGE, UNITS: VIOLET, UNTRACEABLE: YELLOW}
CONFIG_COLORS = {"V0": BLUE, "V1": ORANGE, "V2": AQUA}
CONFIG_LABELS = {"V0": "V0 — без простежуваності", "V1": "V1 — простежуваність",
                 "V2": "V2 — V1 + одиниці"}
SEQ_BLUE = LinearSegmentedColormap.from_list(
    "seq_blue", ["#f3f8fe", "#cce3fd", "#84b9f3", "#338ced", "#1757ac", "#0e3d7e"])


def apply_style() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
        "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "axes.titlesize": 11,
        "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
        "xtick.color": INK2, "ytick.color": INK2, "legend.frameon": False,
        "figure.dpi": 110, "savefig.dpi": 200, "savefig.bbox": "tight",
        "figure.facecolor": "white", "axes.facecolor": "white",
    })


# --------------------------------------------------------------------------- рис. 1
def plot_architecture(ax=None):
    """Рис. 1. Архітектура технології: контур тверджень, контур рисунків,
    блок мутаційного тестування."""
    if ax is None:
        _, ax = plt.subplots(figsize=(10, 7.6))
    ax.set(xlim=(0, 100), ylim=(0, 100))
    ax.axis("off")

    def box(x, y, w, h, text, face, edge=INK2, lw=1.2):
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, facecolor=face,
                                    edgecolor=edge, linewidth=lw,
                                    boxstyle="round,pad=0.2,rounding_size=1.5"))
        ax.text(x, y, text, ha="center", va="center", fontsize=9.5)
        return x, y, w, h

    def arrow(p, q, dx0=0.0, dx1=0.0, dashed=False, label=None):
        """Стрілка від нижнього краю блока p до верхнього краю блока q."""
        (x0, y0, _, h0), (x1, y1, _, h1) = p, q
        start, end = (x0 + dx0, y0 - h0 / 2 - 0.7), (x1 + dx1, y1 + h1 / 2 + 0.7)
        ax.annotate("", xy=end, xytext=start,
                    arrowprops=dict(arrowstyle="-|>", color=INK2, lw=1.3,
                                    linestyle="--" if dashed else "-"))
        if label:
            ax.text(start[0] + 1.5, (start[1] + end[1]) / 2, label, fontsize=8.5,
                    color=INK2, va="center")

    def frame(x, y, w, h, title, color, right=False):
        ax.add_patch(Rectangle((x, y), w, h, fill=False, edgecolor=color, linewidth=1.1,
                               linestyle=(0, (5, 4))))
        ax.text(x + w - 1.5 if right else x + 1.5, y + h - 2.8, title,
                ha="right" if right else "left", fontsize=10.5, color=INK)

    frame(3, 26, 52, 42, "Контур тверджень", BLUE)
    frame(58, 12, 40, 31, "Контур рисунків", AQUA, right=True)

    mut = box(50, 93, 30, 10, "Мутаційне тестування\n5 типів помилок,\n"
              "еквівалентні мутанти вилучено", "#fdeaea", "#dc3c3d", 1.8)
    rep = box(50, 76, 28, 7, "Звіт за участю ШІ\nтекст + таблиці + рисунки", "#f4f6fa")
    reg = box(32, 57, 30, 10, "Реєстр простежуваності\nфільтр рядків, колонка,\n"
              "перетворення, знаменник", "#e2eefd")
    rec = box(32, 44, 24, 7, "Перерахунок v̂ⱼ\nз вихідної таблиці", "#e2eefd")
    crit = box(32, 32, 40, 6, "|v̂ − v·u| ≤ max(ε_abs, ε_rel·|v̂|)", "#fdeee4", ORANGE)
    stat = box(32, 17, 30, 10, "Статуси: підтверджено /\nне підтверджено / одиниці /\n"
               "не простежується", "#fff5d9", "#d99a00")
    src = box(78, 33, 26, 7, "Скрипт + файл даних\nрисунка", "#e4f6f1", AQUA)
    lf = box(68, 19, 16, 6, "LF = a/(a − y₀)", "#e4f6f1", AQUA)
    hp = box(87.5, 19, 19, 7, "h — прихований пік\nзгладжування", "#e4f6f1", AQUA)
    out = box(64, 4, 30, 7, "DR_m, FA, Û ± ДІ Вілсона\nжурнал виправлень", "#f4f6fa")

    arrow(mut, rep, dashed=True, label="звіти з відомою істиною")
    arrow(rep, reg, dx0=-8)
    arrow(rep, src, dx0=8)
    arrow(reg, rec)
    arrow(rec, crit)
    arrow(crit, stat)
    arrow(src, lf, dx0=-5)
    arrow(src, hp, dx0=5)
    arrow(stat, out, dx0=8, dx1=-10)
    arrow(lf, out, dx1=2)
    arrow(hp, out, dx0=-4, dx1=10)
    return ax


# --------------------------------------------------------------------------- рис. 2
def _ribbon(ax, x0, x1, y0a, y0b, y1a, y1b, color):
    t = np.linspace(0, 1, 50)
    s = 3 * t**2 - 2 * t**3
    x = x0 + (x1 - x0) * t
    top, bottom = y0a + (y1a - y0a) * s, y0b + (y1b - y0b) * s
    ax.add_patch(Polygon(np.column_stack([np.r_[x, x[::-1]], np.r_[top, bottom[::-1]]]),
                         facecolor=color, alpha=0.42, edgecolor="none"))


def plot_alluvial(claims: pd.DataFrame, config: str, ax=None, title: str | None = None):
    """Алювіальна діаграма «тип помилки → статус твердження» для однієї конфігурації."""
    if ax is None:
        _, ax = plt.subplots(figsize=(6.5, 5.5))
    flows = pd.crosstab(claims["error_type"], claims[f"status_{config}"]) \
        .reindex(index=ERROR_TYPES, columns=STATUSES, fill_value=0)
    total = flows.to_numpy().sum()
    gap, node_w = 0.012 * total, 0.035
    shades = ["#9aa7b4", "#257de0", "#00a5c8", "#5b6b7c", "#2f4a87", "#7ea6e0"]

    def layout(sizes):
        pos, y = {}, 0.0
        for key, size in sizes.items():
            if size > 0:
                pos[key] = (y, y + size)
                y += size + gap
        return pos

    left = layout(flows.sum(axis=1))
    right = layout(flows.sum(axis=0))
    shift = (max(v[1] for v in left.values()) - max(v[1] for v in right.values())) / 2
    right = {k: (a + shift, b + shift) for k, (a, b) in right.items()}

    for (etype, (a, b)), shade in zip(left.items(), shades):
        ax.add_patch(Rectangle((0, a), node_w, b - a, facecolor=shade, edgecolor="none"))
        ax.text(-0.015, (a + b) / 2, f"{ERROR_LABELS[etype]} ({b - a:.0f})", ha="right",
                va="center", fontsize=9)
    for status, (a, b) in right.items():
        ax.add_patch(Rectangle((1 - node_w, a), node_w, b - a,
                               facecolor=STATUS_COLORS[status], edgecolor="none"))
        ax.text(1.015, (a + b) / 2, f"{status} ({b - a:.0f})", ha="left", va="center",
                fontsize=9)

    right_cursor = {k: v[0] for k, v in right.items()}
    for etype, (a, _) in left.items():
        cursor = a
        for status in STATUSES:
            n = flows.loc[etype, status]
            if n == 0:
                continue
            _ribbon(ax, node_w, 1 - node_w, cursor, cursor + n, right_cursor[status],
                    right_cursor[status] + n, STATUS_COLORS[status])
            cursor += n
            right_cursor[status] += n

    ax.set(xlim=(-0.55, 1.55), ylim=(max(v[1] for v in left.values()) + gap, -gap))
    ax.axis("off")
    ax.set_title(title or CONFIG_LABELS[config])
    return ax


def plot_alluvial_pair(claims: pd.DataFrame):
    """Рис. 2. а) V0 — без простежуваності; б) V2 — простежуваність + одиниці."""
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.6))
    plot_alluvial(claims, "V0", axes[0], "а) V0 — без простежуваності")
    plot_alluvial(claims, "V2", axes[1], "б) V2 — простежуваність + одиниці")
    fig.tight_layout()
    return fig


# --------------------------------------------------------------------------- рис. 3
def plot_lie_factor(ax=None):
    """Рис. 3а. Фактор викривлення залежно від початку осі."""
    if ax is None:
        _, ax = plt.subplots(figsize=(6, 4.2))
    frac = np.linspace(0, 0.97, 300)
    ax.axhspan(*figure_audit.LF_RANGE, color=AQUA, alpha=0.25, linewidth=0)
    ax.plot(frac * 100, 1 / (1 - frac), color=BLUE, linewidth=2)
    for f in (0.5, 0.8, 0.9, 0.95):
        lf = 1 / (1 - f)
        ax.plot(f * 100, lf, "o", color=ORANGE, markersize=8, markeredgecolor="white",
                markeredgewidth=1.5)
        ax.annotate(f"{lf:.0f}×", (f * 100, lf), xytext=(-12, 6), textcoords="offset points",
                    ha="right", fontsize=9, color=INK)
    ax.text(100, 1.09, "допустимо 0,95–1,05", ha="right", va="bottom", fontsize=8.5,
            color=INK2)
    ax.set_yscale("log")
    ax.set(xlabel="Початок осі y₀ у % від меншого стовпчика a",
           ylabel="Фактор викривлення LF = a/(a − y₀)",
           title="а) обрізана вісь стовпчикової діаграми")
    return ax


def plot_smoothing_heatmap(smoothing: pd.DataFrame, ax=None):
    """Рис. 3б. Частка піку інциденту (%), прихована ковзним середнім."""
    if ax is None:
        _, ax = plt.subplots(figsize=(6, 4.2))
    grid = smoothing.pivot(index="duration", columns="window", values="hidden_share") * 100
    ax.imshow(grid.to_numpy(), cmap=SEQ_BLUE, vmin=0, vmax=100, aspect="auto")
    for i in range(grid.shape[0]):
        for j in range(grid.shape[1]):
            v = grid.iat[i, j]
            ax.text(j, i, f"{abs(v):.0f}", ha="center", va="center", fontsize=9,
                    color="white" if v > 55 else INK)
    ax.set_xticks(range(grid.shape[1]), grid.columns)
    ax.set_yticks(range(grid.shape[0]), grid.index)
    ax.set_xticks(np.arange(-0.5, grid.shape[1]), minor=True)
    ax.set_yticks(np.arange(-0.5, grid.shape[0]), minor=True)
    ax.grid(False)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="both", length=0)
    for side in ("left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.set(xlabel="Вікно ковзного середнього, точок", ylabel="Тривалість інциденту, точок",
           title="б) прихована частка піку, %")
    return ax


def plot_figure_audit(smoothing: pd.DataFrame):
    """Рис. 3. Аудит рисунків."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.4))
    plot_lie_factor(axes[0])
    plot_smoothing_heatmap(smoothing, axes[1])
    fig.tight_layout()
    return fig


# ------------------------------------------------------------- додаткові візуалізації
def plot_detection(table1: pd.DataFrame, ax=None):
    """Табл. 1 як точкова діаграма: частка позначених тверджень з ДІ Вілсона."""
    if ax is None:
        _, ax = plt.subplots(figsize=(8.5, 4.6))
    offsets = {"V0": -0.22, "V1": 0.0, "V2": 0.22}
    for config, off in offsets.items():
        sub = table1[table1["config"] == config].set_index("error_type").loc[ERROR_TYPES]
        y = np.arange(len(sub)) + off
        x = sub["share"] * 100
        ax.errorbar(x, y, xerr=[x - sub["ci_low"] * 100, sub["ci_high"] * 100 - x], fmt="o",
                    color=CONFIG_COLORS[config], markersize=7, markeredgecolor="white",
                    markeredgewidth=1.2, elinewidth=2, capsize=0, label=CONFIG_LABELS[config])
    n = table1.drop_duplicates("error_type").set_index("error_type")["n"]
    ax.set_yticks(range(len(ERROR_TYPES)),
                  [f"{ERROR_LABELS[e]}\n(n = {n[e]})" for e in ERROR_TYPES])
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set(xlim=(-3, 103), xlabel="Позначено як не підтверджені, % (95 % ДІ Вілсона)",
           title="Виявлення помилок за типами та конфігураціями перевіряльника")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3)
    return ax


def plot_tolerance_sweep(sweep: pd.DataFrame):
    """Табл. 2: хибні тривоги та виявлення тонких відхилень залежно від допуску."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), sharex=True)
    panels = [("false_alarm", "а) хибні тривоги на правильних твердженнях, %"),
              ("detected", "б) виявлено тонких відхилень 1–3 %, %")]
    for ax, (col, title) in zip(axes, panels):
        for eps_abs, color in zip(sorted(sweep["eps_abs"].unique()), (BLUE, ORANGE)):
            sub = sweep[sweep["eps_abs"] == eps_abs]
            label = f"ε_abs = {eps_abs:g}".replace(".", ",")
            ax.plot(sub["eps_rel"] * 100, sub[col] * 100, "-o", color=color, linewidth=2,
                    markersize=6, markeredgecolor="white", label=label)
        ax.axvline(1, color=INK2, linewidth=1, linestyle=":")
        ax.set_xscale("log")
        ax.set_xticks([0.1, 0.25, 0.5, 1, 2, 5], ["0,1", "0,25", "0,5", "1", "2", "5"])
        ax.minorticks_off()
        ax.set(title=title, xlabel="Відносний допуск ε_rel, %")
        ax.legend(loc="best")
    axes[1].text(1.06, 20, "поріг 1 %", fontsize=8.5, color=INK2)
    fig.tight_layout()
    return fig


def plot_report_level(per_report: pd.DataFrame, ax=None):
    """Оцінена перевіряльником V2 та істинна частка помилкових тверджень у звіті."""
    if ax is None:
        _, ax = plt.subplots(figsize=(5, 4.8))
    ax.plot([0, 100], [0, 100], color=AXIS, linewidth=1)
    ax.plot(per_report["true"] * 100, per_report["estimated"] * 100, "o", color=BLUE,
            alpha=0.35, markersize=7, markeredgecolor="none")
    r = np.corrcoef(per_report["true"], per_report["estimated"])[0, 1]
    ax.text(4, 92, f"r = {r:.3f}\n{len(per_report)} звітів".replace(".", ","), va="top")
    ax.set(xlim=(0, 100), ylim=(0, 100), aspect="equal",
           xlabel="Істинна частка помилкових тверджень, %",
           ylabel="Частка не підтверджених (V2), %", title="Оцінювання на рівні звіту")
    return ax


def plot_axis_demo(a: float = 82.0, b: float = 90.0, y0_fraction: float = 0.9):
    """Ті самі два числа з чесною та обрізаною віссю."""
    fig, axes = plt.subplots(1, 2, figsize=(8.5, 3.8))
    for ax, y0 in zip(axes, (0.0, y0_fraction * a)):
        ax.bar(["до", "після"], [b - y0, a - y0], bottom=y0, width=0.55, color=BLUE)
        for i, v in enumerate((b, a)):
            ax.text(i, v, f"{v:g}", ha="center", va="bottom", fontsize=10)
        lf = figure_audit.lie_factor(a, b, y0)
        verdict = "допустимо" if figure_audit.lie_factor_ok(lf) else "викривлення"
        ax.set_ylim(y0, b * 1.08 if y0 == 0 else b + (b - y0) * 0.12)
        ax.grid(axis="x", visible=False)
        ax.set(title=f"y₀ = {y0:g}:  LF = {lf:.0f}× — {verdict}".replace(".", ","),
               ylabel="MTTR, хв")
    fig.tight_layout()
    return fig


def plot_smoothing_demo(seed: int = 7, duration: int = 4, windows=(9, 25)):
    """Короткий інцидент у сирому ряді та після ковзного середнього."""
    x = figure_audit.incident_series(np.random.default_rng(seed), duration)
    fig, ax = plt.subplots(figsize=(11, 3.8))
    ax.plot(x, color=AXIS, linewidth=1, label="сирий ряд")
    for w, color in zip(windows, (BLUE, ORANGE)):
        h = figure_audit.hidden_peak_share(x, w) * 100
        ax.plot(figure_audit.moving_average(x, w), color=color, linewidth=2,
                label=f"вікно {w}: приховано {h:.0f} % піку")
    ax.set(xlabel="Час, точок", ylabel="Подій за інтервал",
           title=f"Згладжування приховує інцидент тривалістю {duration} точки")
    ax.legend(loc="upper right")
    fig.tight_layout()
    return fig


def save_article_figures(results: dict, out_dir) -> None:
    from pathlib import Path
    out = Path(out_dir)
    apply_style()
    plot_architecture().figure.savefig(out / "fig1_architecture.png")
    plot_alluvial_pair(results["claims"]).savefig(out / "fig2_alluvial.png")
    plot_figure_audit(results["smoothing"]).savefig(out / "fig3_figure_audit.png")
    plt.close("all")
