# UMSF Study Preregistration

**Protocol version:** 1.0.0
**Status:** Frozen before data collection. No UMSF observations have been collected.
**Protocol hash (SHA-256):** To be computed after final review and recorded in manifest.json.

## Design

See `supplement/S2_Design.md` for the full protocol specification.

### Key parameters (from policy.yaml)

- 150 batches per session, 100 observations per batch
- 4 matched conditions: CT, ST, CL, SL
- 3 training seeds per condition
- Identity check: batches 0-29
- Interruption: batches 40-44 (CL, SL only)
- Primary recovery window: batches 45-64
- Persistence: batches 65-149
- 10 pilot sessions (excluded from main estimate)
- Target half-width: 5 pp
- Minimum SD assumption: 15 pp
- Planning sample: 38 complete / 43 scheduled (at SD = 15 pp)

### Analysis plan

1. Primary estimand: Equation (8) session interaction Y_j
2. Confidence interval: Equation (9) with Student t
3. All valid sessions analyzed on fixed schedule
4. Missing-data bounds per Equation (S +/- 200*(B-n))/B
5. No runs discarded for unexpected outcomes

### Integrity checks

- Pre-branch identity (batches 0-29)
- Hash-chain verification on all logs
- Source-overlap audit of sealed scoring set
- Manifest policy-hash verification
