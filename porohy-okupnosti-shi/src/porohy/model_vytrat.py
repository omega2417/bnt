"""Модель порогових витрат: формули (1)–(4) зі статті."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

KURS_NBU: float = 45.2543
T_IN: int = 60_000
T_OUT: int = 4_000
H_HOSTING: float = 2.0
YESV: float = 0.22
NORMA_GODYN: float = 174.0


@dataclass
class Variant:
    nazva: str
    I: float  # разова інтеграція, грн
    F: float  # постійні платежі, грн/рік
    a: float  # змінні витрати без праці, грн/заявку
    t: float  # час контролю, хв/заявку


def vartist_tokeniv(p_in: float, p_out: float,
                    t_in: int = T_IN, t_out: int = T_OUT,
                    kurs: float = KURS_NBU) -> float:
    """Вартість токенів однієї заявки, грн (без хостингу). Формула (4) без h."""
    return (t_in * p_in + t_out * p_out) / 1_000_000 * kurs


def a_vlasne(p_in: float, p_out: float, h: float = H_HOSTING,
             t_in: int = T_IN, t_out: int = T_OUT,
             kurs: float = KURS_NBU) -> float:
    """Змінні витрати без праці для власного рішення, грн/заявку. Формула (4)."""
    return vartist_tokeniv(p_in, p_out, t_in, t_out, kurs) + h


def vartist_godynu(zarplata: float, yesv: float = YESV,
                   norma: float = NORMA_GODYN) -> float:
    """Повна вартість години праці, грн."""
    return zarplata * (1 + yesv) / norma


def zminni_vytrata(a_k: float, t_k: float, w: float) -> float:
    """Змінні витрати на одну заявку, грн. Формула (1)."""
    return a_k + w * t_k / 60


def sukupni_vytrata(I_k: float, F_k: float, v_k: float, Q: float) -> float:
    """Сукупні витрати першого року, грн. Формула (2)."""
    return I_k + F_k + Q * v_k


def porig(I_k: float, F_k: float, v_k: float,
          I_alt: float, F_alt: float, v_alt: float) -> int | None:
    """Пороговий обсяг заявок (формула (3), округлення вгору).

    Повертає None, якщо змінні витрати варіанта не менші за альтернативу.
    """
    delta_v = v_alt - v_k
    if delta_v <= 0:
        return None
    return math.ceil((I_k + F_k - I_alt - F_alt) / delta_v)


def strok_okupnosti_mis(I_k: float, F_k: float, v_0: float, v_k: float,
                        Q: float) -> float | None:
    """Строк окупності в місяцях: ⌈I_k / (Q·(v_0 − v_k)/12 − F_k/12)⌉."""
    misiachna_ekonomiia = Q * (v_0 - v_k) / 12 - F_k / 12
    if misiachna_ekonomiia <= 0:
        return None
    return math.ceil(I_k / misiachna_ekonomiia)


def bazovi_varianty(w: float, a_B: float = None,
                    p_in_med: float = None, p_out_med: float = None) -> dict[str, Variant]:
    """Три базові варіанти зі сценарними параметрами (табл. 1)."""
    if a_B is None:
        if p_in_med is not None and p_out_med is not None:
            a_B = a_vlasne(p_in_med, p_out_med)
        else:
            a_B = 9.29

    return {
        "chynnyi": Variant("Чинний процес", I=0, F=0, a=0, t=16),
        "servis": Variant("Зовнішній сервіс", I=12_000, F=12_000, a=18.0, t=6),
        "vlasne": Variant("Власне рішення", I=60_000, F=24_000, a=a_B, t=4),
    }


def rozrakhuvaty_porohy(varianty: dict[str, Variant], w: float) -> dict:
    """Обчислити змінні витрати та порогові обсяги."""
    v = {}
    for k, var in varianty.items():
        v[k] = zminni_vytrata(var.a, var.t, w)

    Q_s0 = porig(varianty["servis"].I, varianty["servis"].F, v["servis"],
                 varianty["chynnyi"].I, varianty["chynnyi"].F, v["chynnyi"])
    Q_b0 = porig(varianty["vlasne"].I, varianty["vlasne"].F, v["vlasne"],
                 varianty["chynnyi"].I, varianty["chynnyi"].F, v["chynnyi"])
    Q_bs = porig(varianty["vlasne"].I, varianty["vlasne"].F, v["vlasne"],
                 varianty["servis"].I, varianty["servis"].F, v["servis"])

    return {
        "v": v,
        "Q_s0": Q_s0,
        "Q_b0": Q_b0,
        "Q_bs": Q_bs,
    }


def zavantazhyty_taryfy(shliakh: str) -> pd.DataFrame:
    """Завантажити тарифи моделей із CSV."""
    df = pd.read_csv(shliakh)
    df["vartist_tokeniv"] = df.apply(
        lambda r: vartist_tokeniv(r["p_vkhid"], r["p_vykhid"]), axis=1)
    df["a_B"] = df["vartist_tokeniv"] + H_HOSTING
    return df


def zavantazhyty_zarplaty(shliakh: str) -> pd.DataFrame:
    """Завантажити дані зарплат по містах із CSV."""
    df = pd.read_csv(shliakh)
    df["w"] = df["zarplata_grn"].apply(vartist_godynu)
    return df
