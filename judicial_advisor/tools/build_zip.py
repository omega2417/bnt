"""Збирає відтворюваний архів для Zenodo з файлів, доданих до git."""

import hashlib
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from advisor import __version__  # noqa: E402

name = f"judicial-advisor-{__version__}"
listed = subprocess.run(["git", "ls-files", "-z", "."], cwd=ROOT, check=True,
                        capture_output=True).stdout.decode().split("\0")
files = {f: (ROOT / f).read_bytes() for f in sorted(filter(None, listed)) if f != ".gitignore"}
sums = "".join(f"{hashlib.sha256(b).hexdigest()}  {f}\n" for f, b in files.items())
files["SHA256SUMS"] = sums.encode()

out = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "dist") / f"{name}.zip"
out.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for f, data in files.items():
        info = zipfile.ZipInfo(f"{name}/{f}", (2026, 12, 24, 0, 0, 0))
        info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
        z.writestr(info, data)
print(out, hashlib.sha256(out.read_bytes()).hexdigest())
