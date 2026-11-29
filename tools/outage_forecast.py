"""Пілотна валідація прогнозу тривалості відключень у зміні на відкритому архіві
графіків (uapowerguardkit/outage-data-ua). Вхід: snapshots.json із fetch_snapshots.py.
Вихід: outage_results.json, outage_shift_panel.csv.

Одиниця: регіон x черга (GPV). Зміна: будні 09:00-17:00 за Києвом.
Ціль: години без живлення у зміні за підсумковим графіком доби D (останній знімок доби) -
це проксі фактичних відключень, а не облік лічильника.
Прогноз видається о 20:00 напередодні з інформації, доступної на той момент."""
import json, sys, math, collections, datetime as dt
from zoneinfo import ZoneInfo
import numpy as np

KY = ZoneInfo("Europe/Kyiv")
W = {"yes": 0.0, "no": 1.0, "first": 0.5, "second": 0.5, "maybe": 0.0, "mfirst": 0.0, "msecond": 0.0}
SHIFT = range(10, 18)                       # година k = інтервал (k-1):00-k:00
FIRST_TEST = "2026-01"

def shift_hours(h):
    return sum(W[h[str(i)]] for i in SHIFT)

def load(path):
    fin, fc = {}, {}                         # (region, date) -> {date: {group: hours}}
    for x in json.load(open(path)):
        d = {dt.datetime.fromtimestamp(int(k), KY).date().isoformat():
             {g: shift_hours(h) for g, h in v.items() if len(h) == 24}
             for k, v in (x["data"] or {}).items()}
        (fin if x["kind"] == "final" else fc)[(x["region"], x["date"])] = d
    return fin, fc

def build(fin, fc):
    rows, hist = [], collections.defaultdict(list)     # hist[(region, group)] = [y...]
    dates = sorted({d for _, d in fin})
    regions = sorted({r for r, _ in fin})
    n_weekdays = n_nofinal = 0
    for D in dates:
        day = dt.date.fromisoformat(D)
        prev = (day - dt.timedelta(1)).isoformat()
        for r in regions:
            y_all = fin.get((r, D), {}).get(D)           # підсумковий графік доби D
            snap = fc.get((r, prev), {})                 # знімок до 20:00 напередодні
            pub_all, today_all = snap.get(D), snap.get(prev)
            if day.weekday() < 5:
                n_weekdays += 1
                if not y_all:
                    n_nofinal += 1
            if y_all and day.weekday() < 5:
                reg_today = np.mean(list(today_all.values())) if today_all else np.nan
                reg_pub = np.mean(list(pub_all.values())) if pub_all else np.nan
                for g, y in y_all.items():
                    h = hist[(r, g)]
                    if len(h) < 5:
                        continue
                    rows.append(dict(region=r, group=g, date=D, y=y,
                        pub=pub_all.get(g, np.nan) if pub_all else np.nan,
                        today=today_all.get(g, np.nan) if today_all else np.nan,
                        m5=np.mean(h[-5:]), m20=np.mean(h[-20:]),
                        reg_today=reg_today, reg_pub=reg_pub,
                        dow=day.weekday(), month=day.month))
            # історія поповнюється лише змінами будніх днів, уже відомими до 20:00 доби D
            if y_all and day.weekday() < 5:
                for g, y in y_all.items():
                    hist[(r, g)].append(y)
    return rows, n_weekdays, n_nofinal

def design(rows, regions):
    X = []
    for q in rows:
        has_pub = 0.0 if math.isnan(q["pub"]) else 1.0
        has_today = 0.0 if math.isnan(q["today"]) else 1.0
        X.append([1.0, has_pub, q["pub"] if has_pub else 0.0, q["reg_pub"] if has_pub else 0.0,
                  has_today, q["today"] if has_today else q["m5"],
                  q["reg_today"] if has_today else q["m5"], q["m5"], q["m20"],
                  math.sin(2 * math.pi * q["month"] / 12), math.cos(2 * math.pi * q["month"] / 12)]
                 + [1.0 if q["dow"] == k else 0.0 for k in range(1, 5)]
                 + [1.0 if q["region"] == r else 0.0 for r in regions[1:]])
    return np.array(X)

def ridge(X, y, lam=1.0):
    P = lam * np.eye(X.shape[1]); P[0, 0] = 0
    return np.linalg.solve(X.T @ X + P, X.T @ y)

def main(path, outdir):
    fin, fc = load(path)
    rows, n_weekdays, n_nofinal = build(fin, fc)
    regions = sorted({q["region"] for q in rows})
    months = sorted({q["date"][:7] for q in rows})
    for q in rows: q["model"] = np.nan
    for m in [m for m in months if m >= FIRST_TEST]:
        tr = [q for q in rows if q["date"][:7] < m]
        te = [q for q in rows if q["date"][:7] == m]
        if len(tr) < 200 or not te: continue
        b = ridge(design(tr, regions), np.array([q["y"] for q in tr]))
        for q, p in zip(te, np.clip(design(te, regions) @ b, 0, 8)):
            q["model"] = float(p)
    test = [q for q in rows if not math.isnan(q["model"])]
    common = [q for q in test if not math.isnan(q["pub"])]
    mae = lambda S, k: float(np.mean([abs(q[k] - q["y"]) for q in S])) if S else None
    def block(S):
        return dict(n=len(S), units=len({(q["region"], q["group"]) for q in S}),
                    days=len({q["date"] for q in S}),
                    mean_y=float(np.mean([q["y"] for q in S])),
                    share_outage=float(np.mean([q["y"] > 0 for q in S])),
                    mae_model=mae(S, "model"), mae_freq=mae(S, "m20"),
                    mae_pub=mae([q for q in S if not math.isnan(q["pub"])], "pub"))
    diff = np.array([q["y"] - q["pub"] for q in common])
    res = dict(source="uapowerguardkit/outage-data-ua",
               period=[min(q["date"] for q in rows), max(q["date"] for q in rows)],
               test_period=[min(q["date"] for q in test), max(q["date"] for q in test)],
               region_weekdays=n_weekdays, region_weekdays_without_final_schedule=n_nofinal,
               test_all=block(test), test_common=block(common),
               test_no_dayahead_schedule=len(test) - len(common),
               by_region={r: block([q for q in common if q["region"] == r]) for r in regions},
               by_season={"2026-01..04": block([q for q in common if q["date"] < "2026-05"]),
                          "2026-10..11": block([q for q in common if q["date"] >= "2026-10"])},
               revision_final_minus_published=dict(
                   n=len(diff), mean=float(diff.mean()), share_unchanged=float(np.mean(diff == 0)),
                   **{f"p{p}": float(np.percentile(diff, p)) for p in (10, 25, 50, 75, 90)}))
    json.dump(res, open(f"{outdir}/outage_results.json", "w"), indent=1)
    cols = ["region", "group", "date", "y", "pub", "today", "m5", "m20", "model"]
    with open(f"{outdir}/outage_shift_panel.csv", "w") as f:
        f.write(",".join(cols) + "\n")
        for q in rows:
            f.write(",".join("" if isinstance(q[c], float) and math.isnan(q[c]) else
                             (f"{q[c]:.3f}" if isinstance(q[c], float) else str(q[c])) for c in cols) + "\n")
    print(json.dumps(res, indent=1))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ".")
