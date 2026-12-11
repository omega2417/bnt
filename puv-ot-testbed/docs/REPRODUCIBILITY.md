# Reproducibility Protocol — PUV-OT Agentic Testbed

**Version:** 1.0.0  
**Date:** 2026-12-11  
**Paper:** "Selective Model Updating in Industrial Intrusion Detection under Unreliable Feedback" (MDPI MAKE)

---

## 1. Overview

This document provides a step-by-step reproducibility protocol for all numerical claims in the paper. Three evidence modes are supported — **RETRO**, **REPLAY**, and **UMSF** — and they must never be mixed in a single report.

| Mode | Input | Requires External Data | Stage |
|------|-------|------------------------|-------|
| RETRO | Aggregate CSV tables (bundled) | No | E1 |
| REPLAY | HAI 23.05 test1 stream | Yes (download) | E2–E3 |
| UMSF | Synthetic stream (generated) | No | E4–E6 |

---

## 2. Environment Setup

### 2.1 System Requirements

- Python 3.11+ (tested on 3.11, 3.12, 3.13)
- 4 GB RAM minimum
- ~500 MB disk space (with HAI data: ~2 GB)
- Docker + Docker Compose (optional, for multi-container mode)

### 2.2 Option A: Local Python (venv)

```bash
git clone https://github.com/omega2417/bnt.git
cd bnt/puv-ot-testbed

python -m venv .venv
source .venv/bin/activate    # Linux/macOS
# .venv\Scripts\activate     # Windows

pip install -e ".[test]"
```

### 2.3 Option B: Docker Compose

```bash
cd bnt/puv-ot-testbed
docker-compose build
docker-compose up -d
```

Four containers: `site_a`, `site_b`, `audit`, `scorer`.

### 2.4 Option C: Single Dockerfile

```bash
docker build -t puv-ot-testbed .
docker run --rm -v $(pwd)/output:/app/output puv-ot-testbed puvot retro
```

### 2.5 Verification of Install

```bash
pytest tests/ -v
# Expected: 56 passed
```

---

## 3. Stage E1: RETRO — Aggregate Verification

**Purpose:** Reproduce Tables 1, 5–9 and LOO statistics from bundled CSVs.

**No external data required.** All inputs are in `supplement/`.

```bash
puvot retro --supplement-dir supplement --output-dir output
```

**Expected output** (stdout):

| Claim | Expected Value |
|-------|----------------|
| Targeted N | 75 |
| Targeted net excess | 37 (49.3333 pp) |
| Targeted repair/hold pp | 24.0 / 25.3333 |
| Targeted LOO (pp) | 55.0, 45.0, 45.0, 51.6667, 50.0 |
| Backdoor N | 725 |
| Backdoor net excess | 94 (12.9655 pp) |
| Backdoor repair/hold pp | 9.7931 / 3.1724 |
| Backdoor LOO (pp) | 12.2414, 16.5517, 16.8966, 12.2414, 6.8966 |
| Planning SD=15 → n | 38 sessions, scheduled 43 |

**Byte-exact check** against the original authors' calculated results:

```bash
cd supplement
python check_aggregates.py > /tmp/my_output.txt
diff /tmp/my_output.txt calculated.txt
# Must produce no output (identical)
```

**Output artifact:** `output/retro_results.json`

### Key arithmetic (Table 1 reconstruction)

Equation (3): `Δ_pp = (n_full - n_hold) / N × 100`

- Targeted: (37 - 0) / 75 × 100 = 49.3333 pp
- Backdoor: (94 - 0) / 725 × 100 = 12.9655 pp

Equation (8) verification: `123 − 81 + 46 − 65 = 23` ✓

---

## 4. Stage E2: Gate Logic Verification

**Purpose:** Verify that the PUV-OT gate is deterministic and correct.

```bash
pytest tests/test_gate.py -v
```

**Properties verified:**

