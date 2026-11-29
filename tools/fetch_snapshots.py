"""Вибирає з історії outage-data-ua два знімки на добу для кожного регіону:
останній коміт до 20:00 (час прогнозу) і останній коміт доби (підсумковий графік).
Зберігає знімки fact у snapshots.json."""
import subprocess, sys, json, datetime as dt
from zoneinfo import ZoneInfo
repo, out = sys.argv[1], sys.argv[2]
KY = ZoneInfo("Europe/Kyiv")
def git(*a, inp=None):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True, input=inp, check=True).stdout
files = [f for f in git("ls-tree", "--name-only", "HEAD", "data/").split() if f.endswith(".json")]
want = {}  # (file, date, kind) -> commit
for f in files:
    for line in git("log", "--format=%H %ct", "--", f).split("\n"):
        if not line: continue
        h, ct = line.split(); t = dt.datetime.fromtimestamp(int(ct), KY)
        d = t.date().isoformat()
        # log іде від нових до старих: перший побачений = останній за часом
        want.setdefault((f, d, "final"), (h, int(ct)))
        if t.hour < 20: want.setdefault((f, d, "fc"), (h, int(ct)))
keys = list(want)
revs = "\n".join(f"{want[k][0]}:{k[0]}" for k in keys) + "\n"
shas = git("rev-parse", "--stdin", inp=revs).split() if False else [git("rev-parse", f"{want[k][0]}:{k[0]}").strip() for k in keys]
uniq = sorted(set(shas))
print(len(keys), "snapshots,", len(uniq), "blobs", file=sys.stderr)
for i in range(0, len(uniq), 400):
    subprocess.run(["git", "-C", repo, "fetch", "-q", "--no-tags", "origin", *uniq[i:i+400]], check=True)
snaps = []
for k, s in zip(keys, shas):
    try: j = json.loads(git("cat-file", "blob", s))
    except Exception as e: continue
    fact = j.get("fact") or {}
    snaps.append({"region": k[0][5:-5], "date": k[1], "kind": k[2], "commit_ts": want[k][1],
                  "update": fact.get("update"), "today": fact.get("today"), "data": fact.get("data"),
                  "status": (j.get("lastUpdateStatus") or {}).get("status")})
json.dump(snaps, open(out, "w"))
print("saved", len(snaps), file=sys.stderr)
