"""One command to regenerate every result, table and figure, then run the checks.

    python run_all.py            # everything
    python run_all.py --no-figures
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = [
    ["software/reproduce.py"],
    ["software/interface.py"],
    ["software/thesis_check.py"],
    ["software/decision.py", "--forecast", "201", "--threshold", "120", "--deadline", "15"],
    ["software/github_case.py"],
    ["software/figures.py"],
]


def main():
    skip_fig = "--no-figures" in sys.argv
    for step in STEPS:
        if skip_fig and step[0].endswith("figures.py"):
            continue
        print(f"\n$ python {' '.join(step)}", flush=True)
        subprocess.run([sys.executable, "-X", "utf8", *step], cwd=ROOT, check=True)
    print("\n$ python -m unittest discover -s tests", flush=True)
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
