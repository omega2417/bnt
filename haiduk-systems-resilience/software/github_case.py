from datetime import datetime, timedelta, timezone

def utc(day, hour, minute):
    return datetime(2018, 10, day, hour, minute, tzinfo=timezone.utc)

def minutes(start, end):
    return int((end - start).total_seconds() // 60)

onset = utc(21, 22, 52)
issued = utc(22, 6, 51)
topology = utc(22, 16, 24)
closed = utc(22, 23, 3)
forecast = timedelta(hours=2)

for name, endpoint in [("topology", topology), ("closure", closed)]:
    observed = minutes(issued, endpoint)
    signed_error = minutes(issued + forecast, endpoint)
    print(name, observed, signed_error)

gate_gap = minutes(topology, closed)
incident_duration = minutes(onset, closed)
print("gate_gap", gate_gap, "total", incident_duration)
print("share_pct", round(100 * gate_gap / incident_duration, 1))