1. Exactly one route per proposal (FULL / REPAIR / HOLD)
2. HOLD on timeout (default safe)
3. REPAIR only after FULL fails
4. Protected memory invariant: memory changes only on REPAIR route
5. Hypothesis property tests (100+ random inputs)

---

## 5. Stage E3: REPLAY — HAI 23.05

**Purpose:** Replay PUV-OT decisions on HAI 23.05 test1 stream with 5 seeds.

### 5.1 Data Download

```bash
mkdir -p data
# Download from: https://github.com/icsdataset/hai/tree/master/hai-23.05
# Place test1.csv into data/
```

### 5.2 Execution

```bash
puvot replay --data-dir data --output-dir output --seeds 0,1,2,3,4
```

**Expected:** Reproduces Table 7 dispositions:

| Route | Count |
|-------|-------|
| Full | 871 |
| Repair | 419 |
| Hold | 960 |
| Diverted | 1,379 |
| Deployed | 1,290 |

### 5.3 Deterministic Seeds

Seeds are derived via SHA-256: `H(session ‖ replicate ‖ batch ‖ purpose)`.
Same seed → same route selection → same dispositions.

---

## 6. Stage E4: Agentic Architecture Tests

**Purpose:** Verify agent isolation, signing, and permission boundaries.

```bash
pytest tests/test_agents.py -v
```

**Properties verified:**

1. Orchestrator creates manifest with correct arm randomization
2. Verification agent signs responses with Ed25519
3. Delivery agent rejects duplicates
4. Audit agent detects tampered chains
5. Sealed Scorer uses balanced evaluation sets

---

## 7. Stage E5: UMSF — Pilot

**Purpose:** Run 10 pilot sessions to estimate SD for sample-size planning.

```bash
puvot umsf-pilot --output-dir output --n-sessions 10
```

**Note:** Pilot data is excluded from main analysis.

---

## 8. Stage E6: UMSF — Main Experiment

**Purpose:** Run the full paired UMSF experiment.

### 8.1 Protocol (frozen in `docs/PREREGISTRATION.md`)

- 4 conditions: CT (Clean+Targeted), ST (Stale+Targeted), CL (Clean+Lax), SL (Stale+Lax)
- 150 batches per session
- Identity-check batches: 0–29
- Interruption batches: 40–44
- Recovery window: 45–64

### 8.2 Execution

```bash
puvot umsf-run --output-dir output --n-sessions 43
```

### 8.3 Scoring and Audit

```bash
puvot audit --log-dir output
puvot score --log-dir output
puvot report --output-dir output
```

---

## 9. Figures

**Generate all figures from aggregate data:**

```bash
puvot figures --supplement-dir supplement --output-dir output/figures
```

**Output:**
- `output/figures/Figure_2.png` — Route transition heatmap (Table 5)
- `output/figures/Figure_5.png` — Per-seed disagreement (Table 6)

Figures use TeX Gyre Pagella (or Palatino), 600 DPI, MDPI-compatible sizing.

---

## 10. Full Pipeline (Docker)

```bash
# Build
docker-compose build

# Run RETRO (Mode A)
docker-compose run --rm site_a puvot retro

# Run REPLAY (Mode B, requires data mount)
docker-compose run --rm -v $(pwd)/data:/app/data site_a \
    puvot replay --data-dir /app/data

# Run UMSF (Mode C, full experiment)
docker-compose up site_a site_b audit scorer

# Generate report and figures
docker-compose run --rm site_a puvot report
docker-compose run --rm site_a puvot figures
```

---

## 11. Verification Checklist

| Step | Command | Expected |
|------|---------|----------|
| Install | `pip install -e ".[test]"` | No errors |
| Tests | `pytest tests/ -v` | 56 passed |
| RETRO | `puvot retro` | retro_results.json created |
| Byte-match | `diff <(python supplement/check_aggregates.py) supplement/calculated.txt` | Empty (identical) |
| Figures | `puvot figures` | 2 PNGs in output/figures/ |
| Gate | `pytest tests/test_gate.py` | 14 passed |
| Metrics | `pytest tests/test_metrics.py` | 9 passed |
| Agents | `pytest tests/test_agents.py` | 11 passed |

