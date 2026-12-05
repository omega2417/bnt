"""Запуск усього проекту однією командою:  python zapusk.py

Виконує обчислювальний експеримент, зберігає таблиці (rezultaty/tablyci) і
рисунки (rezultaty/rysunky) та друкує зведені результати.
"""
import matplotlib

matplotlib.use("Agg")

import pandas as pd

from vidnovlennia.eksperyment import zapustyty_vse
from vidnovlennia.rysunky import pobuduvaty_vsi


def main():
    rez = zapustyty_vse()
    pobuduvaty_vsi(rez)
    pd.set_option("display.width", 200, "display.max_columns", 20)
    print("\nЗведена таблиця (середні за епізодами, оцінювання за реалізованими тривалостями):")
    print(rez["zvedena"].round(2).to_string(index=False))
    print("\nПопарне порівняння зваженої кількості порушень з умовою У2:")
    print(rez["poparne"].round(2).to_string(index=False))
    k = rez["konflikty"]
    print(f"\nНедопустимих епізодів (жорсткі зобов'язання): {int(k.nedopustymyi.sum())} з {len(k)}")
    print("Розміри мінімальних конфліктних наборів:",
          k[k.nedopustymyi].rozmir.value_counts().sort_index().to_dict())
    c = rez["chutlyvist"]
    print(f"Чутливість до ваг: множина порушень збереглася у {100 * c.mnozhyna_zberezhena.mean():.1f} % збурень")
    print("\nРисунки: rezultaty/rysunky,  таблиці: rezultaty/tablyci")


if __name__ == "__main__":
    main()
