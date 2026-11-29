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
    a = ap.parse_args()

    if a.list:
        print("| Тема | Що шукає | Запити |\n|---|---|---|")
        for k, (title, qs) in TOPICS.items():
            print(f"| `{k}` | {title} | {'; '.join(qs)} |")
        return 0

    kind = "code" if a.code else "repositories"
    print(f"# Пошук на GitHub для рукопису S1 ({'код' if a.code else 'репозиторії'})")
    found = 0
    if a.query:
        found += run_queries("Власний запит", a.query, kind, a.limit, a.pause)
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
