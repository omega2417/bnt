#!/usr/bin/env python3
"""Пошук на GitHub матеріалів для рукопису S1
«Small Firm Resilience in Wartime Ukraine: AI Delegation, Worker Protection
and Power Outages».

Скрипт розрахований на запуск із чату: нічого не питає, друкує результат
у Markdown (таблиці з посиланнями) у стандартний вивід.

Приклади:
    python3 tools/sbe_github_search.py                 # усі теми
    python3 tools/sbe_github_search.py --list          # перелік тем
    python3 tools/sbe_github_search.py -t alerts outages
    python3 tools/sbe_github_search.py -q "графік відключень api" -n 15
    python3 tools/sbe_github_search.py -t did --code   # пошук у коді
    python3 tools/sbe_github_search.py --gaps          # дані під незаповнені таблиці
    python3 tools/sbe_github_search.py -g t4-kwh t5-cost --since 2024-01-01
    python3 tools/sbe_github_search.py --doc рукопис.docx    # прогалини з рукопису + пошук
    python3 tools/sbe_github_search.py --doc рукопис.docx --report-only
    python3 tools/sbe_github_search.py --firms         # підприємства з відкритими даними
    python3 tools/sbe_github_search.py -f ua-registry ua-finance -n 10

Доступ до GitHub: спершу `gh api` (якщо gh встановлено), інакше REST API
напряму; токен береться з GITHUB_TOKEN / GH_TOKEN (без токена ліміт нижчий,
а пошук у коді недоступний). Потрібна лише стандартна бібліотека Python 3.8+.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

# Теми відповідають прогалинам і методам рукопису (розд. 3.3–3.6, ESM S3).
TOPICS = {
    "alerts": (
        "Повітряні тривоги: дані та API (змінні I, prot_break)",
        ["ukraine air raid alerts dataset",
         "ukraine air alert api",
         "повітряна тривога"],
    ),
    "outages": (
        "Відключення електроенергії: графіки та факт (outage_actual, D_hat)",
        ["ukraine power outage schedule",
         "графік відключень",
         "dtek outage"],
    ),
    "forecast": (
        "Прогноз перерв і дефіциту енергії (рівн. 4–5)",
        ["air raid alert prediction ukraine",
         "power outage forecasting machine learning",
         "battery backup load scheduling outage"],
    ),
    "validation": (
        "Валідація прогнозу: Brier score, калібрування, rolling origin",
        ["brier score calibration",
         "rolling origin forecast evaluation"],
    ),
    "did": (
        "Поетапне впровадження: Callaway–Sant'Anna (розд. 3.5)",
        ["callaway sant'anna difference-in-differences",
         "staggered difference-in-differences event study"],
    ),
    "bootstrap": (
        "Кластерний і wild cluster bootstrap (розд. 3.6)",
        ["wild cluster bootstrap",
         "non-inferiority margin confidence interval"],
    ),
    "agents": (
        "ШІ-агент проти ШІ-асистента в операціях малого бізнесу (режими A, G)",
        ["ai agent order management small business",
         "llm agent human-in-the-loop approval customer messages",
         "ai agent cost evaluation supervision"],
    ),
    "sme": (
        "МСП: стійкість, впровадження ШІ, дані про бізнес України",
        ["sme ai adoption",
         "small business digitalization survey",
         "ukraine business war impact data"],
    ),
}

# Незаповнені місця рукопису (v0.4) -> запити для пошуку даних саме під них.
# Формат: код: (таблиця й рядок, яка змінна потрібна, запити, ключові слова релевантності).
GAPS = {
    "t4-hours": (
        "Table 4 · Energy-deficit duration, MAE hours",
        "архів графіків відключень: опублікований напередодні й підсумковий",
        ["outage-data-ua",
         "графік відключень",
         "ukraine power outage schedule data"],
        ["outage", "відключен", "blackout", "schedule", "графік"],
    ),
    "t4-kwh": (
        "Table 4 · Energy deficit, MAE kWh",
        "погодинне навантаження малої фірми d_t (кВт·год), резерв r_t",
        ["commercial building hourly load profile dataset",
         "small business electricity consumption smart meter data",
         "office electricity load hourly dataset",
         "споживання електроенергії погодинно дані"],
        ["load", "consumption", "smart meter", "electricity", "kwh", "споживання", "навантаження"],
    ),
    "t4-backup": (
        "Table 4 / C_energy · резервне живлення",
        "час роботи резерву, витрата пального генератора, ємність батарей",
        ["generator fuel consumption calculator",
         "battery backup runtime ups inverter sizing",
         "ecoflow OR bluetti power station monitoring"],
        ["generator", "battery", "backup", "ups", "inverter", "runtime", "fuel", "power station"],
    ),
    "t5-cost": (
        "Table 5 · Full cost per accepted operation; operations per paid person-hour",
        "час і вартість обробки замовлення: праця, сервіс ШІ, нагляд, виправлення",
        ["order processing time dataset",
         "customer support handling time dataset",
         "llm agent cost per task benchmark",
         "ai agent human review time study"],
        ["order", "handling time", "processing time", "cost per", "ticket", "review time", "benchmark"],
    ),
    "t5-quality": (
        "Table 5 · Quality share p_w",
        "частка замовлень без помилок і вчасно, за режимами U/A/G",
        ["on-time delivery order dataset",
         "ai agent customer service error rate evaluation",
         "llm agent task success rate human baseline"],
        ["on-time", "order", "error rate", "success rate", "accuracy", "evaluation", "quality"],
    ),
    "t5-field": (
        "Table 5 · стовпчики U / A / G (ефект асистента й агента)",
        "польові дані або пакети відтворення: ШІ-асистент проти агента в роботі",
        ["generative ai at work replication",
         "ai assistant productivity field experiment data",
         "ai agent vs copilot productivity experiment",
         "human-ai delegation experiment data"],
        ["replication", "experiment", "field", "productivity", "delegation", "rct"],
    ),
    "t5-downtime": (
        "Table 5 · Unplanned downtime; time to first accepted operation; protective-break time",
        "простій і відновлення роботи фірм після тривог і відключень",
        ["air raid alert duration statistics ukraine",
         "business downtime power outage cost data",
         "тривалість повітряних тривог статистика"],
        ["alert", "alarm", "siren", "downtime", "outage", "тривог", "простій"],
    ),
    "t5-protect": (
        "Table 5 · Protocol compliance; overtime hours",
        "виконання протоколу захисту в змінах із тривогою; понаднормові",
        ["shelter ukraine dataset",
         "укриття дані",
         "employee timesheet overtime shift dataset",
         "workplace safety compliance checklist data"],
        ["shelter", "укритт", "timesheet", "overtime", "shift", "compliance", "safety"],
    ),
    "t5-prices": (
        "Table 5 / S6 · ціни для вартості операції (не дані фірм)",
        "зарплата, ціна електроенергії, тарифи сервісів ШІ",
        ["ukraine electricity price day-ahead market data",
         "ukraine wage statistics dataset",
         "llm api pricing comparison",
         "ukrstat OR держстат data"],
        ["price", "pricing", "wage", "salary", "tariff", "ukrstat", "держстат", "зарплат", "ціна"],
    ),
    "sample": (
        "Розд. 3.1 · вибірка {{N firms}}, {{sectors}}",
        "реєстри та відкриті дані про малі підприємства України",
        ["ukraine company registry open data",
         "єдр відкриті дані",
         "prozorro small business data",
         "opendatabot OR youcontrol api"],
        ["registry", "реєстр", "єдр", "edr", "company", "companies", "prozorro", "open data", "підприємств"],
    ),
}
# Table 6 (стійкість ΔK) окремих джерел не має: вона рахується з тих самих
# журналів фірм, що й Table 5.

# Підприємства з відкритими даними: де взяти фірми для вибірки і приклади журналів операцій.
# Формат як у GAPS. Реєстри допомагають відібрати й запросити фірми; іноземні журнали
# замовлень годяться лише для перевірки розрахункових скриптів, не для Table 5.
FIRMS = {
    "ua-registry": (
        "Україна · реєстр підприємств (ЄДР, ФОП)",
        "перелік фірм за регіоном і КВЕД для відбору та запрошення",
        ["ukraine company registry open data",
         "edr data.gov.ua",
         "єдр",
         "opendatabot"],
        ["єдр", "edr", "registry", "реєстр", "opendatabot", "data.gov.ua", "company", "companies"],
    ),
    "ua-finance": (
        "Україна · фінансова звітність і розмір підприємств",
        "дохід, чисельність, активи — критерій мікро/мале підприємство",
        ["ukraine companies financial statements open data",
         "фінансова звітність підприємств",
         "ukrstat"],
        ["фінанс", "звітн", "ukrstat", "держстат", "дпс", "ukrainian companies", "ukraine"],
    ),
    "ua-procurement": (
        "Україна · закупівлі Prozorro (договори, строки, суми)",
        "фірми-постачальники з історією замовлень і строків виконання",
        ["prozorro data analysis",
         "prozorro api tenders contracts",
         "prozorro dataset"],
        ["prozorro", "tender", "procurement", "закупівл", "contract"],
    ),
    "orders": (
        "Реальні журнали замовлень фірм (не Україна)",
        "дати, строки й виконання замовлень — для перевірки скриптів частки вчасних операцій",
        ["olist brazilian e-commerce dataset",
         "online retail dataset uci transactions",
         "restaurant orders dataset real",
         "bakery sales dataset transactions"],
        ["olist", "order", "retail", "transaction", "sales", "e-commerce", "ecommerce"],
    ),
    "operations": (
        "Операційні журнали: табелі, звернення клієнтів, енергія",
        "табелі змін, час обробки звернень, споживання енергії підприємством",
        ["employee timesheet shift dataset",
         "customer support tickets dataset",
         "enterprise electricity consumption dataset",
         "manufacturing production log dataset downtime"],
        ["timesheet", "shift", "ticket", "support", "consumption", "electricity", "production", "downtime"],
    ),
}

API = "https://api.github.com"


class SearchError(Exception):
    pass


def _token():
    return os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")


def _via_gh(path, params):
    cmd = ["gh", "api", "-X", "GET", path]
    for k, v in params.items():
        cmd += ["-f", f"{k}={v}"]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if p.returncode != 0:
        raise SearchError((p.stderr or p.stdout).strip()[:300])
    return json.loads(p.stdout)


def _via_http(path, params):
    url = f"{API}/{path}?{urllib.parse.urlencode(params)}"
    headers = {"Accept": "application/vnd.github+json",
               "User-Agent": "github-topic-search"}
    if _token():
        headers["Authorization"] = f"Bearer {_token()}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers),
                                    timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SearchError(f"HTTP {e.code}: {e.read().decode(errors='replace')[:300]}")
    except urllib.error.URLError as e:
        raise SearchError(str(e.reason))


def search(kind, query, limit, retries=3):
    """kind: 'repositories' або 'code'. Повертає (total_count, items)."""
    params = {"q": query, "per_page": str(min(limit, 100))}
    if kind == "repositories":
        params.update(sort="stars", order="desc")
    call = _via_gh if shutil.which("gh") else _via_http
    for attempt in range(retries + 1):
        try:
            data = call(f"search/{kind}", params)
            return data.get("total_count", 0), data.get("items", [])[:limit]
        except SearchError as e:
            limited = any(s in str(e).lower() for s in ("rate limit", "403", "429", "secondary"))
            if not limited or attempt == retries:
                raise
            wait = 20 * (attempt + 1)
            print(f"… ліміт запитів GitHub, чекаю {wait} с", file=sys.stderr)
            time.sleep(wait)


def cell(text, width=110):
    text = " ".join((text or "").split()).replace("|", "\\|")
    return text if len(text) <= width else text[: width - 1] + "…"


def repo_table(items):
    out = ["| Репозиторій | ★ | Мова | Оновлено | Опис |", "|---|--:|---|---|---|"]
    for r in items:
        out.append("| [{n}]({u}) | {s} | {l} | {d} | {desc} |".format(
            n=r["full_name"], u=r["html_url"], s=r.get("stargazers_count", 0),
            l=r.get("language") or "—", d=(r.get("pushed_at") or "")[:10],
            desc=cell(r.get("description")) or "—"))
    return "\n".join(out)


def code_table(items):
    out = ["| Файл | Репозиторій |", "|---|---|"]
    for c in items:
        out.append("| [{p}]({u}) | {r} |".format(
            p=cell(c["path"], 80), u=c["html_url"], r=c["repository"]["full_name"]))
    return "\n".join(out)


def run_queries(title, queries, kind, limit, pause):
    """Виконує запити однієї теми, зливає результати без дублікатів."""
    print(f"\n## {title}\n")
    seen, merged, notes = set(), [], []
    for q in queries:
        try:
            total, items = search(kind, q, limit)
        except SearchError as e:
            notes.append(f"- `{q}` — помилка: {e}")
            continue
        finally:
            time.sleep(pause)
        notes.append(f"- `{q}` — знайдено всього: {total}")
        for it in items:
            key = it.get("html_url")
            if key not in seen:
                seen.add(key)
                merged.append(it)
    if kind == "repositories":
        merged.sort(key=lambda r: r.get("stargazers_count", 0), reverse=True)
    merged = merged[:limit]
    if merged:
        print(repo_table(merged) if kind == "repositories" else code_table(merged))
    else:
        print("_Нічого не знайдено._")
    print("\nЗапити:\n" + "\n".join(notes))
    return len(merged)


def relevance(item, keywords):
    """Кількість ключових слів, знайдених у назві, описі й темах репозиторію."""
    text = " ".join([item.get("full_name") or "", item.get("description") or "",
                     " ".join(item.get("topics") or [])]).lower()
    return sum(1 for k in keywords if k in text)


def qualify(query, since=None, min_stars=0, readme=False):
    """Додає до запиту кваліфікатори пошуку GitHub."""
    if readme:
        query += " in:name,description,readme"
    if since:
        query += f" pushed:>={since}"
    if min_stars:
        query += f" stars:>={min_stars}"
    return query


def run_gap(code, kind, limit, pause, opts, catalog=None):
    """Шукає дані під одну прогалину; лишає лише релевантні репозиторії."""
    where, need, queries, keywords = (catalog or GAPS)[code]
    print(f"\n## {where} · `{code}`\n\nПотрібно: {need}.\n")
    seen, merged, notes = set(), [], []
    for q in queries:
        try:
            total, items = search(kind, qualify(q, **opts), max(limit * 3, 20))
        except SearchError as e:
            notes.append(f"- `{q}` — помилка: {e}")
            continue
        finally:
            time.sleep(pause)
        kept = 0
        for it in items:
            repo = it if kind == "repositories" else it.get("repository", {})
            score = relevance(repo, keywords)
            if score and it.get("html_url") not in seen:
                seen.add(it.get("html_url"))
                it["_score"] = score
                merged.append(it)
                kept += 1
        notes.append(f"- `{q}` — знайдено: {total}, релевантних: {kept}")
    merged.sort(key=lambda r: (r["_score"], r.get("stargazers_count", 0)), reverse=True)
    merged = merged[:limit]
    if merged:
        print(repo_table(merged) if kind == "repositories" else code_table(merged))
    else:
        print("_Релевантних репозиторіїв не знайдено._")
    print("\nЗапити:\n" + "\n".join(notes))
    return len(merged)

# Рядок таблиці рукопису -> коди прогалин (перший збіг за підрядком у назві рядка).
ROW_MAP = [
    ("energy-deficit duration", ["t4-hours"]),
    ("energy deficit", ["t4-kwh", "t4-backup"]),
    ("full cost", ["t5-cost", "t5-prices"]),
    ("operations per paid", ["t5-cost"]),
    ("quality", ["t5-quality"]),
    ("downtime", ["t5-downtime"]),
    ("time to first", ["t5-downtime"]),
    ("protective-break", ["t5-downtime"]),
    ("protocol compliance", ["t5-protect"]),
    ("overtime", ["t5-protect"]),
    ("break-even", ["t5-field"]),
    ("firms / shifts", ["sample"]),
    ("wage", ["t5-prices"]),
    ("electricity price", ["t5-prices"]),
]
EMPTY_MARKS = ("{{", "n.a. (requires")
_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _text(el):
    return "".join(t.text or "" for t in el.iter(_W + "t")).strip()


def read_manuscript(path):
    """Читає .docx рукопису. Повертає (незаповнені рядки таблиць, заповнювачі в тексті).

    Рядок вважається незаповненим, якщо в ньому є клітинка з {{...}} або «n.a. (requires ...».
    """
    with zipfile.ZipFile(path) as z:
        body = ET.fromstring(z.read("word/document.xml")).find(_W + "body")
    rows, text_marks, caption = [], [], "Таблиця без підпису"
    for el in body:
        if el.tag == _W + "p":
            t = _text(el)
            if t.startswith("Table "):
                caption = t
            if "{{" in t:
                text_marks += ["{{" + m.split("}}")[0] + "}}" for m in t.split("{{")[1:]]
        elif el.tag == _W + "tbl":
            for tr in el.iter(_W + "tr"):
                cells = [_text(tc) for tc in tr.iter(_W + "tc")]
                empty = sum(1 for c in cells if any(m in c for m in EMPTY_MARKS))
                if empty:
                    label = cells[0].lower()
                    codes = next((c for key, c in ROW_MAP if key in label), [])
                    rows.append(dict(table=caption, row=cells[0], empty=empty, codes=codes))
            caption = "Таблиця без підпису"
    return rows, text_marks


def report_manuscript(path):
    """Друкує перелік незаповнених таблиць і повертає коди прогалин для пошуку."""
    rows, marks = read_manuscript(path)
    print(f"## Незаповнені таблиці у `{os.path.basename(path)}`\n")
    if not rows:
        print("_Усі клітинки таблиць заповнено._")
    else:
        print("| Таблиця | Рядок | Порожніх клітинок | Пошук |\n|---|---|--:|---|")
        for r in rows:
            how = ", ".join(f"`{c}`" for c in r["codes"]) or "лише журнали фірм (як Table 5)"
            print(f"| {cell(r['table'], 60)} | {cell(r['row'], 60)} | {r['empty']} | {how} |")
        tables = sorted({r["table"] for r in rows})
        print(f"\nНезаповнених таблиць: {len(tables)}; рядків: {len(rows)}; "
              f"клітинок: {sum(r['empty'] for r in rows)}.")
    if marks:
        print(f"\nЗаповнювачів {{{{…}}}} у тексті поза таблицями: {len(marks)} "
              "(кількість фірм, період, модель ШІ, δ тощо — вирішують автори).")
    codes = []
    for r in rows:
        codes += [c for c in r["codes"] if c not in codes]
    return codes


def main():
    ap = argparse.ArgumentParser(
        description="Пошук на GitHub даних, коду й методів для рукопису S1 (вивід у Markdown).")
    ap.add_argument("-t", "--topic", nargs="+", choices=sorted(TOPICS), metavar="ТЕМА",
                    help="теми (типово всі); перелік: --list")
    ap.add_argument("-q", "--query", action="append", default=[],
                    help="власний запит (можна кілька разів); синтаксис пошуку GitHub")
    ap.add_argument("-n", "--limit", type=int, default=8, help="рядків на тему (типово 8)")
    ap.add_argument("--code", action="store_true",
                    help="шукати у вмісті файлів, а не серед репозиторіїв (потрібен токен)")
    ap.add_argument("--pause", type=float, default=2.5,
                    help="пауза між запитами, с (типово 2.5)")
    ap.add_argument("--list", action="store_true", help="показати теми й запити та вийти")
    ap.add_argument("-g", "--gaps", nargs="*", choices=sorted(GAPS), metavar="КОД",
                    help="шукати дані під незаповнені таблиці (без кодів — усі прогалини)")
    ap.add_argument("-f", "--firms", nargs="*", choices=sorted(FIRMS), metavar="КОД",
                    help="шукати підприємства з відкритими даними (без кодів — усі групи)")
    ap.add_argument("--since", metavar="РРРР-ММ-ДД", help="лише репозиторії, оновлені з цієї дати")
    ap.add_argument("--min-stars", type=int, default=0, help="мінімум зірок")
    ap.add_argument("--readme", action="store_true", help="шукати також у README")
    ap.add_argument("-d", "--doc", metavar="ФАЙЛ.docx",
                    help="рукопис: показати незаповнені таблиці й шукати дані саме під них")
    ap.add_argument("--report-only", action="store_true",
                    help="разом із --doc: лише перелік незаповнених таблиць, без пошуку")
    a = ap.parse_args()
    opts = dict(since=a.since, min_stars=a.min_stars, readme=a.readme)

    if a.list:
        print("| Тема | Що шукає | Запити |\n|---|---|---|")
        for k, (title, qs) in TOPICS.items():
            print(f"| `{k}` | {title} | {'; '.join(qs)} |")
        print("\n| Прогалина | Таблиця | Потрібні дані | Запити |\n|---|---|---|---|")
        for k, (where, need, qs, _) in GAPS.items():
            print(f"| `{k}` | {where} | {need} | {'; '.join(qs)} |")
        print("\n| Підприємства | Джерело | Потрібні дані | Запити |\n|---|---|---|---|")
        for k, (where, need, qs, _) in FIRMS.items():
            print(f"| `{k}` | {where} | {need} | {'; '.join(qs)} |")
        return 0

    kind = "code" if a.code else "repositories"
    print(f"# Пошук на GitHub для рукопису S1 ({'код' if a.code else 'репозиторії'})")
    found = 0
    if a.doc:
        try:
            codes = report_manuscript(a.doc)
        except (OSError, KeyError, zipfile.BadZipFile, ET.ParseError) as e:
            print(f"Не вдалося прочитати рукопис: {e}", file=sys.stderr)
            return 2
        if a.report_only or not codes:
            return 0
        a.gaps = codes
    if a.firms is not None:
        summary = []
        for k in a.firms or FIRMS:
            n = run_gap(k, kind, a.limit, a.pause, opts, FIRMS)
            summary.append((k, FIRMS[k][0], n))
            found += n
        print("\n## Підсумок: підприємства з відкритими даними\n\n"
              "| Код | Джерело | Кандидатів |\n|---|---|--:|")
        for k, where, n in summary:
            print(f"| `{k}` | {where} | {n} |")
        print("\nРеєстри й звітність допомагають відібрати та запросити фірми, але не містять "
              "даних по змінах і операціях. Іноземні журнали замовлень годяться для перевірки "
              "скриптів, а не для Table 5: це не фірми вибірки й не режими U/A/G.")
        return 0 if found else 1
    if a.gaps is not None:
        summary = []
        for k in a.gaps or GAPS:
            n = run_gap(k, kind, a.limit, a.pause, opts)
            summary.append((k, GAPS[k][0], n))
            found += n
        print("\n## Підсумок за прогалинами\n\n| Код | Таблиця | Кандидатів |\n|---|---|--:|")
        for k, where, n in summary:
            print(f"| `{k}` | {where} | {n} |")
        print("\nКандидат — це репозиторій для перевірки, а не готові дані для таблиці. "
              "Table 5 і Table 6 описують фірми вибірки за режимами U/A/G: відкриті дані "
              "можуть дати лише ціни, еталони та контекст, але не самі результати.")
        return 0 if found else 1
    if a.query:
        found += run_queries("Власний запит", [qualify(q, **opts) for q in a.query], kind, a.limit, a.pause)
    if a.topic or not a.query:
        for k in a.topic or TOPICS:
            title, qs = TOPICS[k]
            found += run_queries(f"{title} · `{k}`", qs, kind, a.limit, a.pause)
    print(f"\n---\nРазом рядків: {found}. Результати — кандидати для перевірки авторами, "
          "а не перевірені джерела: походження даних і ліцензію кожного репозиторію "
          "слід звірити перед використанням.")
    return 0 if found else 1


if __name__ == "__main__":
    sys.exit(main())
