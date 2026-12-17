# TRU-OT: Transactional Rollout and Update for Operational Technology

Formally verified protocol for safe version transitions of adaptive cybersecurity
models in operational technology environments.

Companion software to the paper: *"Formal Verification of a Transactional Update
Lifecycle for Adaptive Cybersecurity Models in Operational Technology"*
(Journal of Cybersecurity and Privacy, 2026).

## Quick Start

```bash
# Install
pip install -e ".[all]"

# Run model checker - verify all 11 configurations
truot model check --all

# Run full 2^8 factorial analysis (256 combinations)
truot model factorial

# Run Experiment A: crossed fault injection (6336 trials)
truot experiment a --reps 3

# Run Experiment B: random process kills
truot experiment b --uninterrupted 300 --kills 600

# Generate analysis summary
truot report
```

## What This Project Contains

### Finite-State Model (`truot/model/`)

A Python implementation of the TRU-OT finite transition system with 11 state
variables, 8 controls, and 8 checkable invariants. Exhaustive breadth-first
search explores all reachable states and finds shortest counterexample traces.

**Key results:**
- Full TRU-OT: 21 states, 35 transitions, **0 invariant violations**
- Naive replacement: 48 states, 72 transitions, **8/8 invariants violated**
- Staged deployment: 21 states, 33 transitions, **5/8 invariants violated**

### Executable Prototype (`truot/prototype/`)

A Linux process implementing the update agent with:
- Ed25519 signatures and SHA-256 digests
- Durable file operations with fsync
- Atomic pointer replacement via `os.replace`
- Append-only hash-chained journal
- Sentinel-contract verification
- Shadow canary execution

### Experiments (`truot/analysis/`)

- **Experiment A**: 11 configurations x 4 candidate classes x 6 fault conditions
  x 8 crash points x 3 repetitions = 6,336 fault-injection trials
- **Experiment B**: 3 switch mechanisms x 3 bundle sizes, with concurrent reader
  polling and random SIGKILL at a uniform fraction of the update time

### Analysis Tools

- Conformance checking against model's reachable state space
- Clopper-Pearson exact confidence intervals
- Shapley value attribution for each control
- Recovery time measurement

## Requirements

- Python >= 3.11
- NumPy >= 1.24
- cryptography >= 41.0
- Linux (for `os.fork`, `os.replace`, `fsync`)

Optional for analysis:
- SciPy >= 1.11
- Matplotlib >= 3.8

## Project Structure

```
truot/
├── model/          # Finite-state model and verification
├── prototype/      # Executable update-agent prototype
├── analysis/       # Experiment runners and statistics
├── cli/            # Command-line interface
├── figures/        # Figure generation scripts
├── tests/          # Unit and integration tests
├── data/           # Result files
├── tla_spec/       # TLA+ specification
└── docs/           # Documentation
```

## Running Tests

```bash
# Unit tests
pytest tests/unit/ -v

# Integration tests (requires Linux, uses os.fork)
pytest tests/integration/ -v -m integration

# All tests with coverage
pytest tests/ -v --cov=truot
```

## Reproducibility

The model and Experiment A are deterministic. Counts must match exactly.
Experiment B measures real time; gap durations and failure counts vary between
machines, but the pattern is consistent: gaps in nearly every switch for
stop-copy-start and in-place rewrite, none for atomic rename.

**Warning**: This is research code. The prototype must not be used in production.
SIGKILL stops a process but does not simulate power loss.

## Citation

```bibtex
@article{truot2026,
  title   = {Formal Verification of a Transactional Update Lifecycle for
             Adaptive Cybersecurity Models in Operational Technology},
  journal = {Journal of Cybersecurity and Privacy},
  year    = {2026},
  volume  = {6},
}
```

## License

MIT License. See [LICENSE](LICENSE).
