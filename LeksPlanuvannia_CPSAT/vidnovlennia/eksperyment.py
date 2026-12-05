"""Повний обчислювальний експеримент: чотири умови розподілу, ціна справедливості,
фронти Парето, конфліктні набори та чутливість до ваг.  Результати зберігаються
у теку `rezultaty/tablyci` у форматі CSV (роздільник – кома, кодування UTF-8)."""
import json
import os
import time

import numpy as np
import pandas as pd

from . import u_hodyny
from .dani import PUL_POSLUH, zgeneruvaty_nabir
from .konflikty import minimalnyi_konflikt
from .model import plan_leks, plan_min_prostii
from .ocinka import fiksovana_cherha, pokaznyky

UMOVY = ["У1", "У2", "У3", "У4"]
NAZVY_UMOV = {
    "У1": "У1 Фіксована черга",
    "У2": "У2 CP-SAT Σ w·C, табл.",
    "У3": "У3 CP-SAT лекс., табл.",
    "У4": "У4 CP-SAT лекс., ML",
}
POKAZNYKY = ["chastka_porush", "zvazh_porush", "max_perev_hod", "zvazh_prostii", "sum_prostii"]


def plany_epizodu(ep):
    """Побудувати плани чотирьох умов для одного епізоду."""
    p2 = plan_min_prostii(ep.d_tab, ep.w, ep.R, ep.brygad)
    p3 = plan_leks(ep.d_tab, ep.w, ep.R, ep.brygad)
    p4 = plan_leks(ep.d_ml, ep.w, ep.R, ep.brygad)
    return {"У1": fiksovana_cherha(ep), "У2": p2.cherhy, "У3": p3.cherhy, "У4": p4.cherhy}, \
           {"У2": p2, "У3": p3, "У4": p4}


def porivniannia_umov(epizody, druk=True):
    """Завдання 2: усі умови на однакових епізодах, оцінювання за реалізацією."""
    riadky, plany = [], {}
    for ep in epizody:
        cherhy, obiekty = plany_epizodu(ep)
        plany[ep.nomer] = cherhy
        for u in UMOVY:
            pk = pokaznyky(ep, cherhy[u])
            r = {"epizod": ep.nomer, "umova": u}
            r.update({k: pk[k] for k in POKAZNYKY})
            r["porusheni_posluhy"] = " ".join(str(i) for i in np.flatnonzero(pk["porusheni"]))
            r["optymalnist_dovedeno"] = True if u == "У1" else bool(obiekty[u].optymalnyi)
            r["cherhy"] = json.dumps(cherhy[u])
            riadky.append(r)
        if druk and (ep.nomer + 1) % 20 == 0:
            print(f"   оброблено епізодів: {ep.nomer + 1}")
    return pd.DataFrame(riadky), plany


def butstrep_di(znach, n=4000, zerno=7, riven=0.95):
    """Довірчий інтервал середнього бутстрепом за епізодами."""
    rng = np.random.default_rng(zerno)
    znach = np.asarray(znach, dtype=float)
    seredni = znach[rng.integers(0, len(znach), size=(n, len(znach)))].mean(axis=1)
    a = (1 - riven) / 2
    return float(np.quantile(seredni, a)), float(np.quantile(seredni, 1 - a))


def zvedena_tablycia(df):
    """Таблиця 1: середні за епізодами, ДІ частки порушень, ціна справедливості (5)
    відносно умови У2 (за середнім зваженим простоєм)."""
    baza = df[df.umova == "У2"].zvazh_prostii.mean()
    riadky = []
    for u in UMOVY:
        d = df[df.umova == u]
        lo, hi = butstrep_di(d.chastka_porush.values)
        riadky.append({
            "umova": NAZVY_UMOV[u],
            "porush_vidsotok": 100 * d.chastka_porush.mean(),
            "di_nyz": 100 * lo, "di_verkh": 100 * hi,
            "max_perev_hod": d.max_perev_hod.mean(),
            "zvazh_porush": d.zvazh_porush.mean(),
            "zvazh_prostii": d.zvazh_prostii.mean(),
            "sum_prostii": d.sum_prostii.mean(),
            "PoF_vidsotok": 100 * (d.zvazh_prostii.mean() - baza) / baza,
        })
    return pd.DataFrame(riadky)


def poparne(df, a, b="У2"):
    """У скількох епізодах зважена кількість порушень умови a менша / більша / така
    сама, як в умови b."""
    x = df[df.umova == a].set_index("epizod").zvazh_porush
    y = df[df.umova == b].set_index("epizod").zvazh_porush
    return {"umova": a, "vidnosno": b, "zmenshylasia": int((x < y).sum()),
            "zrosla": int((x > y).sum()), "bez_zmin": int((x == y).sum()),
            "serednie": float(x.mean()), "serednie_bazy": float(y.mean())}


