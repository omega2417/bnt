# Reproducibility Protocol

This document describes how to reproduce every quantitative result, table and
figure in the manuscript *How Partner Authority and Feedback Delay Shape
Incident Decisions in Cross-Border Digital Services* (submitted to *Systems*,
MDPI).

## Environment

| Component | Tested version | Minimum |
|---|---|---|
| Python | 3.13.18 | 3.11 |
| Operating system | Ubuntu 24.04 LTS (also tested on macOS 15 and Windows 11) | Any OS with Python |
| Matplotlib | 3.11.2 | 3.8 |
| NumPy | 2.5.3 | 1.26 |
| Graphviz `dot` | 2.43 | 2.40 (Figure 1 only) |

The analysis code itself (`software/reproduce.py`, `software/interface.py`,
`software/decision.py`, `software/thesis_check.py`, `software/github_case.py`)
uses only the Python standard library. Matplotlib and NumPy are needed only for
figure generation (`software/figures.py`).

## Quick start (< 2 minutes)

```bash
git clone https://github.com/omega2417/bnt.git
cd bnt
python -m pip install -r requirements.txt
python run_all.py
```

This regenerates all CSV results in `results/`, all figures in `figures/`, and
runs the 7 unit tests that compare the regenerated numbers with the manuscript.

To skip figures (standard library only):

```bash
python run_all.py --no-figures
```

## Step-by-step verification

### Step 1. Frozen data inputs (no network required)

All inputs are committed in `data/`:

| File | Rows | Description |
|---|---|---|
| `incidents_2023_2025.csv` | 49 | Google BigQuery product history snapshot (19 Dec 2026) |
| `bulletins_2024_2025.csv` | 11 | First two archived updates of 11 incidents |
| `extension_2026.csv` | 3 | Records displayed under 2026 |

These files are frozen and must not be edited.

### Step 2. Reproduce the forecast evaluation (Tables 5, 7)

```bash
python software/reproduce.py
```

**Outputs:** `results/predictions.csv`, `results/forecast_errors.csv`,
`results/event_replay.csv`, `results/deadline_counts.csv`

**Checks:**
- Rolling median MAE for 2024–2025 = 910.00 min (Table 5)
- Rolling median MedAE for 2024–2025 = 79 min (Table 5)
- 2026 rolling MAE = 138.33 min, MedAE = 91 min (Table 7)
- July 2024 outlier: observed 9300 min, rolling forecast 122 min

### Step 3. Reproduce the interface resilience profile (Table 8)

```bash
python software/interface.py
```

**Output:** `results/interface_resilience.csv`

**Checks:**
- Contract for M at D=15 holds for H ≤ 3, fails for H = 4
- Deadline for W to reach 50% share (h=0): 34 min
- At D=15 with h=0: W on-time = 0/14, M on-time = 14/14

### Step 4. Verify the factorial dominance checks (Section 3.1)

```bash
python software/thesis_check.py
```

**Checks:** `raw` dominates `brief`, `desk`, `local` in alerts;
`trial` dominates `remote`, `manual`, `hot` in recovery;
`raw` and `pilot` are equivalent.

### Step 5. Replay 12 June 2025 (Section 3.4)

```bash
python software/decision.py --forecast 201 --threshold 120 --deadline 15
```

**Checks:**
- Preparation signal: yes (201 > 120)
- Full front: {W, M}; eligible under deadline: M only
- W elapsed 17 min (margin −2); M elapsed 12 min (margin +3)

### Step 6. GitHub October 2018 case (Section 3.5)

```bash
python software/github_case.py
```

**Checks:**
- Topology restored at 573 min after first bulletin
- Closure at 972 min; gate gap 399 min; share 27.5%

### Step 7. Generate figures (Figures 1–7)

```bash
python software/figures.py
```

**Output:** `figures/fig1_system.{png,svg}` through `figures/fig7_resilience_curve.{png,svg}`

Figure 1 requires Graphviz `dot`. If absent, it is skipped and Figures 2–7 are
drawn.

### Step 8. Run automated tests

```bash
python -m unittest discover -s tests -v
```

All 7 tests must pass. They verify every quoted number against the regenerated
CSVs.

## Interactive walkthrough

The Jupyter notebook `notebook/analysis.ipynb` runs the same analyses
interactively, with inline commentary linking each cell to the manuscript
section it supports.

```bash
pip install jupyter
jupyter notebook notebook/analysis.ipynb
```

## Verifying the data snapshot against the live page

To compare the frozen CSV against the current Google Cloud status page:

```bash
python software/metadata.py --live export > /tmp/live_snapshot.csv
diff data/incidents_2023_2025.csv /tmp/live_snapshot.csv
```

This requires network access to `status.cloud.google.com`. The frozen snapshot
was taken on 19 December 2026; the live page may show additional or updated
records.

## Hash verification

After running `python run_all.py`, the following SHA-256 checksums confirm
deterministic output (computed on the result CSVs):

```bash
sha256sum results/*.csv
```

Expected hashes (generated on 19 December 2026):

```
98da3ee1edb6b43c5a130e88afc06199961e84790aa987b6277f921540c685de  results/deadline_counts.csv
fa8352c67a58e960c5a39d2239f196c05dc4222c74ce01c2e3cfd5c81058351e  results/event_replay.csv
50eb3b186e2a122727175e574a1db6f4a06bd5b1885f61d577f1d6a85677fb4b  results/forecast_errors.csv
d4ba359f30ce7931ec62d5a5c6e51adefa78321dd2cc40e2e579640bd43bf06a  results/interface_resilience.csv
36794ea5406a324ba0381d61ed9806dea9b5b690400459bdec616321e64fb741  results/predictions.csv
```

## Known platform notes

- **Windows:** Use `python -X utf8 run_all.py` if the default encoding is not
  UTF-8. The `run_all.py` script already passes `-X utf8`.
- **Graphviz:** Install via `apt install graphviz` (Debian/Ubuntu),
  `brew install graphviz` (macOS) or `choco install graphviz` (Windows).
  Without it, only Figure 1 is skipped.
- **Python 3.11–3.12:** Fully supported. The `statistics.median` function used
  in the forecast evaluation is available since Python 3.4.
