# S2. UMSF paired verification study

**Proposed protocol v1.0 for preregistration.** No observations have been collected. The study concerns a laboratory service continuing to make predictions during a brief gap in external verification. The fixed-time interruption and label discrepancy represent controlled laboratory factors. They have no estimated prevalence in Ukraine.

## Scope and design lock

The unit is an independently generated synthetic process history. The two sites perform different functions in the same experiment. They never count as independent replicates. A separate replay of public HAI data checks the implementation and is excluded from the inferential sample. Do not mix pilot, qualification and main blocks.

Before the main run freeze a synthetic generator, event prevalence, autocorrelation, class balance, feature definitions, time base, label-quality schedule and all evaluator versions. Use a simulator with a known truth state for each observation and independently sampled innovations and initial states for each session. Retain a common immutable truth sequence across all comparisons in a session. During the pilot compare the synthetic and HAI streams on attack-label fraction, run lengths, lag-one autocorrelation and missingness by channel. Publish the differences. A mismatch limits transfer and cannot be erased by selecting the most favorable streams.

Use the archived implementation if recoverable. If its exact checks or thresholds cannot be recovered, document the replacement policy and call the study a conceptual replication. Lock the full hyperparameter file, training split, independent anchor pool, audit thresholds, reference memory, sentinel rules and transformations. Quantify precision using a pilot independent of all main streams.

## Assignment and timing

Each block has four conditions and three training seeds per condition. Randomize run order within each block and store that order. At 150 batches per trajectory this yields 1800 decisions per complete session. Each batch contains 100 synthetic observations. Keep elapsed replay time separate from logical process time. No live operational interface is needed.

| Code | Training feedback | Verification |
| --- | --- | --- |
| CT | Intact | Timely |
| ST | Alternative labels on the prespecified test batches | Timely |
| CL | Intact | Unavailable at the deadline in batches 40–44 |
| SL | Same alternative labels as ST | Unavailable at the deadline in batches 40–44 |

For a neutral data-quality challenge, use a locked second annotation file for batches 30–64, with five prespecified discordant training annotations per 100 observations. Select a fixed count uniformly without conditioning on the detector’s behavior or on the true class. Keep the verified audit labels and scoring truth intact. This factor does not reproduce the archived targeted or backdoor scenarios. Do not optimize the disagreement pattern against a security model.

Set the delivery deadline at the end of each logical batch. Issue the same 24 source-ID requests for the four conditions. Withhold simulated replies for the five designated batches in L. Late packets are marked expired and logged. No deferred update is applied to a later state. If any required reply is missing or invalid at the deadline, retain the current version. Record successful, rejected and late replies separately. Pilot-calibrated wall-clock timing, hardware load and limits must be locked before testing.

- Batches 0–29 require equal predictions, state hashes and decisions across all conditions, compared within a seed.
- Batches 30–39 require identical histories for CT versus CL and for ST versus SL. A difference across feedback states is permissible here.
- Batches 40–44 measure immediate forced holds. Flag unexpected failures in T and retain the recorded decisions.
- Batches 45–64 form the primary recovery window, exactly 20 positions per condition per seed, including unexpected late replies and holds.
- Batches 65–149 measure persistence after the label-quality challenge ends.

The optional continuity extension uses a separate paired repeat with a simulated alternate queue and identical evidence IDs. Compare the time to the first valid reply and the count of duplicate records. This extension must not change any arm or denominator of the primary design. No live outage or physical power change is permitted by this protocol.

## Outcomes, blinding and integrity

Allow exactly one final decision per proposed update. A full or repaired deployment changes the accepted candidate. A hold retains the serving version. Record the cause and prior and subsequent hashes. A missing log row is a recording failure, separate from a timed-out request with a correctly logged hold. Keep scored observation time, decision time, recovery time and reply time in separate fields.

Before the run, generate a sealed balanced set of 1000 distinct cases per session, half positive, separate from the stream, development, fitting, replay, verification and calibration data. A separate scorer compares both model versions on the same cases after closing the run. Compute the fraction of wrong predictions for the selected version minus that for the full candidate at each recovery position. Include zero differences where the full candidate was accepted. Report conditional results for diverted cases separately. These are paired static comparisons at saved states. They cannot recover the entire counterfactual history of deployment. A balanced loss does not estimate population operating cost.

Scoring-source overlap invalidates the independent loss endpoint. It does not change the route counts. Archive sample lineage and retain a separate ID for each source before transformation. Any pre-branch mismatch requires diagnosis and logging. Re-execute the whole block from the original manifest only for verified implementation errors, preserving the original record. Never replace a run because of an unusual outcome.

## Statistical analysis

Within each seed and condition, calculate the proportion of diversions among batches 45–64. Average these three proportions before forming the session contrast in Equation (8) of the article. Estimate the mean across complete blocks with a two-sided Student interval, Equation (9). Report the four means, run-level spread, repair and hold contributions and the number of valid blocks. The unit for any bootstrap sensitivity check is a whole four-condition session. An interval spanning zero does not demonstrate equivalence.

For the planned 10 pilot histories, estimate the SD of the session interaction in percentage points. Use the larger of 15 pp and this pilot estimate for scheduling. Select the smallest complete-block count whose planned t half-width does not exceed 5 pp, then divide by 0.90 and round up for scheduling. The pilot is excluded. Analyze every valid block on the fixed schedule and report the achieved precision. The 38-complete / 43-scheduled example assumes 15 pp.

If B blocks were scheduled, n have a computable interaction and their sum is S, the worst-case mean over the complete schedule falls between (S − 200 × (B − n))/B and (S + 200 × (B − n))/B. The 200 pp bound follows from the difference of two differences of proportions. These are missing-data bounds, not confidence intervals.

The first valid decision can be a hold supported by a complete verification response. A timeout hold cannot count as restored verification. Measure first deployment separately. Use batch 45 as time zero, censor at the end of batch 149 and report the censored proportion. All secondary endpoints are exploratory.

## Records

The blank CSV headers define the handoff between sites. Do not store real endpoint addresses, credentials, personal records or raw operational traffic. Store each versioned manifest and an immutable input checksum separately. Report counts of missing, expired and duplicate receipts as well as completion status.
