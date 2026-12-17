# TLA+ Specification

The TLA+ specification of TRU-OT uses the same eleven state components as the
Python model. Safety is expressed by the invariants I1-I8. Completion is a
liveness property checked under weak fairness of internal progress.

## Specification

```
Spec ≜ Init ∧ □[Next]_vars ∧ WF_vars(Advance)

Completion ≜ (q = sandbox) ↝ (q = idle ∧ x ≠ incomplete)
```

## TLC Configuration

The reported runs used TLC 2.19 (tla2tools 1.7.4, rev. 5a47802), Java 21,
and one worker.

| Configuration | Generated | Distinct | Result |
|---|---|---|---|
| Atomic | 35 | 21 | I1-I8 hold; completion; return to idle |
| Atomic with outcome observer | 44 | 23 | Every request confirmed or rolled back |
| Atomic without fairness | 35 | 21 | Indefinite waiting in sandbox admitted |
| Nonatomic, full graph | 36 | 23 | Completion under fairness |
| Nonatomic, checking I1 | 13 | 10 | Violation found; search stopped |

## Files

The original TLA+ modules, TLC configurations, logs, and graph comparison
script should be placed here. See the manuscript Section 3.8 and Appendix B.

Reference: https://github.com/tlaplus/tlaplus/releases/tag/v1.7.4