---

## 12. Determinism Guarantees

1. **Seeds:** All random states derived from SHA-256 hash chain
2. **Gate:** Pure function — same evidence → same route
3. **Learner:** ExtraTreesClassifier with fixed `random_state`
4. **Replay memory:** FIFO with capacity 6000, deterministic eviction
5. **Figures:** Identical PNG bytes given same input

---

## 13. Known Limitations

- REPLAY mode (E3) requires HAI 23.05 test1.csv (~1.5 GB), not bundled
- UMSF (E5–E6) generates new data each run; results will differ by seed
- Docker multi-container mode requires Docker Compose v2+
- Figure fonts: TeX Gyre Pagella preferred; falls back to DejaVu Sans

---

## 14. Contact

For reproducibility issues, file a GitHub issue or contact the paper authors.

---

## 15. File Manifest

```
puv-ot-testbed/
├── pyproject.toml              # Build config, dependencies
├── policy.yaml                 # Locked PUV-OT thresholds
├── Dockerfile                  # Single-container build
├── docker-compose.yml          # Multi-container orchestration
├── README.md                   # Project overview
├── docs/
│   ├── PREREGISTRATION.md      # Frozen UMSF protocol
│   ├── RUNBOOK_UA.md           # Ukrainian usage instructions
│   └── REPRODUCIBILITY.md     # This document
├── supplement/
│   ├── Table_1.csv             # Paired diversion counts
│   ├── Table_5.csv             # Route transition matrix
│   ├── Table_6.csv             # Per-seed disagreements
│   ├── Table_7.csv             # Update dispositions
│   ├── Table_8.csv             # Stream errors
│   ├── check_aggregates.py     # Independent verification script
│   ├── calculated.txt          # Expected output (byte-exact reference)
│   ├── S1_Arithmetic.md        # Numerical audit
│   ├── S2_Design.md            # UMSF design
│   ├── session_template.csv    # Empty template
│   ├── decision_template.csv   # Empty template
│   └── score_template.csv      # Empty template
├── src/puvot/
│   ├── __init__.py
│   ├── cli.py                  # Typer CLI entry point
│   ├── seeds.py                # SHA-256 seed derivation
│   ├── crypto.py               # Ed25519 signing, hash chains
│   ├── ledger.py               # Append-only JSONL ledger
│   ├── gate.py                 # PUV-OT gate (FULL/REPAIR/HOLD)
│   ├── routes.py               # Route application logic
│   ├── metrics.py              # Equations (1)–(9)
│   ├── retro.py                # Mode A RETRO
│   ├── stream.py               # HAI 23.05 data loading
│   ├── features.py             # Feature engineering (172 dims)
│   ├── learner.py              # Adaptive learner + replay memory
│   ├── synth.py                # Synthetic stream generator
│   ├── transport.py            # Inter-agent messaging
│   ├── figures.py              # Figure generation
│   ├── replay_hai.py           # Mode B REPLAY
│   └── agents/
│       ├── orchestrator.py     # Experiment orchestration
│       ├── replay.py           # Online learning agent
│       ├── verification.py     # Signed audit responses
│       ├── delivery.py         # Record delivery
│       ├── audit.py            # Integrity verification
│       ├── scorer.py           # Sealed evaluation
│       └── analyst.py          # Read-only analysis
└── tests/
    ├── test_retro.py           # E1 tests (16 assertions)
    ├── test_gate.py            # E2 tests (14 assertions)
    ├── test_metrics.py         # Equations tests (9 assertions)
    ├── test_crypto_ledger.py   # Crypto tests (6 assertions)
    └── test_agents.py          # Agent tests (11 assertions)
```
