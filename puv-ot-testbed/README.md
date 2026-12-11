# PUV-OT Testbed

Reproducible research software for the article:

> **Selective Model Updating in Industrial Intrusion Detection under Unreliable Feedback**
> Machine Learning and Knowledge Extraction (MDPI MAKE)

## Overview

This testbed implements the predeployment update verification policy for operational technology (PUV-OT) and provides three evidence modes:

| Mode | Description | Data source |
|------|-------------|-------------|
| **RETRO** | Recompute Tables 1, 2, 5-9 and leave-one-out from aggregate CSVs | Supplement tables |
| **REPLAY** | Re-implementation of PUV-OT on public HAI 23.05 test1 | HAI dataset |
| **UMSF** | Prospective paired experiment with agentic architecture | Synthetic streams |

Every output artifact carries `evidence_mode in {RETRO, REPLAY, UMSF, PILOT}`. Mixing modes in a single report is a build error.

## Quick start

```bash
cd puv-ot-testbed
pip install -e ".[test]"

# Run RETRO mode (no external data needed)
python -m puvot.cli retro

# Run all tests
pytest tests/ -v
```

## Repository structure

```
puv-ot-testbed/
  pyproject.toml            # Python 3.11; numpy, pandas, scikit-learn, etc.
  policy.yaml               # Locked thresholds (SHA-256 in manifest)
  src/puvot/
    __init__.py
    stream.py               # HAI 23.05 loading and batch creation
    features.py             # 86 channels + first differences
    learner.py              # ExtraTreesClassifier with replay memory
    gate.py                 # Deterministic admission gate (Section 2.2)
    routes.py               # Route execution: full / repair / hold
    metrics.py              # Equations (1)-(9) from the manuscript
    retro.py                # Mode A: RETRO
    replay_hai.py           # Mode B: REPLAY
    synth.py                # Synthetic stream generator
    figures.py              # Figures 2-6 (Palatino/Pagella, 600 DPI)
    transport.py            # Local asyncio queues or NATS
    crypto.py               # Ed25519 signing and hash chains
    ledger.py               # Append-only JSONL ledger
    seeds.py                # Deterministic seed derivation
    cli.py                  # CLI: puvot retro | replay | umsf | audit | ...
    agents/
      orchestrator.py       # Locks manifest, randomizes arm order
      replay.py             # Replays stream, trains candidates, calls gate
      verification.py       # Answers audit requests, signs replies
      delivery.py           # Delivers signed records between sites
      audit.py              # Reconciles hashes, manifests, lineage
      scorer.py             # Sealed scorer (after run closes)
      analyst.py            # Read-only report drafting
  tests/
    test_retro.py           # E1: RETRO table recomputation
    test_gate.py            # E2: Gate unit + property tests
    test_metrics.py         # Equations (1)-(9) verification
    test_crypto_ledger.py   # Crypto and ledger integrity
    test_agents.py          # E4: Agent basic tests
  supplement/               # Archived aggregate tables and scripts
  figures/                  # Manuscript figures
  docs/
    PREREGISTRATION.md      # Frozen UMSF protocol
    RUNBOOK_UA.md           # Usage instructions (Ukrainian)
  docker-compose.yml        # 4-container deployment
  Dockerfile
```

## Key design decisions

1. **Three evidence modes are never mixed.** RETRO uses only aggregate tables. REPLAY uses HAI data. UMSF generates new data.

2. **Gate is deterministic.** The admission function `gate(policy, evidence)` returns exactly one route per proposal. No agent can alter thresholds or labels.

3. **Protected memory changes only after repair.** Not after full deployment, not after hold.

4. **Agents have narrow permissions.** Each agent has an explicit CAN/CANNOT list (see `agents/` docstrings and Section 3 of the prompt).

5. **All logs are append-only** with hash chains and Ed25519 signatures.

6. **No fabricated results.** Empty cells remain empty. UMSF results appear only after real execution.

## Claims traceability

| Manuscript claim | File / Function | Test |
|---|---|---|
| Eq (1)-(5): Z, n_ab, I_s, I_c, Delta, D | `metrics.py` | `test_metrics.py::TestEquations` |
| Eq (6): Delta = Delta_R + Delta_H | `metrics.py::decompose_delta` | `test_retro.py::TestNetExcess::test_delta_decomposition` |
| Eq (7): leave-one-run-out | `metrics.py::leave_one_run_out` | `test_retro.py::TestLOO` |
| Eq (8)-(9): Y_j and t-interval | `metrics.py::session_interaction`, `t_interval` | `test_metrics.py` |
| Table 1 from Table 5 | `retro.py::recompute_table1` | `test_retro.py::TestTable1` |
| n_ab sums to 75/725 | `retro.py` | `test_retro.py::test_targeted_n_sums_to_75` etc. |
| 123 - 81 + 46 - 65 = 23 | `metrics.py` | `test_retro.py::test_check_123_81_46_65` |
| Table 7: routes sum to 450 | `retro.py::verify_table7` | `test_retro.py::TestTable7` |
| Exactly one route per proposal | `gate.py::gate` | `test_gate.py::TestGateExactlyOneRoute` |
| Hold on timeout | `gate.py::gate` | `test_gate.py::test_hold_on_timeout` |
| Repair only after full fail | `gate.py::gate_repair` | `test_gate.py::TestRepairOnlyAfterFullFail` |
| Protected memory on repair only | `routes.py::apply_route` | `test_gate.py::TestProtectedMemory` |
| Property: exactly one route | `gate.py` | `test_gate.py::TestPropertyInvariants` |
| Planning: SD=15 -> n=38, sched=43 | `retro.py::compute_planning` | `test_retro.py::TestPlanning` |
| Hash-chain integrity | `ledger.py` | `test_crypto_ledger.py::TestLedger` |
| Agent identity check | `orchestrator.py` | `test_agents.py::TestOrchestrator` |
| Sealed scoring overlap | `audit.py` | `test_agents.py::TestAudit` |

## Open questions

1. **Archived decision logs.** The original per-decision logs from the HAI 23.05 study are not publicly available. RETRO mode uses only the aggregate tables.
2. **Software versions.** Exact Python and scikit-learn versions used in the original study are not documented in the manuscript.
3. **Data licensing.** HAI 23.05 dataset licensing terms should be confirmed before redistribution.
4. **Synthetic generator calibration.** The synthetic generator for UMSF needs pilot validation against HAI statistics.

## License

MIT
