import argparse
import csv
import io
import re
import sys
from dataclasses import dataclass
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from statistics import mean, median
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

BASE = "https://status.cloud.google.com"
HISTORY = BASE + "/products/9CcrhHUcFevXPSVaSxkf/history"
DEFAULT_SNAPSHOT = Path(__file__).resolve().parents[1] / "data" / "incidents_2023_2025.csv"
FIELDS = ["date_pt", "incident_id", "duration_min", "merged_notice"]
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
UNITS = {"day": 1440, "hour": 60, "minute": 1}


@dataclass(frozen=True)
class Event:
    day: date
    key: str
    minutes: int
    merged: int

    def fields(self):
        return (self.day.isoformat(), self.key, self.minutes, self.merged)


def read_snapshot(path):
    reader = csv.DictReader(io.StringIO(path.read_text("utf-8")))
    if reader.fieldnames != FIELDS:
        raise ValueError("Unexpected snapshot header")
    result = []
    for row in reader:
        if None in row or any(row.get(name) is None for name in FIELDS):
            raise ValueError("Incomplete or overlong snapshot row")
        result.append(Event(date.fromisoformat(row["date_pt"]), row["incident_id"],
                            int(row["duration_min"]), int(row["merged_notice"])))
    return result


def displayed_minutes(label):
    part = r"(\d+)\s+(day|hour|minute)s?"
    if not re.fullmatch(rf"{part}(?:\s*,\s*{part})*", label):
        raise ValueError("Unknown duration format: " + label)
    return sum(int(n) * UNITS[unit] for n, unit in re.findall(part, label))


