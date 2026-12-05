"""Генератор синтетичних епізодів відновлення.

Епізод – це 8 послуг, випадково вибраних з пулу 11 умовних послуг, і 3 бригади.
Для кожної послуги задано вагу критичності w, резерв R і три тривалості роботи:
реалізовану (d_real), табличну (d_tab) та прогнозовану (d_ml).
Усі часові величини зберігаються в цілих кроках по 10 хв.
"""
from dataclasses import dataclass, field

import numpy as np

from . import OD_NA_HOD

# Пул умовних послуг: (назва, вага критичності w).  Назви умовні.
PUL_POSLUH = [
    ("Вузол зв'язку лікарні", 5),
    ("Вузол 112", 5),
    ("Насосна станція №1", 3),
    ("Насосна станція №2", 3),
    ("Фідер 10 кВ", 2),
    ("SCADA підстанції", 3),
    ("Сервер ЦНАП", 1),
    ("Шлюз платіжної системи", 2),
    ("Диспетчерська транспорту", 2),
    ("Котельня (АСУ ТП)", 3),
    ("Портал оповіщення", 1),
]

BAZOVE_ZERNO = 20261205   # базове зерно генератора; епізод e має зерно BAZOVE_ZERNO + e


@dataclass
class Epizod:
    """Один епізод планування (усі часи – у кроках по 10 хв)."""
    nomer: int
    posluhy: list            # індекси послуг у пулі
    nazvy: list              # назви послуг
    w: np.ndarray            # ваги критичності
    R: np.ndarray            # резерви
    d_real: np.ndarray       # реалізовані тривалості
    d_tab: np.ndarray        # табличні тривалості (грубі норми)
    d_ml: np.ndarray         # прогнозовані тривалості (імітація прогнозу ML)
    brygad: int = 3
    meta: dict = field(default_factory=dict)

    @property
    def n(self):
        return len(self.w)


def zgeneruvaty_epizod(nomer, n_posluh=8, brygad=3, zerno=BAZOVE_ZERNO):
    """Згенерувати епізод з номером `nomer` (детерміновано за зерном).

    d_real ~ Гамма(форма 3, масштаб 0,5) + 0,3 год;
    d_tab  = d_real · U(0,7; 1,3), округлено до 0,5 год (не менше 0,5 год);
    d_ml   = d_real · exp(N(0; 0,15)) – імітація прогнозу з логнормальною похибкою;
    R ~ U[2,5; 7] год;  ваги беруться з пулу послуг.
    """
    rng = np.random.default_rng(zerno + nomer)
    idx = np.sort(rng.choice(len(PUL_POSLUH), size=n_posluh, replace=False))
    w = np.array([PUL_POSLUH[i][1] for i in idx], dtype=int)
    nazvy = [PUL_POSLUH[i][0] for i in idx]

    d_real_h = rng.gamma(shape=3.0, scale=0.5, size=n_posluh) + 0.3
    d_tab_h = np.maximum(0.5, np.round(d_real_h * rng.uniform(0.7, 1.3, n_posluh) * 2) / 2)
    d_ml_h = d_real_h * np.exp(rng.normal(0.0, 0.15, n_posluh))
    R_h = rng.uniform(2.5, 7.0, n_posluh)

    def kroky(x):
        return np.maximum(1, np.round(np.asarray(x) * OD_NA_HOD)).astype(int)

    return Epizod(nomer=nomer, posluhy=[int(i) for i in idx], nazvy=nazvy, w=w,
                  R=kroky(R_h), d_real=kroky(d_real_h), d_tab=kroky(d_tab_h),
                  d_ml=kroky(d_ml_h), brygad=brygad)


def zgeneruvaty_nabir(kilkist=60, **kw):
    """Згенерувати перелік епізодів 0..kilkist-1."""
    return [zgeneruvaty_epizod(e, **kw) for e in range(kilkist)]
