"""Побудова рисунків.  Кольори закріплено за сутностями у сталому порядку;
ідентичність рядів дублюється маркером, типом лінії або підписом."""
import os
from itertools import combinations

import matplotlib
import matplotlib.pyplot as plt
import numpy as np

from . import u_hodyny
from .dani import PUL_POSLUH
from .eksperyment import NAZVY_UMOV, UMOVY
from .ocinka import pokaznyky

KOLORY = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
KOLIR_UMOVY = dict(zip(UMOVY, KOLORY))
MARKER_UMOVY = dict(zip(UMOVY, ["o", "s", "^", "D"]))
LINIIA_UMOVY = dict(zip(UMOVY, ["-", "--", "-.", ":"]))
CHORNYLO, CHORNYLO2, SITKA = "#191919", "#666666", "#dddddd"
KRYTYCHNYI = "#dc3c3d"


def _styl():
    matplotlib.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": CHORNYLO2,
        "axes.labelcolor": CHORNYLO, "xtick.color": CHORNYLO2, "ytick.color": CHORNYLO2,
        "axes.grid": True, "grid.color": SITKA, "grid.linewidth": 0.7, "axes.axisbelow": True,
        "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": "white",
        "axes.titlesize": 11, "axes.titleweight": "normal", "legend.frameon": False,
    })


def _zberehty(fig, teka, nazva):
    if teka:
        os.makedirs(teka, exist_ok=True)
        fig.savefig(os.path.join(teka, nazva + ".png"), dpi=200, bbox_inches="tight")
    return fig


def vybraty_pokazovyi_epizod(df):
    """Епізод, у якому лексикографічна ціль (У3) найбільше зменшує зважену
    кількість порушень порівняно з У2 (за рівності – найменший номер)."""
    a = df[df.umova == "У2"].set_index("epizod").zvazh_porush
    b = df[df.umova == "У3"].set_index("epizod").zvazh_porush
    return int((a - b).idxmax())


def rys_rozklady(ep, plany, teka=None):
    """Рис. 1. Діаграми Ганта двох розкладів одного епізоду за реалізованими
    тривалостями: а) ціль Σ w·C (У2); б) лексикографічна ціль (У3)."""
    _styl()
    fig, osi = plt.subplots(2, 1, figsize=(9.2, 5.6), sharex=True)
    tmax = 0
    for ax, u, lit in zip(osi, ["У2", "У3"], "аб"):
        pk = pokaznyky(ep, plany[u])
        for k, q in enumerate(plany[u]):
            t = 0
            for i in q:
                d = u_hodyny(ep.d_real[i])
                por = pk["porusheni"][i]
                ax.barh(k, d - 0.03, left=t + 0.015, height=0.62,
                        color=KRYTYCHNYI if por else KOLORY[0], edgecolor="white", linewidth=1.5)
                ax.text(t + d / 2, k, f"{i}", ha="center", va="center", color="white",
                        fontsize=10, fontweight="bold")
                R = u_hodyny(ep.R[i])
                ax.plot([R, R], [k - 0.42, k + 0.42], linestyle=(0, (3, 2)), color=CHORNYLO, linewidth=1.1)
                ax.text(R, k + 0.47, f"R{i}", ha="center", va="top", fontsize=7.5, color=CHORNYLO2)
                t += d
            tmax = max(tmax, t)
        ax.set_yticks(range(ep.brygad))
        ax.set_yticklabels([f"Бригада {k + 1}" for k in range(ep.brygad)])
        ax.invert_yaxis()
        ax.grid(axis="y", visible=False)
        por = ", ".join(str(i) for i in np.flatnonzero(pk["porusheni"])) or "немає"
        ax.set_title(f"{lit}) {NAZVY_UMOV[u]}:  резерв вичерпано для послуг: {por};  "
                     f"Σ w·C = {pk['zvazh_prostii']:.1f} год".replace(".", ","), loc="left")
    osi[1].set_xlabel("Час від початку відновлення, год")
    osi[1].set_xlim(0, max(tmax, u_hodyny(ep.R.max())) + 0.3)
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    fig.legend(handles=[Patch(color=KOLORY[0], label="завершено в межах резерву"),
                        Patch(color=KRYTYCHNYI, label="резерв вичерпано"),
                        Line2D([0], [0], color=CHORNYLO, linestyle=(0, (3, 2)), label="резерв R послуги")],
               loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.04))
    fig.suptitle(f"Епізод {ep.nomer}: розклади за реалізованими тривалостями (номери – послуги)",
                 x=0.01, ha="left", fontsize=12)
    fig.tight_layout()
    return _zberehty(fig, teka, "rys1_rozklady")