class HistoryTable(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_heading = False
        self.headings = []
        self.cells = None
        self.cell = None
        self.incident_id = None
        self.events = []

    def handle_starttag(self, tag, attrs):
        if tag in ("title", "h1", "h2", "h3"):
            self.in_heading = True
        if tag == "tr":
            self.cells, self.cell, self.incident_id = [], None, None
        elif self.cells is not None:
            if tag == "td":
                self.cell = []
            elif tag == "a" and self.incident_id is None:
                href = dict(attrs).get("href") or ""
                url = urlsplit(urljoin(HISTORY, href))
                match = re.fullmatch(r"/incidents/([A-Za-z0-9_-]+)/?", url.path)
                if url.netloc == "status.cloud.google.com" and match:
                    self.incident_id = match.group(1)

    def handle_data(self, text):
        if self.in_heading:
            self.headings.append(text)
        if self.cell is not None:
            self.cell.append(text)

    def handle_endtag(self, tag):
        if tag in ("title", "h1", "h2", "h3"):
            self.in_heading = False
        if tag == "td" and self.cell is not None:
            self.cells.append(" ".join(" ".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.cells is not None:
            if self.incident_id:
                self.finish_row()
            self.cells = self.cell = None

    def finish_row(self):
        if len(self.cells) < 3:
            raise ValueError("Incident row is missing a field: " + self.incident_id)
        label, duration = self.cells[-2:]
        match = re.fullmatch(r"(\d{1,2}) ([A-Z][a-z]{2}) (\d{4})", label)
        if not match:
            raise ValueError("Unknown date format: " + label)
        day, month, year = match.groups()
        if 2023 <= int(year) <= 2025:
            summary = " ".join(self.cells[:-2]).lower()
            merged = int("being merged with an existing incident" in summary)
            date_pt = date(int(year), MONTHS.index(month) + 1, int(day))
            self.events.append(Event(date_pt, self.incident_id, displayed_minutes(duration), merged))


def read_events(args):
    if args.live or args.html:
        if args.live:
            request = Request(HISTORY, headers={"Accept-Language": "en-US"})
            with urlopen(request, timeout=25) as response:
                html = response.read().decode("utf-8")
        else:
            html = args.html.read_text("utf-8")
        parser = HistoryTable()
        parser.feed(html)
        parser.close()
        if "Google BigQuery" not in " ".join(parser.headings):
            raise ValueError("Expected the Google BigQuery product history page")
        events = parser.events
    else:
        events = read_snapshot(args.snapshot)
    keys = set()
    for event in events:
        if not (2023 <= event.day.year <= 2025 and event.minutes >= 0 and
                event.merged in (0, 1) and re.fullmatch(r"[A-Za-z0-9_-]+", event.key)):
            raise ValueError("Invalid event: " + str(event))
        if event.key in keys:
            raise ValueError("Duplicate incident ID: " + event.key)
        keys.add(event.key)
    if not events:
        raise ValueError("No product records found for 2023–2025")
    return sorted(events, key=lambda e: (e.day, e.key))


def eligible(previous, current):
    whole_days = (current.day - previous.day).days - 1
    return whole_days * 23 * 60 >= previous.minutes + 24 * 60


def backtest(events, threshold, writer):
    cases = [e for e in events if not e.merged]
    train = [e for e in cases if e.day.year == 2023]
    test = [e for e in cases if e.day.year > 2023]
    if len(train) < 5 or not test or not all(eligible(p, test[0]) for p in train):
        raise ValueError("Insufficient completed training history")
    fixed = median(e.minutes for e in train)
    names = ["fixed", "last", "roll5plus"]
    errors = {name: [] for name in names}
    counts = {name: [0, 0, 0, 0] for name in names}
    cells = {(True, True): 0, (True, False): 1, (False, True): 2, (False, False): 3}
    writer.writerow(["date_pt", "incident_id", "observed", *names, "n_roll",
                     *["AE_" + name for name in names]])
    for current in test:
        history = [p for p in cases if eligible(p, current)]
        last = median(p.minutes for p in history if p.day == history[-1].day)
        window = [p.minutes for p in history if p.day >= history[-5].day]
        predictions = [fixed, last, median(window)]
        row_errors = []
        actual_long = current.minutes > threshold
        for name, prediction in zip(names, predictions):
            error = abs(prediction - current.minutes)
            row_errors.append(error)
            errors[name].append(error)
            predicted_long = prediction > threshold
            counts[name][cells[predicted_long, actual_long]] += 1
        writer.writerow([current.day, current.key, current.minutes, *predictions,
                         len(window), *row_errors])
    writer.writerow([])
    writer.writerow(["method", "n_train_initial", "n_test", "MAE", "MedAE",
                     "threshold_min", "TP", "FP", "FN", "TN"])
    for name in names:
        writer.writerow([name, len(train), len(test), f"{mean(errors[name]):.2f}",
                         f"{median(errors[name]):.2f}", threshold, *counts[name]])


def main():
    parser = argparse.ArgumentParser(description="Google BigQuery incident metadata")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--snapshot", type=Path, default=DEFAULT_SNAPSHOT)
    source.add_argument("--html", type=Path)
    source.add_argument("--live", action="store_true")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("export")
    search = commands.add_parser("search")
    search.add_argument("--start", type=date.fromisoformat, default=date.min)
    search.add_argument("--end", type=date.fromisoformat, default=date.max)
    search.add_argument("--id")
    search.add_argument("--min-duration", type=int, default=0)
    search.add_argument("--max-duration", type=int)
    test = commands.add_parser("backtest")
    test.add_argument("--threshold", type=int, default=120)
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    events = read_events(args)
    if args.command == "backtest":
        if args.threshold < 0:
            parser.error("threshold must be nonnegative")
        backtest(events, args.threshold, writer)
    elif args.command == "export":
        writer.writerow(FIELDS)
        writer.writerows(e.fields() for e in events)
    else:
        if (args.start > args.end or args.min_duration < 0 or
                (args.max_duration is not None and args.max_duration < args.min_duration)):
            parser.error("invalid search limits")
        writer.writerow(FIELDS + ["url"])
        for e in events:
            if (args.start <= e.day <= args.end and (args.id is None or e.key == args.id)
                    and e.minutes >= args.min_duration
                    and (args.max_duration is None or e.minutes <= args.max_duration)):
                writer.writerow([*e.fields(), BASE + "/incidents/" + e.key])


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
