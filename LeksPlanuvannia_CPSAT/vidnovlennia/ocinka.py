"""Фіксована черга (умова У1) та оцінювання плану за реалізованими тривалостями."""
import heapq

import numpy as np

from . import u_hodyny


def fiksovana_cherha(ep):
    """У1: послуги впорядковано за спаданням ваги, за рівності – за зростанням
    резерву; чергова робота призначається на першу бригаду, що звільнилася
    (диспетчеризація в реальному часі, тобто за реалізованими тривалостями)."""
    poriadok = sorted(range(ep.n), key=lambda i: (-ep.w[i], ep.R[i], i))
    vilni = [(0, k) for k in range(ep.brygad)]
    heapq.heapify(vilni)
    cherhy = [[] for _ in range(ep.brygad)]
    for i in poriadok:
        t, k = heapq.heappop(vilni)
        cherhy[k].append(i)
        heapq.heappush(vilni, (t + int(ep.d_real[i]), k))
    return cherhy


def zavershennia(cherhy, d):
    """Формула (4): порядок робіт бригади зберігається, моменти завершення
    перераховуються як накопичена сума тривалостей d."""
    C = np.zeros(len(d), dtype=int)
    for q in cherhy:
        t = 0
        for i in q:
            t += int(d[i])
            C[i] = t
    return C


def pokaznyky(ep, cherhy, d=None):
    """Показники розкладу за тривалостями d (типово – реалізованими)."""
    d = ep.d_real if d is None else d
    C = zavershennia(cherhy, d)
    porush = C > ep.R
    perev = np.maximum(0, C - ep.R)
    return {
        "C": C,
        "porusheni": porush,
        "chastka_porush": float(porush.mean()),              # частка послуг з вичерпаним резервом
        "zvazh_porush": int((ep.w * porush).sum()),          # Σ w·l
        "max_perev_hod": float(u_hodyny(perev.max())),       # найбільше перевищення резерву, год
        "zvazh_prostii": float(u_hodyny((ep.w * C).sum())),  # Σ w·C, год
        "sum_prostii": float(u_hodyny(C.sum())),             # Σ C, год
    }