def rys_paralelni_koordynaty(zved, teka=None):
    """Рис. 2. Паралельні координати: чотири умови за п'ятьма показниками.
    Кожна вісь має власну шкалу; нижче – краще."""
    _styl()
    stovpci = [("porush_vidsotok", "Порушення\nмінімуму, %", "{:.1f}"),
               ("zvazh_porush", "Зважена кількість\nпорушень Σ w·l", "{:.2f}"),
               ("max_perev_hod", "Макс. перевищення\nрезерву, год", "{:.2f}"),
               ("zvazh_prostii", "Зважений простій\nΣ w·C, год", "{:.1f}"),
               ("sum_prostii", "Σ простою,\nгод", "{:.1f}")]
    fig, ax = plt.subplots(figsize=(9.6, 4.6))
    X = np.arange(len(stovpci))
    Y = np.zeros((len(UMOVY), len(stovpci)))
    for j, (st, _, _) in enumerate(stovpci):
        v = zved[st].values.astype(float)
        lo, hi = v.min(), v.max()
        Y[:, j] = (v - lo) / (hi - lo) if hi > lo else 0.5
    for r, u in enumerate(UMOVY):
        ax.plot(X, Y[r], color=KOLIR_UMOVY[u], linestyle=LINIIA_UMOVY[u], marker=MARKER_UMOVY[u],
                markersize=8, markeredgecolor="white", markeredgewidth=1.5, linewidth=2,
                label=NAZVY_UMOV[u], clip_on=False, zorder=3)
    for j, (st, pidpys, fmt) in enumerate(stovpci):
        v = zved[st].values.astype(float)
        ax.axvline(j, color=CHORNYLO2, linewidth=0.8, zorder=1)
        ax.text(j, -0.09, fmt.format(v.min()).replace(".", ","), ha="center", va="top", color=CHORNYLO2, fontsize=9)
        ax.text(j, 1.09, fmt.format(v.max()).replace(".", ","), ha="center", va="bottom", color=CHORNYLO2, fontsize=9)
        ax.text(j, 1.2, pidpys, ha="center", va="bottom", color=CHORNYLO, fontsize=9.5)
    ax.set_xlim(-0.3, len(stovpci) - 0.7)
    ax.set_ylim(-0.05, 1.05)
    ax.set_xticks([]); ax.set_yticks([])
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.text(-0.3, 0.5, "нижче – краще  →", rotation=270, va="center", ha="right", color=CHORNYLO2, fontsize=9)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=4)
    fig.tight_layout()
    return _zberehty(fig, teka, "rys2_paralelni_koordynaty")


