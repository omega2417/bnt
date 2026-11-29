#!/usr/bin/env python3
"""Збір даних фірм і розрахунок Table 5, Table 6 та рядка kWh у Table 4 рукопису S1.

    python3 tools/sbe_firm_tables.py template дані_фірм.xlsx
        створює порожній шаблон збору даних (аркуші firms і shifts, словник, інструкція)

    python3 tools/sbe_firm_tables.py compute дані_фірм.xlsx [--delta 2] [--horizon 12]
        перевіряє дані (розд. S5) і друкує таблиці в чат у Markdown

    python3 tools/sbe_firm_tables.py compute дані_фірм.xlsx --doc рукопис.docx --out рукопис_new.docx
        те саме і вписує числа в копію рукопису

Що рахується. K_w — повна вартість прийнятої операції: (праця + сервіс ШІ + нагляд +
енергія + розподілені постійні витрати режиму) / операції, що пройшли перевірку якості.
ΔK = K_G − K_A і Δp = p_G − p_A стандартизовано за рівнем збоїв: зміни A і G діляться на
три групи за прогнозом ϕ, різниці всередині груп зважуються за кількістю операцій.
Інтервали — перцентильний кластерний бутстреп за фірмами.

Чого тут НЕМАЄ: оцінювача Callaway–Sant'Anna для поетапного впровадження (розд. 3.5) і
wild cluster bootstrap. Це описове порівняння режимів; для подання в журнал їх треба
дорахувати окремим пакетом (напр. csdid / differences), на тих самих даних.

Потрібні openpyxl (читання .xlsx) і python-docx (лише для --doc).
"""
import argparse
import datetime as dt
import random
import statistics as st
import sys

FIRM_COLS = [
    ("firm_id", "Псевдонім фірми (без назви й адреси)", "текст"),
    ("sector", "Сектор / вид діяльності", "текст"),
    ("size", "Розмір: micro або small", "micro / small"),
    ("employees", "Кількість працівників", "осіб"),
    ("region", "Область", "текст"),
    ("hours_per_month", "Планові години роботи процесу на місяць (H)", "год"),
    ("shifts_per_month", "Планова кількість змін на місяць", "змін"),
    ("setup_cost_A", "Разові витрати на запуск режиму A: інтеграція, налаштування, навчання", "грн"),
    ("setup_cost_G", "Разові витрати на запуск режиму G (повні, разом із тим, що взято з A)", "грн"),
    ("fixed_month_A", "Постійні щомісячні витрати режиму A (абонплата тощо)", "грн/міс"),
    ("fixed_month_G", "Постійні щомісячні витрати режиму G", "грн/міс"),
    ("backup_added", "Чи додано резервне живлення під час дослідження", "0 / 1"),
]
SHIFT_COLS = [
    ("firm_id", "Псевдонім фірми, як на аркуші firms", "текст"),
    ("shift_id", "Ідентифікатор зміни (унікальний у межах фірми)", "текст"),
    ("date", "Дата зміни", "РРРР-ММ-ДД"),
    ("mode", "Режим: U — звичайний, A — ШІ-асистент, G — ШІ-агент", "U / A / G"),
    ("shift_start", "Початок зміни", "РРРР-ММ-ДД ГГ:ХХ"),
    ("fc_time", "Час видачі прогнозу (має бути раніше за початок зміни)", "РРРР-ММ-ДД ГГ:ХХ"),
    ("phi_hat", "Прогноз годин збоїв у зміні", "год"),
    ("phi_actual", "Фактичні години збоїв у зміні (тривога + нестача живлення)", "год"),
    ("alert", "Чи була офіційна тривога під час зміни", "0 / 1"),
    ("D_hat", "Прогноз дефіциту енергії моделі (середній сценарій)", "кВт·год"),
    ("D_sched", "Дефіцит енергії за графіком, опублікованим напередодні", "кВт·год"),
    ("D_actual", "Фактичний дефіцит енергії: попит мінус мережа мінус резерв", "кВт·год"),
    ("N_ops", "Операції, строк яких минув у цій зміні", "шт"),
    ("Q_ops", "З них пройшли перевірку якості (без помилок і вчасно)", "шт"),
    ("C_labour", "Праця: виконання, перевірка, виправлення", "грн"),
    ("C_ai", "Плата за сервіс ШІ за використання", "грн"),
    ("C_superv", "Нагляд за агентом / асистентом", "грн"),
    ("C_energy", "Енергія: мережа і резерв (пальне, амортизація)", "грн"),
    ("paid_hours", "Оплачені людино-години", "год"),
    ("workers", "Працівників у зміні", "осіб"),
    ("downtime", "Незапланований простій", "год"),
    ("resume_to_first_min", "Від дозволу відновити роботу до першої прийнятої операції", "хв"),
    ("prot_break", "Обов'язкові захисні перерви (укриття)", "год"),
    ("prot_items_done", "Усі пункти протоколу захисту виконано (лише зміни з тривогою; порожньо = немає запису)", "0 / 1"),
    ("overtime", "Понаднормові години", "год"),
    ("incomplete", "Зміна з неповними даними", "0 / 1"),
]
EXAMPLE_PREFIX = "ПРИКЛАД"
NUM_SHIFT = [c for c, _, _ in SHIFT_COLS if c not in ("firm_id", "shift_id", "date", "mode", "shift_start", "fc_time")]
NUM_FIRM = ["employees", "hours_per_month", "shifts_per_month", "setup_cost_A", "setup_cost_G",
            "fixed_month_A", "fixed_month_G", "backup_added"]


