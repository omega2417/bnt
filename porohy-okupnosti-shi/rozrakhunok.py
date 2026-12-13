#!/usr/bin/env python3
"""Головний скрипт розрахунків: відтворює таблиці 1–3 та рисунки 1–4 зі статті.

Поплавський К. О. Пороги окупності штучного інтелекту в закупівлях
малих і середніх підприємств.

Запуск:
    python rozrakhunok.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

KORENYJ = Path(__file__).resolve().parent
sys.path.insert(0, str(KORENYJ / "src"))

from porohy.model_vytrat import (
    bazovi_varianty, rozrakhuvaty_porohy, vartist_godynu,
    zavantazhyty_taryfy, zavantazhyty_zarplaty,
    zminni_vytrata, KURS_NBU,
)
from porohy.monte_karlo import symuliatsiia, chastka_perevahy, strok_okupnosti_masyvom
from porohy.kaplan_maier import mediana_okupnosti, chastka_ne_okuplenykh
from porohy.vizualizatsiia import (
    rys1_raincloud, rys2_zona_perevahy, rys3_monte_karlo, rys4_kaplan_maier,
)

DANI = KORENYJ / "dani"
REZULTATY = KORENYJ / "rezultaty"
FIG = KORENYJ / "fig"


def main() -> None:
    REZULTATY.mkdir(exist_ok=True)
    FIG.mkdir(exist_ok=True)

    print("=" * 70)
    print("ПОРОГИ ОКУПНОСТІ ШІ В ЗАКУПІВЛЯХ МСП — РОЗРАХУНКИ")
    print("=" * 70)

    # --- Завантаження даних ---
    df_taryfy = zavantazhyty_taryfy(DANI / "taryfy_modelei.csv")
    df_zarplaty = zavantazhyty_zarplaty(DANI / "zarplaty_mist.csv")

    print(f"\nЗавантажено {len(df_taryfy)} моделей від "
          f"{df_taryfy['postachalnyk'].nunique()} постачальників")
    print(f"Завантажено дані зарплат для {len(df_zarplaty)} міст")
    print(f"Курс НБУ: {KURS_NBU} грн/дол. США")

    # --- Вартість токенів (Рис. 1) ---
    print("\n" + "-" * 70)
    print("ВАРТІСТЬ ТОКЕНІВ НА ОДНУ ЗАЯВКУ")
    print("-" * 70)
    mediana_tok = df_taryfy["vartist_tokeniv"].median()
    print(f"Медіана вартості токенів: {mediana_tok:.2f} грн")
    print(f"Мінімум: {df_taryfy['vartist_tokeniv'].min():.2f} грн")
    print(f"Максимум: {df_taryfy['vartist_tokeniv'].max():.2f} грн")

    w_serednia = vartist_godynu(
        (df_zarplaty["zarplata_grn"] * df_zarplaty["kilkist_vakansii"]).sum()
        / df_zarplaty["kilkist_vakansii"].sum()
    )
    khv1 = w_serednia / 60
    n_deshevshykh = (df_taryfy["vartist_tokeniv"] < khv1).sum()
    print(f"\nМоделей дешевших за 1 хв праці ({khv1:.2f} грн): "
          f"{n_deshevshykh} з {len(df_taryfy)} ({100*n_deshevshykh/len(df_taryfy):.1f} %)")

    print("\nМедіани за постачальниками:")
    for prov, grp in df_taryfy.groupby("postachalnyk"):
        print(f"  {prov:12s}: {grp['vartist_tokeniv'].median():8.2f} грн")

    # --- Оплата праці ---
    print("\n" + "-" * 70)
    print("ОПЛАТА ПРАЦІ")
    print("-" * 70)
    print(f"Середньозважена ставка (Україна): {w_serednia:.2f} грн/год "
          f"({w_serednia/60:.2f} грн/хв)")
    print(f"Мінімальна (серед міст): {df_zarplaty['w'].min():.2f} грн/год "
          f"({df_zarplaty.loc[df_zarplaty['w'].idxmin(), 'misto']})")
    print(f"Максимальна (серед міст): {df_zarplaty['w'].max():.2f} грн/год "
          f"({df_zarplaty.loc[df_zarplaty['w'].idxmax(), 'misto']})")

    # --- Базові варіанти (Табл. 1) ---
    serednia_tretyna = df_taryfy.sort_values("vartist_tokeniv")
    n3 = len(serednia_tretyna) // 3
    serednia_tretyna = serednia_tretyna.iloc[n3:2*n3]
    mediana_sered_tret = serednia_tretyna["vartist_tokeniv"].median()
    a_B = mediana_sered_tret + 2.0

    varianty = bazovi_varianty(w_serednia, a_B=a_B)

    print("\n" + "-" * 70)
    print("ТАБЛИЦЯ 1. ВХІДНІ ПАРАМЕТРИ ПОРІВНЯННЯ ВАРІАНТІВ")
    print("-" * 70)
    print(f"{'Показник':30s} {'Чинний':>12s} {'Сервіс':>12s} {'Власне':>12s}")
    print("-" * 70)
    print(f"{'Разова інтеграція I, грн':30s} "
          f"{'0':>12s} {'12 000':>12s} {'60 000':>12s}")
    print(f"{'Постійні платежі F, грн/рік':30s} "
          f"{'0':>12s} {'12 000':>12s} {'24 000':>12s}")
    for k, var in varianty.items():
        pass
    print(f"{'Змінні без праці a, грн/зая':30s} "
          f"{'0,00':>12s} {'18,00':>12s} {a_B:>12.2f}")
    print(f"{'Час контролю t, хв/заявку':30s} "
          f"{'16':>12s} {'6':>12s} {'4':>12s}")
    v = {}
    for k, var in varianty.items():
        v[k] = zminni_vytrata(var.a, var.t, w_serednia)
    print(f"{'Змінні разом v, грн/заявку':30s} "
          f"{v['chynnyi']:>12.2f} {v['servis']:>12.2f} {v['vlasne']:>12.2f}")

    # --- Детерміновані пороги (Табл. 2) ---
    print("\n" + "-" * 70)
    print("ТАБЛИЦЯ 2. ПОРОГОВІ ОБСЯГИ ЗАЯВОК ЗА РІК")
    print("-" * 70)

    porohy = rozrakhuvaty_porohy(varianty, w_serednia)
    print(f"{'Сценарій':30s} {'w, грн/год':>10s} {'Серв>Чин':>10s} "
          f"{'Влас>Чин':>10s} {'Влас>Серв':>10s}")
    print("-" * 70)
    print(f"{'Базовий (Україна)':30s} {w_serednia:>10.2f} "
          f"{porohy['Q_s0']:>10,} {porohy['Q_b0']:>10,} {porohy['Q_bs']:>10,}".replace(",", " "))

    varianty_6khv = bazovi_varianty(w_serednia, a_B=a_B)
    varianty_6khv["vlasne"].t = 6
    por_6 = rozrakhuvaty_porohy(varianty_6khv, w_serednia)
    print(f"{'Контроль вл. рішення 6 хв':30s} {w_serednia:>10.2f} "
          f"{por_6['Q_s0']:>10,} {por_6['Q_b0']:>10,} {por_6['Q_bs']:>10,}".replace(",", " "))

    varianty_150 = bazovi_varianty(w_serednia, a_B=a_B)
    varianty_150["vlasne"].I = 90_000
    por_150 = rozrakhuvaty_porohy(varianty_150, w_serednia)
    print(f"{'Інтеграція вл. рішення +50%':30s} {w_serednia:>10.2f} "
          f"{por_150['Q_s0']:>10,} {por_150['Q_b0']:>10,} {por_150['Q_bs']:>10,}".replace(",", " "))

    varianty_24 = bazovi_varianty(w_serednia, a_B=a_B)
    varianty_24["servis"].a = 24.0
    por_24 = rozrakhuvaty_porohy(varianty_24, w_serednia)
    print(f"{'Тариф сервісу 24 грн/заявку':30s} {w_serednia:>10.2f} "
          f"{por_24['Q_s0']:>10,} {por_24['Q_b0']:>10,} {por_24['Q_bs']:>10,}".replace(",", " "))

    for _, row in df_zarplaty.iterrows():
        misto = row["misto"]
        w_m = row["w"]
        if misto in ("Київ", "Запоріжжя"):
            por_m = rozrakhuvaty_porohy(varianty, w_m)
            label = f"Ставка праці: {misto}"
            print(f"{label:30s} {w_m:>10.2f} "
                  f"{por_m['Q_s0']:>10,} {por_m['Q_b0']:>10,} {por_m['Q_bs']:>10,}".replace(",", " "))

    # --- Монте-Карло ---
    print("\n" + "-" * 70)
    print("МОНТЕ-КАРЛО: 20 000 ПРОГОНІВ")
    print("-" * 70)

    rez_mk = symuliatsiia(df_taryfy, df_zarplaty)
    print(f"Прогонів: {len(rez_mk):,}".replace(",", " "))

    Q_test = [1500, 3000, 5000]
    Q_diapazon = np.arange(500, 10_001, 50)
    df_chastka = chastka_perevahy(rez_mk, Q_diapazon)

    print("\nТАБЛИЦЯ 3. ІМОВІРНІСТЬ ПЕРЕВАГИ ТА СТРОК ОКУПНОСТІ")
    print("-" * 90)
    print(f"{'Q':>8s} {'Варіант':>16s} {'P(найдеш)':>10s} {'Мед.стр,міс':>12s} "
          f"{'Не ок.12м,%':>12s} {'Не ок.36м,%':>12s}")
    print("-" * 90)

    for Q in Q_test:
        for var, nazva in [("servis", "Сервіс"), ("vlasne", "Власне рішення")]:
            stroky = strok_okupnosti_masyvom(rez_mk, Q, var)
            med = mediana_okupnosti(stroky)
            ne12 = chastka_ne_okuplenykh(stroky, 12)
            ne36 = chastka_ne_okuplenykh(stroky, 36)

            row_ch = df_chastka[df_chastka["Q"] == Q]
            if len(row_ch) == 0:
                row_ch = df_chastka.iloc[(df_chastka["Q"] - Q).abs().argsort()[:1]]
            p = row_ch[f"p_{var}".replace("vlasne", "vlasne")].values[0]

            med_str = f"{med:.0f}" if med else ">36"
            print(f"{Q:>8,} {nazva:>16s} {p:>10.2f} {med_str:>12s} "
                  f"{100*ne12:>11.1f} {100*ne36:>11.1f}".replace(",", " "))

    # --- Збереження таблиць ---
    df_chastka.to_csv(REZULTATY / "kryvi_perevahy.csv", index=False)

    tabl_okupnosti = []
    for Q in Q_test:
        for var in ["servis", "vlasne"]:
            stroky = strok_okupnosti_masyvom(rez_mk, Q, var)
            med = mediana_okupnosti(stroky)
            ne12 = chastka_ne_okuplenykh(stroky, 12)
            ne36 = chastka_ne_okuplenykh(stroky, 36)
            tabl_okupnosti.append({
                "Q": Q, "variant": var,
                "mediana_mis": med, "ne_okupleno_12m": ne12, "ne_okupleno_36m": ne36,
            })
    pd.DataFrame(tabl_okupnosti).to_csv(REZULTATY / "strok_okupnosti.csv", index=False)

    # --- Рисунки ---
    print("\n" + "-" * 70)
    print("ПОБУДОВА РИСУНКІВ")
    print("-" * 70)

    rys1_raincloud(df_taryfy, w_serednia, FIG / "rys1_vartist_tokeniv.png")
    print("  Рис. 1 → fig/rys1_vartist_tokeniv.png")

    rys2_zona_perevahy(df_zarplaty, varianty, FIG / "rys2_zona_perevahy.png")
    print("  Рис. 2 → fig/rys2_zona_perevahy.png")

    rys3_monte_karlo(rez_mk, FIG / "rys3_monte_karlo.png")
    print("  Рис. 3 → fig/rys3_monte_karlo.png")

    rys4_kaplan_maier(rez_mk, FIG / "rys4_kaplan_maier.png")
    print("  Рис. 4 → fig/rys4_kaplan_maier.png")

    print("\n" + "=" * 70)
    print("РОЗРАХУНКИ ЗАВЕРШЕНО")
    print(f"Таблиці збережено в: {REZULTATY}")
    print(f"Рисунки збережено в: {FIG}")
    print("=" * 70)


if __name__ == "__main__":
    main()
