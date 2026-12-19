# haiduk-systems-resilience

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.XXXXXXX.svg)](https://doi.org/10.5281/zenodo.XXXXXXX)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Software S1 for the manuscript *How Partner Authority and Feedback Delay Shape Incident Decisions in Cross-Border Digital Services* (submitted to *Systems*, MDPI).

One command regenerates every number quoted from the public-data replay, Tables 5–8 and Figures 1–7, then runs the unit tests that compare the regenerated outputs with the values printed in the manuscript.

```bash
python -m pip install -r requirements.txt   # Matplotlib and NumPy, only for figures
python run_all.py                           # results, figures, tests
python run_all.py --no-figures              # standard library only
```

Figure 1 also needs the Graphviz `dot` executable. Without it, Figure 1 is skipped and the other figures are drawn. Tested with Python 3.13, Matplotlib 3.11, NumPy 2 and Graphviz 2.43; the analysis code itself uses only the standard library.

## Interactive notebook

An annotated Jupyter notebook walks through every analysis step with inline commentary linking each cell to the manuscript section it supports:

```bash
pip install jupyter
jupyter notebook notebook/analysis.ipynb
```

## Layout

| Path | Contents |
|---|---|
| `data/` | Frozen inputs (snapshot of 19 December 2026). `incidents_2023_2025.csv`: 49 rows of the Google BigQuery product history; `bulletins_2024_2025.csv`: first two archived updates of 11 incidents; `extension_2026.csv`: three records displayed under 2026. Do not edit; add new periods as separate files. |
| `software/reproduce.py` | Chronological forecast evaluation (fixed, last-event and rolling median), bulletin gaps and deadline counts → `results/predictions.csv`, `forecast_errors.csv`, `event_replay.csv`, `deadline_counts.csv` |
| `software/metadata.py` | Snapshot reader, eligibility rule and back-test used by `reproduce.py`; optional search CLI |
| `software/interface.py` | Resilience profile of the notification interface: on-time share Φ_p(D, h), the assume–guarantee check T_M + H ≤ D and the deadline for a 50% share → `results/interface_resilience.csv` (Table 8) |
| `software/decision.py` | Four-procedure replay of 12 June 2025 and its Pareto fronts {W,M}, {W,U}, {P}, {P} |
| `software/thesis_check.py` | Pairwise dominance checks for the criterion vectors reported in the dissertation (Section 3.1) |
| `software/github_case.py` | Arithmetic for the GitHub October 2018 recovery record (Section 3.5) |
| `software/figures.py`, `software/system.dot` | Figures 1–7 as PNG (600 dpi) and editable SVG → `figures/` |
| `notebook/analysis.ipynb` | Jupyter notebook: interactive walkthrough of the full analysis with commentary |
| `tests/test_results.py` | Unit tests for the quoted numbers (92/93, MAE/MedAE, gap range, Table 8, contract condition) |
| `run_all.py` | Runs all steps in order, then the tests |
| `REPRODUCE.md` | Step-by-step reproducibility protocol |
| `CITATION.cff` | Citation metadata (CFF format) |
| `.zenodo.json` | Zenodo deposit metadata |
| `codemeta.json` | CodeMeta scholarly software metadata |

## Figures

| File | Manuscript | Source |
|---|---|---|
| `fig1_system` | Figure 1, decision and feedback across the service boundary | `software/system.dot` |
| `fig2_resilience_map` | Figure 2, resilience-stage map (author's interpretation) | coded in `figures.py` |
| `fig3_publication_gaps` | Figure 3, gap between the first two updates | `results/event_replay.csv` |
| `fig4_timeline_june2025` | Figure 4, event chain of 12 June 2025 | provider timestamps, modeled procedures |
| `fig5_forecast_errors` | Figure 5, forecasts per incident and slope charts of errors | `results/predictions.csv`, `forecast_errors.csv` |
| `fig6_contract_region` | Figure 6, contract regions in the (r, h) plane | `results/event_replay.csv` |
| `fig7_resilience_curve` | Figure 7, empirical resilience curves Φ_p(D, h) | `results/event_replay.csv` |

## Scope

The 96 synthetic configurations of the factorial experiment (RQ1) come from the dissertation manuscript. This project reproduces only the published frequency counts and selected dominance checks, not the original 96-row computation. The 15-minute deadline, the 12- and 4-minute work times and the handoff delays are scenario assumptions, not measurements at an institution.

## Reproducibility

See [`REPRODUCE.md`](REPRODUCE.md) for the full step-by-step verification protocol, including environment requirements, hash verification and platform notes.

## Citation

If you use this software, please cite both the article and this archive:

> Haiduk, O. How Partner Authority and Feedback Delay Shape Incident Decisions in Cross-Border Digital Services. *Systems* **2026**. Software archive: [https://doi.org/10.5281/zenodo.XXXXXXX](https://doi.org/10.5281/zenodo.XXXXXXX)

See [`CITATION.cff`](CITATION.cff) for machine-readable citation metadata.

## Licence

[MIT](LICENSE)

---

## Коротко українською

Програмний проєкт до статті. Команда `python run_all.py` у кореневій папці відтворює всі розрахунки, таблиці 5–8 і рисунки 1–7. Після цього вона запускає 7 тестів, які звіряють отримані числа з рукописом. Вхідні дані в `data/` зафіксовано станом на 19.12.2026. Результати й рисунки генеруються автоматично, тому вручну їх не редагують.

Інтерактивний блокнот Jupyter (`notebook/analysis.ipynb`) покроково проходить усі етапи аналізу з коментарями до відповідних розділів рукопису. Протокол відтворюваності — у файлі `REPRODUCE.md`.

Ліцензія: MIT. Метадані для цитування: `CITATION.cff`. Метадані Zenodo: `.zenodo.json`.