# ---------- шаблон ----------

def make_template(path):
    from openpyxl import Workbook
    from openpyxl.comments import Comment
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    wb = Workbook()
    ws = wb.active
    ws.title = "Інструкція"
    lines = [
        "Шаблон збору даних для рукопису S1 (Table 5, Table 6, рядок kWh у Table 4)",
        "",
        "1. Аркуш firms: один рядок на фірму. Замість назви — псевдонім (firm_id).",
        "2. Аркуш shifts: один рядок на зміну кожної фірми. Не вносьте імен, маршрутів, адрес.",
        "3. Режим зміни: U — звичайний процес, A — ШІ-асистент, G — ШІ-агент.",
        "4. Витрати — у гривнях за зміну. Разові витрати на запуск режимів вносяться на аркуші firms;",
        "   скрипт сам розподілить їх на зміни (типово на 12 місяців).",
        "5. Порожня клітинка означає «немає запису», а не нуль. Нуль пишіть явно.",
        "6. prot_items_done заповнюйте лише для змін з тривогою (alert = 1).",
        f"7. Рядки, де firm_id починається з «{EXAMPLE_PREFIX}», — зразки; скрипт їх пропускає. Можна видалити.",
        "8. Опис кожного стовпчика — на аркуші «Словник» і в примітці до заголовка.",
        "",
        "Розрахунок: python3 sbe_firm_tables.py compute цей_файл.xlsx",
    ]
    for i, t in enumerate(lines, 1):
        ws.cell(i, 1, t)
    ws["A1"].font = Font(bold=True, size=13)
    ws.column_dimensions["A"].width = 110

    head = PatternFill("solid", fgColor="DDE7F3")
    for name, cols in (("firms", FIRM_COLS), ("shifts", SHIFT_COLS)):
        s = wb.create_sheet(name)
        for j, (c, desc, unit) in enumerate(cols, 1):
            cell = s.cell(1, j, c)
            cell.font, cell.fill = Font(bold=True), head
            cell.alignment = Alignment(horizontal="center")
            cell.comment = Comment(f"{desc}. Одиниця: {unit}", "S1")
            s.column_dimensions[cell.column_letter].width = max(12, len(c) + 4)
        s.freeze_panes = "A2"
    f, s = wb["firms"], wb["shifts"]
    f.append([f"{EXAMPLE_PREFIX}-1", "ремонт техніки", "micro", 8, "Київська", 176, 22, 30000, 60000, 1500, 4000, 0])
    s.append([f"{EXAMPLE_PREFIX}-1", "s001", "2027-02-01", "A", "2027-02-01 09:00", "2027-01-31 20:00",
              1.5, 2.0, 1, 3.0, 2.0, 3.5, 40, 36, 4200, 60, 300, 250, 24, 3, 1.0, 20, 0.75, 1, 0.5, 0])
    for sheet, col, formula in ((f, "C", '"micro,small"'), (f, "L", '"0,1"'), (s, "D", '"U,A,G"'),
                                (s, "I", '"0,1"'), (s, "X", '"0,1"'), (s, "Z", '"0,1"')):
        dv = DataValidation(type="list", formula1=formula, allow_blank=True)
        dv.error, dv.showErrorMessage = "Виберіть значення зі списку", True
        sheet.add_data_validation(dv)
        dv.add(f"{col}2:{col}20000")
    d = wb.create_sheet("Словник")
    d.append(["Аркуш", "Стовпчик", "Що вносити", "Одиниця"])
    for name, cols in (("firms", FIRM_COLS), ("shifts", SHIFT_COLS)):
        for c, desc, unit in cols:
            d.append([name, c, desc, unit])
    for c in d[1]:
        c.font, c.fill = Font(bold=True), head
    for col, w in zip("ABCD", (10, 22, 90, 20)):
        d.column_dimensions[col].width = w
    wb.save(path)
    print(f"Шаблон створено: {path}")