def fronty_pareto(epizody):
    """Завдання 3: фронт Парето «зважена кількість порушень – зважений простій»
    методом ε-обмежень (табличні тривалості, планові значення)."""
    riadky = []
    for ep in epizody:
        baza = plan_min_prostii(ep.d_tab, ep.w, ep.R, ep.brygad)
        z1 = plan_leks(ep.d_tab, ep.w, ep.R, ep.brygad).z_porush
        tochky = {}
        for eps in range(z1, baza.z_porush + 1):
            p = plan_min_prostii(ep.d_tab, ep.w, ep.R, ep.brygad, eps_porush=eps)
            tochky[p.z_porush] = min(tochky.get(p.z_porush, 10 ** 9), p.z_prostii)
        najkr = None
        for x in sorted(tochky):                       # лишаємо лише недоміновані точки
            if najkr is None or tochky[x] < najkr:
                najkr = tochky[x]
                riadky.append({"epizod": ep.nomer, "zvazh_porush": x,
                               "zvazh_prostii": u_hodyny(tochky[x])})
    return pd.DataFrame(riadky)


def konfliktni_nabory(epizody):
    """Завдання 4: мінімальні набори конфліктних зобов'язань (жорсткі C_i <= R_i,
    прогнозовані тривалості)."""
    riadky = []
    for ep in epizody:
        nabir = minimalnyi_konflikt(ep.d_ml, ep.w, ep.R, ep.brygad)
        riadky.append({
            "epizod": ep.nomer, "nedopustymyi": bool(nabir), "rozmir": len(nabir),
            "posluhy_v_epizodi": " ".join(map(str, nabir)),
            "posluhy_pulu": " ".join(str(ep.posluhy[i]) for i in nabir),
            "nazvy": "; ".join(ep.nazvy[i] for i in nabir),
        })
    return pd.DataFrame(riadky)


def chutlyvist_do_vah(epizody, zburen=10, zerno=11):
    """Чутливість: ваги множаться на U(0,8; 1,2); порівнюється множина послуг з
    порушеним мінімумом (умова У4, оцінювання за реалізацією) до і після збурення."""
    rng = np.random.default_rng(zerno)
    riadky = []
    for ep in epizody:
        baza = pokaznyky(ep, plan_leks(ep.d_ml, ep.w, ep.R, ep.brygad).cherhy)
        for z in range(zburen):
            w2 = np.maximum(1, np.round(100 * ep.w * rng.uniform(0.8, 1.2, ep.n))).astype(int)
            pk = pokaznyky(ep, plan_leks(ep.d_ml, w2, ep.R, ep.brygad).cherhy)
            riadky.append({
                "epizod": ep.nomer, "zburennia": z,
                "mnozhyna_zberezhena": bool(np.array_equal(pk["porusheni"], baza["porusheni"])),
                "zmina_chastky_vp": 100 * (pk["chastka_porush"] - baza["chastka_porush"]),
            })
    return pd.DataFrame(riadky)


def zapustyty_vse(teka="rezultaty", kilkist=60, druk=True):
    """Виконати весь експеримент і зберегти таблиці.  Повертає словник з DataFrame."""
    t0 = time.time()
    tab = os.path.join(teka, "tablyci")
    os.makedirs(tab, exist_ok=True)
    epizody = zgeneruvaty_nabir(kilkist)

    def krok(tekst):
        if druk:
            print(f"[{time.time() - t0:6.1f} с] {tekst}")

    krok(f"Порівняння чотирьох умов на {kilkist} епізодах ...")
    df, plany = porivniannia_umov(epizody, druk)
    zved = zvedena_tablycia(df)
    par = pd.DataFrame([poparne(df, "У1"), poparne(df, "У3"), poparne(df, "У4")])
    krok("Фронти Парето для епізодів 0–7 ...")
    pareto = fronty_pareto(epizody[:8])
    krok("Мінімальні набори конфліктних зобов'язань ...")
    konf = konfliktni_nabory(epizody)
    krok("Чутливість до ваг (30 епізодів × 10 збурень) ...")
    chut = chutlyvist_do_vah(epizody[:30])

    opys = pd.DataFrame([{
        "epizod": ep.nomer, "posluha": i, "posluha_pulu": ep.posluhy[i], "nazva": ep.nazvy[i],
        "w": int(ep.w[i]), "R_hod": u_hodyny(ep.R[i]), "d_real_hod": u_hodyny(ep.d_real[i]),
        "d_tab_hod": u_hodyny(ep.d_tab[i]), "d_ml_hod": u_hodyny(ep.d_ml[i]),
    } for ep in epizody for i in range(ep.n)])

    rezultat = {"epizody": df, "zvedena": zved, "poparne": par, "pareto": pareto,
                "konflikty": konf, "chutlyvist": chut, "dani_epizodiv": opys}
    for nazva, d in rezultat.items():
        d.to_csv(os.path.join(tab, nazva + ".csv"), index=False, float_format="%.4f")
    pd.DataFrame(PUL_POSLUH, columns=["nazva", "w"]).to_csv(
        os.path.join(tab, "pul_posluh.csv"), index_label="posluha_pulu")
    krok(f"Готово. Таблиці збережено в {tab}")
    rezultat["_epizody_obiekty"] = epizody
    rezultat["_plany"] = plany
    return rezultat
