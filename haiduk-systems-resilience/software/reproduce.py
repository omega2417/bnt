"""Reproduce duration forecasts, publication gaps and conditional deadline counts."""
import csv
import io
import statistics
from datetime import date, datetime
from pathlib import Path

from metadata import Event, backtest, read_snapshot

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "results"

def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))

def write_rows(name, rows):
    with (OUT / name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

def main():
    OUT.mkdir(exist_ok=True)
    events = read_snapshot(DATA / "incidents_2023_2025.csv")
    extension = read_csv(DATA / "extension_2026.csv")
    for row in extension:
        events.append(Event(date.fromisoformat(row["date_pt"]), row["incident_id"],
                            int(row["duration_min"]), 0))
    events.sort(key=lambda item: (item.day, item.key))
    if len(set(e.key for e in events)) != len(events):
        raise ValueError("Duplicate incident identifier")
    stream = io.StringIO()
    backtest(events, 120, csv.writer(stream, lineterminator="\n"))
    forecasts = list(csv.DictReader(io.StringIO(stream.getvalue().split("\n\n")[0])))
    write_rows("predictions.csv", forecasts)
    bulletins = read_csv(DATA / "bulletins_2024_2025.csv") + extension
    by_id = {row["incident_id"]: row for row in bulletins}
    if len(by_id) != len(bulletins) or set(by_id) != {f["incident_id"] for f in forecasts}:
        raise ValueError("Publication and forecast records do not match")
    rows = []
    for f in forecasts:
        record = by_id[f["incident_id"]]
        t0, t1 = (datetime.fromisoformat(record[k]) for k in ("first_bulletin","second_bulletin"))
        seconds = (t1-t0).total_seconds()
        if seconds < 0 or seconds % 60 or int(record.get("gap_min", seconds/60)) != seconds/60:
            raise ValueError(f"Invalid time interval for {f['incident_id']}")
        rows.append(dict(date_pt=f["date_pt"], incident_id=f["incident_id"],
                         cohort="2026" if f["date_pt"].startswith("2026") else "2024-25",
                         gap_min=int(seconds//60), trigger=int(float(f["roll5plus"]) > 120)))
    write_rows("event_replay.csv", rows)
    scores, sensitivity = [], []
    for label in ("2024-25", "2026"):
        subset = [r for r in rows if r["cohort"] == label]
        ids = {r["incident_id"] for r in subset}
        for model in ("fixed", "last", "roll5plus"):
            errors = [float(f["AE_"+model]) for f in forecasts if f["incident_id"] in ids]
            scores.append(dict(cohort=label, method=model, n=len(errors),
                               MAE=round(statistics.mean(errors),2),
                               MedAE=statistics.median(errors)))
        for group, series in (("all",subset), ("triggered",[r for r in subset if r["trigger"]])):
            for deadline in (15,30,60,120):
                for h in (0,2,3,4):
                    sensitivity.append(dict(cohort=label, group=group, deadline=deadline,
                                            h=h, n=len(series), timely_M=sum(12+h<=deadline for _ in series),
                                            timely_W=sum(r["gap_min"]+4+h<=deadline for r in series)))
    write_rows("forecast_errors.csv",scores)
    write_rows("deadline_counts.csv",sensitivity)

if __name__ == "__main__":
    main()