# ---------- читання й перевірки ----------

def _num(v):
    if v is None or v == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _time(v):
    if isinstance(v, dt.datetime):
        return v
    if isinstance(v, dt.date):
        return dt.datetime.combine(v, dt.time())
    try:
        return dt.datetime.fromisoformat(str(v).strip())
    except ValueError:
        return None


def read_data(path):
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True, read_only=True)
    out = {}
    for name, cols in (("firms", FIRM_COLS), ("shifts", SHIFT_COLS)):
        if name not in wb.sheetnames:
            sys.exit(f"У файлі немає аркуша «{name}».")
        rows = wb[name].iter_rows(values_only=True)
        header = [str(h).strip() if h is not None else "" for h in next(rows)]
        missing = [c for c, _, _ in cols if c not in header]
        if missing:
            sys.exit(f"Аркуш «{name}»: бракує стовпчиків {', '.join(missing)}.")
        recs = []
        for r in rows:
            q = dict(zip(header, r))
            fid = str(q.get("firm_id") or "").strip()
            if fid and not fid.startswith(EXAMPLE_PREFIX):
                q["firm_id"] = fid
                recs.append(q)
        out[name] = recs
    firms = {}
    for q in out["firms"]:
        for c in NUM_FIRM:
            q[c] = _num(q[c])
        firms[q["firm_id"]] = q
    shifts = out["shifts"]
    for q in shifts:
        for c in NUM_SHIFT:
            q[c] = _num(q[c])
        q["mode"] = str(q["mode"] or "").strip().upper()
        q["shift_start"], q["fc_time"] = _time(q["shift_start"]), _time(q["fc_time"])
        q["date"] = _time(q["date"])
    return firms, shifts