def rys_traiektorii(df, teka=None):
    """Рис. 3. Зважена кількість порушень мінімуму в кожному епізоді для умов
    У2 → У3 → У4; колір лінії – результат порівняння У4 з У2; ромби – середні."""
    _styl()
    t = df.pivot(index="epizod", columns="umova", values="zvazh_porush")[["У2", "У3", "У4"]]
    fig, ax = plt.subplots(figsize=(7.6, 5.0))
    rng = np.random.default_rng(3)
    kat = {"менше, ніж в У2": (KOLORY[2], t["У4"] < t["У2"]),
           "більше, ніж в У2": (KOLORY[1], t["У4"] > t["У2"]),
           "без змін": ("#b5b5b5", t["У4"] == t["У2"])}
    for pidpys, (kolir, maska) in kat.items():
        for n, (_, r) in enumerate(t[maska].iterrows()):
            zsuv = rng.uniform(-0.12, 0.12)
            ax.plot([0, 1, 2], r.values + zsuv, color=kolir, linewidth=1.1, alpha=0.75,
                    marker="o", markersize=3, label=f"У4 {pidpys}: {int(maska.sum())} еп." if n == 0 else None)
    ser = t.mean().values
    ax.plot([0, 1, 2], ser, color=CHORNYLO, linewidth=2.2, marker="D", markersize=9,
            markeredgecolor="white", markeredgewidth=1.5, label="середнє за епізодами", zorder=5)
    for x, v in enumerate(ser):
        ax.annotate(f"{v:.2f}".replace(".", ","), (x, v), textcoords="offset points", xytext=(10, 8),
                    fontsize=10, color=CHORNYLO, fontweight="bold")
    ax.set_xticks([0, 1, 2])
    ax.set_xticklabels(["У2\nΣ w·C, табл.", "У3\nлекс., табл.", "У4\nлекс., ML"])
    ax.set_xlim(-0.25, 2.35)
    ax.set_ylabel("Зважена кількість порушень мінімуму Σ w·l")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper right")
    fig.tight_layout()
    return _zberehty(fig, teka, "rys3_traiektorii")


def rys_pareto(pareto, teka=None):
    """Рис. 4. Фронти Парето «зважена кількість порушень – зважений простій»
    (метод ε-обмежень, табличні тривалості, планові значення)."""
    _styl()
    fig, ax = plt.subplots(figsize=(7.8, 5.0))
    markery = ["o", "s", "^", "D", "v", "P", "X", "h"]
    for n, (e, g) in enumerate(pareto.groupby("epizod")):
        g = g.sort_values("zvazh_porush")
        ax.plot(g.zvazh_porush, g.zvazh_prostii, color=KOLORY[n % 8], marker=markery[n % 8],
                markersize=8, markeredgecolor="white", markeredgewidth=1.3, linewidth=1.8,
                label=f"епізод {e} ({len(g)} т.)")
        ax.annotate(str(e), (g.zvazh_porush.iloc[-1], g.zvazh_prostii.iloc[-1]),
                    textcoords="offset points", xytext=(8, -3), fontsize=9, color=CHORNYLO)
    ax.set_xlabel("Зважена кількість порушень мінімуму Σ w·l (план)")
    ax.set_ylabel("Зважений простій Σ w·C, год (план)")
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), title="Номер біля кривої – епізод")
    fig.tight_layout()
    return _zberehty(fig, teka, "rys4_pareto")


def statystyka_konfliktiv(konf):
    """Для кожної послуги пулу: кількість одиночних і групових конфліктів та
    кількість спільних наборів для кожної пари послуг."""
    odyn = np.zeros(len(PUL_POSLUH), dtype=int)
    hrup = np.zeros(len(PUL_POSLUH), dtype=int)
    pary = {}
    for s in konf[konf.nedopustymyi].posluhy_pulu:
        nabir = [int(v) for v in str(s).split()]
        if len(nabir) == 1:
            odyn[nabir[0]] += 1
        else:
            for i in nabir:
                hrup[i] += 1
            for a, b in combinations(sorted(nabir), 2):
                pary[(a, b)] = pary.get((a, b), 0) + 1
    return odyn, hrup, pary


