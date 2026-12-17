# TRU-OT Architecture

## Overview

TRU-OT (Transactional Rollout and Update for Operational Technology) is a formally
verified protocol for safe version transitions of adaptive cybersecurity models
in operational technology environments.

## Project Structure

```
truot/
├── model/              # Finite-state model and verification
│   ├── state.py        # State vector, domains, candidate classes
│   ├── transitions.py  # Transition relation (Next = Submit ∨ Verify ∨ ...)
│   ├── invariants.py   # Eight invariants I1-I8
│   ├── explorer.py     # BFS reachability, trace extraction
│   ├── factorial.py    # 2^8 factorial analysis, Shapley values
│   └── relaxations.py  # Eight relaxed trust assumptions R1-R8
│
├── prototype/          # Executable prototype (Linux, Python)
│   ├── crypto.py       # Ed25519 signing, SHA-256 digests
│   ├── storage.py      # Durable file primitives, Store class
│   ├── detector.py     # Synthetic telemetry, sentinel contract
│   ├── journal.py      # Append-only hash-chained journal
│   ├── agent.py        # Update agent: the full transaction
│   └── observer.py     # External observer (mapping α)
│
├── analysis/           # Experiment runners and statistical analysis
│   ├── experiment_a.py # Crossed fault injection (6336 trials)
│   ├── experiment_b.py # Random process kills (3 mechanisms × 3 sizes)
│   └── results.py      # Aggregation, Clopper-Pearson CIs
│
├── cli/                # Command-line interface
│   └── main.py         # Subcommands: model, experiment, analyze, report
│
├── figures/            # Figure generation scripts
├── tests/              # Unit and integration tests
├── data/               # Result files (JSON, JSONL)
├── tla_spec/           # TLA+ specification files
└── docs/               # Documentation
```

## Layers of Evidence

| Layer | Activity | What it shows | Status |
|-------|----------|---------------|--------|
| L1 | Exhaustive BFS exploration | Whether forbidden states are reachable | Implemented |
| L2 | 256 control combinations, Shapley analysis | Which controls are necessary/sufficient | Implemented |
| L3 | Single-host prototype with fault injection | Whether code reproduces model predictions | Implemented |
| L4 | Two-site laboratory testbed | Recovery on real equipment | Planned |

## Key Invariants

| ID | Property | Forbidden state |
|----|----------|-----------------|
| I1 | Active model exists | a = none |
| I2 | Active model is safe | h = unsafe |
| I3 | Valid signature | σ = 0 |
| I4 | Gates completed | candidate active without v=1 ∧ k=1 |
| I5 | Snapshot available | candidate active without r=1 |
| I6 | Trusted memory | m = tainted |
| I7 | Journal complete | ℓ = 0 |
| I8 | Commit consistency | committed ⊕ candidate mismatch |

## Eight Controls

1. **Signature check** (sig) - Ed25519 digest verification
2. **Predeployment verification** (ver) - Sentinel contract testing
3. **Immutable snapshot** (snap) - Restorable copy of previous version
4. **Atomic switch** (atom) - Compare-and-swap via rename
5. **Postdeployment monitor** (mon) - Runtime contract evaluation
6. **Emergency model** (emg) - Signed conservative fallback
7. **Deferred memory commit** (mem) - Memory changes only at commit
8. **Append-only journal** (jrn) - Hash-chained transition log

## Protocol Flow

```
Submit → Verify → Snapshot → Canary → Commit → Monitor → Stabilize
  ↓         ↓                                      ↓
Reject    Reject                              Rollback/Emergency
```

The current version serves throughout preparation. The candidate runs in
shadow mode on a read-only copy of the stream. One atomic operation
changes the active pointer, marker, and memory.