def check_data(firms, shifts):
    """Перевірки з розд. S5. Повертає (проблеми, що блокують; попередження)."""
    bad, warn = [], []
    if not shifts:
        bad.append("Аркуш shifts порожній (рядки-зразки не враховуються).")
        return bad, warn
    orphan = sorted({q["firm_id"] for q in shifts if q["firm_id"] not in firms})
    if orphan:
        bad.append(f"Зміни без запису фірми на аркуші firms: {', '.join(orphan)}.")
    wrong = sum(q["mode"] not in ("U", "A", "G") for q in shifts)
    if wrong:
        bad.append(f"Змін із режимом не U/A/G: {wrong}.")
    seen, dup = set(), 0
    for q in shifts:
        k = (q["firm_id"], str(q["shift_id"]))
        dup += k in seen
        seen.add(k)
    if dup:
        bad.append(f"Повторів (firm_id, shift_id): {dup}.")
    late = sum(1 for q in shifts if q["fc_time"] and q["shift_start"] and q["fc_time"] >= q["shift_start"])
    if late:
        warn.append(f"Прогноз видано не раніше за початок зміни: {late} змін.")
    over = sum(1 for q in shifts if q["N_ops"] is not None and q["Q_ops"] is not None and q["Q_ops"] > q["N_ops"])
    if over:
        bad.append(f"Q_ops більше за N_ops: {over} змін.")
    for c in ("N_ops", "Q_ops", "C_labour", "paid_hours"):
        n = sum(q[c] is None for q in shifts)
        if n:
            warn.append(f"Порожнє {c}: {n} змін (у розрахунок вартості не ввійдуть).")
    zero = sum(1 for q in shifts if q["Q_ops"] == 0)
    if zero:
        warn.append(f"Змін без жодної прийнятої операції: {zero} (витрати лишаються в чисельнику).")
    for m in "UAG":
        al = [q for q in shifts if q["mode"] == m and q["alert"] == 1]
        miss = sum(q["prot_items_done"] is None for q in al)
        if al and miss:
            warn.append(f"Режим {m}: немає запису протоколу у {miss} із {len(al)} змін з тривогою.")
    unit = [(_var(q) / q["Q_ops"]) for q in shifts if _var(q) is not None and q["Q_ops"]]
    if len(unit) >= 20:
        med = st.median(unit)
        out = sum(u > 5 * med for u in unit)
        if out:
            warn.append(f"Викиди вартості операції (понад 5 медіан): {out} змін — перевірте подвійний облік.")
    for fid, f in firms.items():
        for c in ("hours_per_month", "shifts_per_month"):
            if not f[c]:
                bad.append(f"Фірма {fid}: не заповнено {c}.")
    return bad, warn


# ---------- розрахунок ----------

def _var(q):
    parts = [q["C_labour"], q["C_ai"], q["C_superv"], q["C_energy"]]
    if q["C_labour"] is None:
        return None
    return sum(p or 0.0 for p in parts)


def _fixed_month(f, mode, horizon):
    if mode == "U":
        return 0.0
    return (f[f"setup_cost_{mode}"] or 0.0) / horizon + (f[f"fixed_month_{mode}"] or 0.0)


def _cost(q, firms, horizon):
    v = _var(q)
    if v is None:
        return None
    f = firms[q["firm_id"]]
    return v + _fixed_month(f, q["mode"], horizon) / f["shifts_per_month"]


def usable(shifts):
    return [q for q in shifts if _var(q) is not None and q["N_ops"] is not None and q["Q_ops"] is not None]


def K(rows, firms, horizon):
    q_ops = sum(q["Q_ops"] for q in rows)
    return sum(_cost(q, firms, horizon) for q in rows) / q_ops if q_ops else None


def P(rows):
    n = sum(q["N_ops"] for q in rows)
    return sum(q["Q_ops"] for q in rows) / n if n else None


