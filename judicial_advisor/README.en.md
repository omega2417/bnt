# Advisor for judicial review of automated decisions

A research prototype that helps a judge or court assistant check whether every relevant question has been asked about a digital rule that automatically changed a person's legal status. It implements the framework of an accompanying manuscript on Ukrainian public registers: six areas of oversight, three linked records, an algorithm record and a conformity test. The interface and the full report are in Ukrainian; the demo notebook, result tables and figures are in English.

The tool **does not suggest an outcome**, does not weigh evidence and contains no AI. An answer without a cited source is treated as an evidence gap, not as a fact.

## Run

Python 3.10 or later, no other dependencies.

```bash
python3 -m advisor serve                               # interface at http://127.0.0.1:8000
python3 -m advisor assess examples/ukraine_2026.json   # the Ukrainian case
python3 -m advisor validate                            # rerun the validation, rewrite reports/
python3 -m unittest                                    # tests
```

## Demo notebook

`notebooks/demo.ipynb` is stored with its outputs; `notebooks/demo.html` opens in any browser. To rerun it:

```bash
pip install -r requirements-demo.txt
jupyter lab notebooks/demo.ipynb
python3 -m advisor validate --figures                  # rebuild tables and figures
```

Result tables are in `reports/tables/` (CSV), figures in `reports/figures/` (PNG and SVG).

![Grounds covered by the manuscript framework](reports/figures/fig2_ground_coverage.png)

## Validation results

| Check | Result |
|---|---|
| Decided cases where the signal is consistent with the outcome | 7 of 7 |
| Grounds relied on by the courts or commission that the manuscript's six areas cover | 18 of 24 |
| Deliberately broken rule versions caught, all scenarios | 13 of 13 |
| The same, typical scenarios only | 2 of 13 |

The uncovered grounds concern non-discrimination, proportionality and data protection impact assessment. The tool adds three criteria for them.

## Limitations

- The developer coded the cases knowing their outcomes. The 7 of 7 figure shows internal consistency, not predictive accuracy.
- No judges took part. The linked-records experiment is a simulation with assumed parameters and a programmed reviewer.
- Most international sources were checked only through search excerpts. `advisor/data/sources.json` states the level of verification for each source.
- The Ukrainian judgment was under cassation review as of 24 December 2026.
- `docs/coding_protocol.md` (in Ukrainian) sets out a protocol for independent blind coding, which has not yet been carried out.

## Generative AI statement

The code, case coding and report were prepared with Claude (Anthropic) on the basis of the manuscript. The authors should check the content before publication and are responsible for it.

## License

MIT, see `LICENSE`.