def rys_merezha_konfliktiv(konf, teka=None):
    """Рис. 5. Мережа конфліктних наборів: вузол – послуга; ядро пропорційне
    кількості одиночних конфліктів, кільце – участі в групових; товщина ребра –
    кількість спільних наборів."""
    _styl()
    odyn, hrup, pary = statystyka_konfliktiv(konf)
    n = len(PUL_POSLUH)
    kut = np.pi / 2 - 2 * np.pi * np.arange(n) / n
    xy = np.c_[np.cos(kut), np.sin(kut)]
    fig, ax = plt.subplots(figsize=(8.6, 7.2))
    mx = max(pary.values()) if pary else 1
    for (a, b), c in pary.items():
        ax.plot(xy[[a, b], 0], xy[[a, b], 1], color="#9a9a9a", linewidth=0.6 + 3.4 * c / mx,
                alpha=0.55, zorder=1, solid_capstyle="round")
    m = 150
    for i in range(n):
        if hrup[i]:
            ax.scatter(*xy[i], s=m * (odyn[i] + hrup[i]) + 260, color=KOLORY[0], edgecolor="white",
                       linewidth=2, zorder=2)
        if odyn[i]:
            ax.scatter(*xy[i], s=m * odyn[i] + 60, color=KOLORY[1], edgecolor="white", linewidth=1.5, zorder=3)
        if not (hrup[i] or odyn[i]):
            ax.scatter(*xy[i], s=60, color="#c8c8c8", zorder=2)
        ha = "left" if xy[i, 0] > 0.15 else ("right" if xy[i, 0] < -0.15 else "center")
        ax.text(xy[i, 0] * 1.24, xy[i, 1] * 1.2,
                f"{PUL_POSLUH[i][0]}\nодиночних: {odyn[i]}, групових: {hrup[i]}",
                ha=ha, va="center", fontsize=9, color=CHORNYLO)
    ax.scatter([], [], s=200, color=KOLORY[1], label="ядро – одиночні конфлікти (потрібен додатковий ресурс)")
    ax.scatter([], [], s=200, color=KOLORY[0], label="кільце – участь у групових конфліктах (вибір черговості)")
    ax.plot([], [], color="#9a9a9a", linewidth=3, label="ребро – спільні набори (товщина – кількість)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=1)
    ax.set_xlim(-1.95, 1.95); ax.set_ylim(-1.45, 1.45)
    ax.set_aspect("equal"); ax.axis("off")
    fig.tight_layout()
    return _zberehty(fig, teka, "rys5_merezha_konfliktiv")


def rys_konflikty_i_chutlyvist(konf, chut, teka=None):
    """Рис. 6. а) розміри мінімальних конфліктних наборів; б) зміна частки порушень
    після збурення ваг на ±20 %."""
    _styl()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.0))
    roz = konf[konf.nedopustymyi].rozmir.value_counts().sort_index()
    st = a1.bar([str(v) for v in roz.index], roz.values, color=KOLORY[0], width=0.6)
    a1.bar_label(st, padding=2, color=CHORNYLO)
    a1.set_xlabel("Розмір мінімального набору конфліктних зобов'язань")
    a1.set_ylabel("Кількість епізодів")
    a1.set_title(f"а) недопустимих епізодів: {int(konf.nedopustymyi.sum())} з {len(konf)}", loc="left")
    a1.grid(axis="x", visible=False)
    zm = chut.zmina_chastky_vp.round(1).value_counts().sort_index()
    st = a2.bar(zm.index, zm.values, width=8, color=KOLORY[0])
    a2.bar_label(st, padding=2, color=CHORNYLO)
    a2.set_xticks(zm.index)
    a2.set_xticklabels([f"{v:+.1f}".replace(".", ",") if v else "0" for v in zm.index])
    a2.set_xlabel("Зміна частки послуг з порушеним мінімумом, відс. пункти")
    a2.set_ylabel("Кількість збурень")
    a2.set_title(f"б) множина порушень збереглася у {100 * chut.mnozhyna_zberezhena.mean():.1f} % збурень"
                 .replace(".", ","), loc="left")
    a2.grid(axis="x", visible=False)
    fig.tight_layout()
    return _zberehty(fig, teka, "rys6_konflikty_i_chutlyvist")


def pobuduvaty_vsi(rez, teka="rezultaty/rysunky"):
    """Побудувати й зберегти всі рисунки за результатами `zapustyty_vse`."""
    e = vybraty_pokazovyi_epizod(rez["epizody"])
    ep = rez["_epizody_obiekty"][e]
    figs = [rys_rozklady(ep, rez["_plany"][e], teka),
            rys_paralelni_koordynaty(rez["zvedena"], teka),
            rys_traiektorii(rez["epizody"], teka),
            rys_pareto(rez["pareto"], teka),
            rys_merezha_konfliktiv(rez["konflikty"], teka),
            rys_konflikty_i_chutlyvist(rez["konflikty"], rez["chutlyvist"], teka)]
    return figs