def strata_cuts(rows, key):
    vals = sorted(q[key] for q in rows if q[key] is not None)
    if len(vals) < 6:
        return None
    return vals[len(vals) // 3], vals[2 * len(vals) // 3]


def _stratum(q, key, cuts):
    v = q[key]
    if cuts is None or v is None:
        return 0
    return 0 if v <= cuts[0] else (1 if v <= cuts[1] else 2)


def contrast(rows, firms, horizon, key="phi_hat", cuts="auto"):
    """Стандартизовані за збоями ΔK = K_G − K_A і Δp = p_G − p_A. None, якщо бракує даних."""
    ag = [q for q in rows if q["mode"] in "AG"]
    if cuts == "auto":
        cuts = strata_cuts(ag, key)
    by = {}
    for q in ag:
        by.setdefault(_stratum(q, key, cuts), {"A": [], "G": []})[q["mode"]].append(q)
    dk = dp = w_sum = 0.0
    for g in by.values():
        ka, kg = K(g["A"], firms, horizon), K(g["G"], firms, horizon)
        pa, pg = P(g["A"]), P(g["G"])
        if None in (ka, kg, pa, pg):
            continue
        w = sum(q["Q_ops"] for q in g["A"] + g["G"])
        dk, dp, w_sum = dk + w * (kg - ka), dp + w * (pg - pa), w_sum + w
    return (dk / w_sum, dp / w_sum) if w_sum else None


def bootstrap(rows, firms, horizon, key="phi_hat", reps=2000, seed=20261129):
    """Перцентильні 95% інтервали для ΔK і Δp: бутстреп кластерами-фірмами."""
    ids = sorted({q["firm_id"] for q in rows})
    if len(ids) < 2:
        return None
    by = {i: [q for q in rows if q["firm_id"] == i] for i in ids}
    cuts = strata_cuts([q for q in rows if q["mode"] in "AG"], key)
    rnd, dks, dps = random.Random(seed), [], []
    for _ in range(reps):
        sample = [q for i in rnd.choices(ids, k=len(ids)) for q in by[i]]
        c = contrast(sample, firms, horizon, key, cuts)
        if c:
            dks.append(c[0])
            dps.append(c[1])
    if len(dks) < reps * 0.5:
        return None
    pct = lambda v, p: sorted(v)[min(len(v) - 1, int(p * len(v)))]
    return (pct(dks, .025), pct(dks, .975)), (pct(dps, .025), pct(dps, .975))


def ols(xs, ys):
    n = len(xs)
    if n < 3 or len(set(xs)) < 2:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return my - b * mx, b


def break_even(rows, firms, horizon):
    """V* з рівн. (3) за середнього прогнозу збоїв; None, якщо делегування не дає змінної економії."""
    fit = {}
    for m in "AG":
        pts = [(q["phi_hat"], _var(q) / q["N_ops"]) for q in rows
               if q["mode"] == m and q["phi_hat"] is not None and q["N_ops"]]
        fit[m] = ols(*zip(*pts)) if pts else None
    if not fit["A"] or not fit["G"]:
        return None
    ids = sorted({q["firm_id"] for q in rows if q["mode"] == "G"})
    if not ids:
        return None
    dF = st.mean(_fixed_month(firms[i], "G", horizon) - _fixed_month(firms[i], "A", horizon) for i in ids)
    H = st.mean(firms[i]["hours_per_month"] for i in ids)
    phi = st.mean(q["phi_hat"] for q in rows if q["mode"] in "AG" and q["phi_hat"] is not None)
    saving = (fit["A"][0] - fit["G"][0]) + (fit["A"][1] - fit["G"][1]) * phi
    return dict(phi=phi, saving=saving, dF=dF, H=H, v=dF / (H * saving) if saving > 0 and dF > 0 else None)


def mean_of(rows, col):
    v = [q[col] for q in rows if q[col] is not None]
    return st.mean(v) if v else None


def kwh_row(shifts):
    """MAE дефіциту енергії: модель, середнє попередніх 20 змін фірми, опублікований графік."""
    hist, err = {}, {"model": [], "freq": [], "sched": []}
    incomplete = 0
    for q in sorted((q for q in shifts if q["date"]), key=lambda q: (q["firm_id"], q["date"])):
        y = q["D_actual"]
        if y is None or q["D_hat"] is None:
            incomplete += 1
            continue
        h = hist.setdefault(q["firm_id"], [])
        if len(h) >= 5:
            err["model"].append(abs(q["D_hat"] - y))
            err["freq"].append(abs(st.mean(h[-20:]) - y))
            if q["D_sched"] is not None:
                err["sched"].append(abs(q["D_sched"] - y))
        h.append(y)
    return {k: (st.mean(v) if v else None) for k, v in err.items()}, len(err["model"]), incomplete


# ---------- оформлення ----------

def fmt(v, d=2, unit=""):
    return "n.a." if v is None else f"{v:,.{d}f}{unit}".replace(",", " ").replace("-", "−")


def ci(point, interval, d=2, scale=1.0):
    if point is None:
        return "n.a."
    if interval is None:
        return f"{fmt(point * scale, d)} [n.a.]"
    return f"{fmt(point * scale, d)} [{fmt(interval[0] * scale, d)}; {fmt(interval[1] * scale, d)}]"


def diff(rows_by, func, d=2):
    a, g = func(rows_by["A"]), func(rows_by["G"])
    return "n.a." if a is None or g is None else fmt(g - a, d)


def build_tables(firms, shifts, horizon, delta):
    rows = usable(shifts)
    by = {m: [q for q in rows if q["mode"] == m] for m in "UAG"}
    allby = {m: [q for q in shifts if q["mode"] == m] for m in "UAG"}
    main, boot = contrast(rows, firms, horizon), bootstrap(rows, firms, horizon)
    dk, dp = main if main else (None, None)
    ck, cp = boot if boot else (None, None)

    def compliance(m):
        al = [q for q in allby[m] if q["alert"] == 1]
        rec = [q for q in al if q["prot_items_done"] is not None]
        if not rec:
            return None, "n.a."
        done = sum(q["prot_items_done"] == 1 for q in rec)
        return done / len(rec), f"{100 * done / len(rec):.1f} ({done} / {len(rec)}; {len(al) - len(rec)})"

    def overtime(r):
        w = sum(q["workers"] or 0 for q in r if q["overtime"] is not None)
        return sum(q["overtime"] for q in r if q["overtime"] is not None) / w if w else None

    def prod(r):
        h = sum(q["paid_hours"] or 0 for q in r)
        return sum(q["Q_ops"] for q in r) / h if h else None

    comp = {m: compliance(m) for m in "UAG"}
    be = break_even(rows, firms, horizon)
    counts = {m: f"{len({q['firm_id'] for q in by[m]})} / {len(by[m])} / {int(sum(q['N_ops'] for q in by[m]))}"
              for m in "UAG"}
    t5 = [
        ["Full cost per accepted operation, UAH"] + [fmt(K(by[m], firms, horizon)) for m in "UAG"] + [ci(dk, ck)],
        ["Quality share"] + [fmt(P(by[m]), 3) for m in "UAG"] + [ci(dp, cp, 1, 100.0) + " p.p."],
        ["Accepted operations per paid person-hour"] + [fmt(prod(by[m])) for m in "UAG"] + [diff(by, prod)],
        ["Unplanned downtime, hours per shift"] + [fmt(mean_of(allby[m], "downtime")) for m in "UAG"]
        + [diff(allby, lambda r: mean_of(r, "downtime"))],
        ["Time to first accepted operation after resumption, min"]
        + [fmt(mean_of(allby[m], "resume_to_first_min"), 1) for m in "UAG"]
        + [diff(allby, lambda r: mean_of(r, "resume_to_first_min"), 1)],
        ["Protective-break time, hours per shift"] + [fmt(mean_of(allby[m], "prot_break")) for m in "UAG"] + ["—"],
        ["Protocol compliance, % (n / N; missing)"] + [comp[m][1] for m in "UAG"]
        + ["n.a." if None in (comp["A"][0], comp["G"][0]) else fmt(100 * (comp["G"][0] - comp["A"][0]), 1) + " p.p."],
        ["Overtime hours per worker-shift"] + [fmt(overtime(allby[m])) for m in "UAG"] + [diff(allby, overtime)],
        ["Break-even volume , operations per hour", "—", "—", "—",
         "n.a." if not be else (fmt(be["v"], 1) if be["v"] else "not defined (no variable saving)")],
        ["Firms / shifts / operations"] + [counts[m] for m in "UAG"] + [""],
    ]

    def row6(subset, key="phi_hat", h=horizon):
        c, b = contrast(subset, firms, h, key), bootstrap(subset, firms, h, key)
        return ci(c[0] if c else None, b[0] if b else None)

    sectors = sorted({firms[q["firm_id"]]["sector"] or "?" for q in rows})
    loo = [contrast([q for q in rows if (firms[q["firm_id"]]["sector"] or "?") != s], firms, horizon) for s in sectors]
    loo = [c[0] for c in loo if c]
    alt = [h for h in (6, 24) if h != horizon]
    t6 = [
        [f"Allocation horizon {' / '.join(map(str, alt))} months", " / ".join(row6(rows, h=h) for h in alt)],
        ["Excluding incomplete shifts", row6([q for q in rows if q["incomplete"] != 1])],
        ["Actual instead of forecast disruption", row6(rows, key="phi_actual")],
        ["Excluding firms adding backup capacity", row6([q for q in rows if firms[q["firm_id"]]["backup_added"] != 1])],
        ["Leave one sector out", f"{fmt(min(loo))} to {fmt(max(loo))} ({len(sectors)} sectors)"
         if len(sectors) > 1 and loo else "n.a. (one sector)"],
    ]
    kwh, n_kwh, inc_kwh = kwh_row(shifts)
    t4 = ["Energy deficit", fmt(kwh["model"]), fmt(kwh["freq"]), fmt(kwh["sched"]), str(inc_kwh)]
    note = (f"Firms: {len({q['firm_id'] for q in rows})}; period "
            f"{min(q['date'] for q in rows if q['date']):%d.%m.%Y}–{max(q['date'] for q in rows if q['date']):%d.%m.%Y}; "
            f"allocation horizon {horizon} months; ΔK and Δp standardised over terciles of forecast disruption; "
            f"95% CI from a firm-cluster percentile bootstrap (2,000 replications)"
            + (f"; δ = {delta} percentage points" if delta is not None else "") + ". Descriptive comparison of modes; "
            "staggered-adoption (Callaway–Sant’Anna) estimates and wild cluster bootstrap not included.")
    verdict = None
    if delta is not None and ck and cp:
        ok = ck[1] < 0 and cp[0] * 100 > -delta
        adm = comp["G"][0] is None or comp["U"][0] is None or comp["G"][0] >= comp["U"][0]
        verdict = ("G переважає A за правилом розд. 3.6" if ok else "G не переважає A за правилом розд. 3.6") + \
                  ("" if adm else "; до того ж G недопустимий: дотримання протоколу нижче, ніж у U")
    return dict(t5=t5, t6=t6, t4=t4, note=note, n_kwh=n_kwh, verdict=verdict, be=be)


def md(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def write_doc(src, dst, res):
    import docx
    d = docx.Document(src)

    def setcell(c, text):
        p = c.paragraphs[0]
        if p.runs:
            p.runs[0].text = text
            for r in p.runs[1:]:
                r.text = ""
        else:
            p.add_run(text)

    def table(first, ncols):
        for t in d.tables:
            if t.cell(0, 0).text.strip().startswith(first) and len(t.columns) == ncols:
                return t
        sys.exit(f"У рукописі не знайдено таблицю «{first}…» з {ncols} стовпчиками.")

    t5 = table("Outcome", 5)
    for r, new in zip(t5.rows[1:], res["t5"]):
        for c, v in zip(r.cells[1:], new[1:]):
            setcell(c, v)
    t6 = table("Change in assumption", 3)
    for r, new in zip(t6.rows[1:], res["t6"]):
        setcell(r.cells[0], new[0])
        setcell(r.cells[2], new[1])
    t4 = table("Target", 6)
    row = [r for r in t4.rows if r.cells[0].text.strip() == "Energy deficit"]
    if row:
        for c, v in zip(row[0].cells[2:], res["t4"][1:]):
            setcell(c, v)
    for p in d.paragraphs:
        if p.text.startswith("Note: {{period"):
            for r in p.runs[1:]:
                r.text = ""
            p.runs[0].text = "Note: " + res["note"]
    d.save(dst)


def compute(a):
    firms, shifts = read_data(a.data)
    bad, warn = check_data(firms, shifts)
    print(f"# Розрахунок таблиць із `{a.data}`\n\n## Перевірки даних (розд. S5)\n")
    print(f"Фірм: {len(firms)}; змін: {len(shifts)}.\n")
    for x in bad:
        print(f"- ПОМИЛКА: {x}")
    for x in warn:
        print(f"- Увага: {x}")
    if not bad and not warn:
        print("Зауважень немає.")
    if bad:
        print("\nТаблиці не пораховано: спершу виправте помилки.")
        return 2
    modes = {q["mode"] for q in usable(shifts)}
    if not {"A", "G"} <= modes:
        print("\nТаблиці не пораховано: потрібні зміни і в режимі A, і в режимі G.")
        return 2
    res = build_tables(firms, shifts, a.horizon, a.delta)
    n_firms = len({q["firm_id"] for q in shifts})
    if n_firms < 10:
        print(f"\nУвага: лише {n_firms} фірм — кластерні інтервали з такою кількістю кластерів ненадійні.")
    print("\n## Table 5 Outcomes by operating mode\n")
    print(md(["Outcome", "U", "A", "G", "G − A [95% CI]"], res["t5"]))
    print(f"\nNote: {res['note']}")
    if res["be"]:
        b = res["be"]
        print(f"\nV*: ϕ = {fmt(b['phi'])} год, змінна економія {fmt(b['saving'])} грн/операцію, "
              f"F_G − F_A = {fmt(b['dF'], 0)} грн/міс, H = {fmt(b['H'], 0)} год/міс.")
    if res["verdict"]:
        print(f"\nВисновок за правилом рішення: {res['verdict']}.")
    print("\n## Table 6 Robustness checks for ΔK\n")
    print(md(["Change in assumption", "ΔK [95% CI]"], res["t6"]))
    print(f"\n## Table 4, рядок Energy deficit (MAE, kWh; {res['n_kwh']} змін)\n")
    print(md(["Target", "Model", "Historical frequency", "Published schedule", "Shifts with incomplete data"],
             [res["t4"]]))
    if a.doc:
        out = a.out or a.doc.replace(".docx", "_filled.docx")
        write_doc(a.doc, out, res)
        print(f"\nЧисла вписано в рукопис: {out}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Шаблон збору даних фірм і розрахунок Table 5–6 рукопису S1.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("template", help="створити порожній шаблон .xlsx")
    t.add_argument("path")
    c = sub.add_parser("compute", help="перевірити дані й порахувати таблиці")
    c.add_argument("data", help="заповнений шаблон .xlsx")
    c.add_argument("--horizon", type=int, default=12, help="на скільки місяців розподіляти разові витрати (типово 12)")
    c.add_argument("--delta", type=float, help="межа не-гіршості якості δ, в.п. (для правила рішення)")
    c.add_argument("--doc", help="рукопис .docx, у копію якого вписати числа")
    c.add_argument("--out", help="куди зберегти заповнений рукопис")
    a = ap.parse_args()
    if a.cmd == "template":
        make_template(a.path)
        return 0
    return compute(a)


if __name__ == "__main__":
    sys.exit(main())
