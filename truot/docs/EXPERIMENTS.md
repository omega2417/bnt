# Experiments

## Experiment A: Crossed Fault Injection

Crosses 11 configurations x 4 candidate classes x 6 fault conditions x
8 crash points (+ no crash) x 3 repetitions = 6,336 trials.

### Candidate Classes

| Class | Safety | Signature | Weights | Memory |
|-------|--------|-----------|---------|--------|
| SS | Safe | Signed | GOOD | Clean |
| SU | Safe | Unsigned | GOOD | Clean |
| US | Unsafe | Signed | BLIND | Poisoned |
| UU | Unsafe | Unsigned | BLIND | Poisoned |

### Fault Conditions

1. **none** - No fault injected
2. **tamper_verify** - Artifact replaced after verification (SS only)
3. **tamper_canary** - Artifact replaced after canary (SS only)
4. **degrade** - Runtime shift applied after commit
5. **snapshot_loss** - Snapshot directory removed after commit
6. **loss_and_degrade** - Both snapshot loss and degradation

### Crash Points

Injected via SIGKILL at: sandbox, verified, snapshot, canary, prepared,
switching, active.

### Expected Results

All 11 configurations agree with model predictions on which invariants
are violated. All 17,511 observed serving states map to reachable states
of the corresponding model (kappa_s = 1).

## Experiment B: Switch Mechanism Under Random Kills

Compares three ways to switch versions with a concurrent reader process
and random SIGKILL.

### Switch Mechanisms

1. **Stop, copy, start** - Remove pointer, copy bundle, write pointer
2. **In-place pointer rewrite** - Copy bundle, overwrite pointer
3. **Atomic rename** - Copy bundle, `os.replace` pointer

### Design

- 3 bundle sizes: 0.1 MB, 1 MB, 10 MB
- Phase 1: 300 uninterrupted switches per cell (measure gap duration)
- Phase 2: 600 kills per cell at random fraction u ~ U[0,1] of median update time
- Seed: 20261217

### Expected Results

| Mechanism | Gaps | No valid version after kill |
|-----------|------|---------------------------|
| Stop, copy, start | Every switch | 50-94% of kills |
| In-place pointer | Most switches | 0.2-0.3% of kills |
| Atomic rename | None | 0 of 1788 kills |

The upper bound on failure probability for atomic rename:
p_U = 1 - 0.05^(1/n) < 0.17% at 95% confidence.

## Running

```bash
# Quick validation (1 rep, ~30s)
truot experiment a --reps 1

# Full run (3 reps, ~80s)
truot experiment a --reps 3

# Experiment B (~5.5 min)
truot experiment b --uninterrupted 300 --kills 600
```
