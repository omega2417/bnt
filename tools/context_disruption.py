"""Контекстні показники збоїв у зміні з двох відкритих джерел, знайдених sbe_github_search.py:
реєстр офіційних тривог (Vadimkin) та архів графіків відключень (outage-data-ua).
Зміна: будні 09:00-17:00 за Києвом. Міста: Київ, Дніпро, Одеса.
Вхід: official_data_en.csv, outage_shift_panel.csv. Вихід: context_results.json."""
import csv, sys, json, collections, datetime as dt
from zoneinfo import ZoneInfo
KY = ZoneInfo("Europe/Kyiv")
UNITS = {"kyiv": [("Kyiv City", "")],
         "dnipro": [("Dnipropetrovska oblast", ""), ("Dnipropetrovska oblast", "Dniprovskyi raion")],
         "odesa": [("Odeska oblast", ""), ("Odeska oblast", "Odeskyi raion")]}
A0, A1 = dt.date(2026, 1, 1), dt.date(2026, 4, 30)      # сезон відключень із даними обох джерел

def alert_hours(path):
    iv = collections.defaultdict(list); last = None
    for r in csv.DictReader(open(path)):
        if r["level"] == "hromada" or not r["finished_at"]: continue
        for u, keys in UNITS.items():
            if (r["oblast"], r["raion"]) in keys:
                s, e = (dt.datetime.fromisoformat(r[k]).astimezone(KY) for k in ("started_at", "finished_at"))
                iv[u].append((s, e)); last = max(last or e, e)
    out = {}
    for u, L in iv.items():
        L.sort(); merged = []
        for s, e in L:                                    # об'єднання перетинів і дублікатів
            if merged and s <= merged[-1][1]: merged[-1][1] = max(merged[-1][1], e)
            else: merged.append([s, e])
        d = A0
        while d <= A1:
            if d.weekday() < 5:
                a = dt.datetime.combine(d, dt.time(9), KY); b = dt.datetime.combine(d, dt.time(17), KY)
                out[(u, d.isoformat())] = sum(max(0.0, (min(e, b) - max(s, a)).total_seconds())
                                              for s, e in merged if e > a and s < b) / 3600
            d += dt.timedelta(1)
    return out, last

def main(sirens, panel, outdir):
    al, last = alert_hours(sirens)
    og = collections.defaultdict(list)
    for q in csv.DictReader(open(panel)):
        if q["region"] in UNITS and A0.isoformat() <= q["date"] <= A1.isoformat():
            og[(q["region"], q["date"])].append(float(q["y"]))
    out = {k: sum(v) / len(v) for k, v in og.items()}     # середнє за чергами міста
    mean = lambda L: sum(L) / len(L)
    res = {"period": [A0.isoformat(), A1.isoformat()], "alert_registry_last_record": last.isoformat(), "units": {}}
    for u in list(UNITS) + ["all"]:
        ka = [k for k in al if u in ("all", k[0])]; ko = [k for k in out if u in ("all", k[0])]
        both = [k for k in ko if k in al]
        res["units"][u] = dict(
            shifts_alerts=len(ka), alert_hours_mean=mean([al[k] for k in ka]),
            share_alert_15min=mean([al[k] >= 0.25 for k in ka]),
            shifts_with_schedule=len(ko), outage_hours_mean=mean([out[k] for k in ko]),
            share_outage=mean([out[k] > 0 for k in ko]),
            shifts_both=len(both), phi_sum_mean=mean([al[k] + out[k] for k in both]),
            phi_sum_p90=sorted(al[k] + out[k] for k in both)[int(0.9 * (len(both) - 1))])
    json.dump(res, open(f"{outdir}/context_results.json", "w"), indent=1)
    print(json.dumps(res, indent=1))
main(*sys.argv[1:4])
