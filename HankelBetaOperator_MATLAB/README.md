# Hankel / Fekete–Szegő bounds for a fractional power of a beta-type integral operator — MATLAB companion code

Reproduction code for the manuscript

> F. O. Salman, *Second Hankel Determinant and Fekete–Szegő Problem for Analytic
> Functions Associated with a Fractional Power of a Beta-Type Integral Operator*.

The project recomputes **every table (1–5) and figure (1–4)** of the manuscript,
adds five explanatory figures, and compares the computed numbers with the values
printed in the paper (21 automatic checks).

*Українською — див. розділ [«Коротко українською»](#коротко-українською) нижче.*

## Quick start (one cell)

1. Unzip the archive and open the folder in MATLAB.
2. Open `main.m` and press **Run** (F5), or type `main` in the Command Window.
   The file is a single cell, so **Ctrl+Enter** also runs everything.

Alternative: `main_single_file.m` contains the same program with all functions
inlined — one file that can be pasted into MATLAB / MATLAB Online and run as is.

| | |
|---|---|
| Requirements | base MATLAB R2016b or newer, **no toolboxes**; also runs in GNU Octave ≥ 7 |
| Run time | about 1–3 minutes |
| Output | `results/figures/*.png`, `results/tables/*.csv`, `results/run_log.txt` |
| Settings | top of `main.m`: `cfg.seed` (2026), `cfg.N` (2·10⁵), `cfg.nStarts` (80), `cfg.showFigures` |

## What the code does

Notation: `Phi_n = (m)_{n-1}/(m+j)_{n-1}` are the multipliers of `T_{m,j}`;
`f` belongs to the class `R^alpha_{m,j}(beta)` iff `Re (T^alpha f)'(z) > beta`,
which is equivalent to `a_n = (1-beta) c_{n-1} / (n Phi_n^alpha)` for a
Carathéodory function `p(z) = 1 + c_1 z + c_2 z^2 + ...` (eq. (18)).

| Step (function in `src/`) | Paper | What is computed and checked | Output |
|---|---|---|---|
| `hb_sec1_operator` | Sec. 2.2, Table 1 | multipliers, ratios κ, ρ, σ, threshold α₀; the integral (10) is evaluated by quadrature and compared with the series (11); Stirling asymptotics | `table1_multipliers.csv`, `figA1_multipliers.png` |
| `hb_sec2_class` | Sec. 2.3 | bijection between the class and Carathéodory functions; `Re (T^α f)' > β` on the disk; images of circles under the extremal function for α = −1, 0, 1 | `figA2_class_and_extremal_maps.png` |
| `hb_sec3_lemmas` | Sec. 3, Fig. 3 | identity (21) at random points; witness (20); numerical supremum of `|τ c1 c3 − c2²|` (Lemma 6) and of `|c3 − 2B c1 c2|` (Lemma 7) by multi-start Nelder–Mead | `fig3_lemma6_lemma7_suprema.png`, `lemma6_numerical_supremum.csv` |
| `hb_sec4_bounds` | Sec. 4, Table 2, Figs. 1–2 | sharp bounds of Theorems 1–5; extremal functions attain them; thresholds α₀ (Hankel) and α₁ (Zalcman) | `table2_sharp_bounds.csv`, `fig1_…`, `fig2_…`, `figA3_…` |
| `hb_sec5_montecarlo` | Sec. 5.2, Table 3, Fig. 4 | 2·10⁵ random Herglotz measures × 8 configurations; ratio functional / bound never exceeds 1; negative control α < α₀ (ratio 1.0109) | `table3_montecarlo_max_ratios.csv`, `fig4_…` |
| `hb_sec6_applications` | Sec. 6, Tables 4–5 | truncation bound `E_N(r)` and stopping index N (Corollary 3); exact Grünwald–Letnikov tail (33), L = 47 and 837; admissibility thresholds for Sălăgean, Al-Oboudi, Owa–Srivastava operators (Proposition 3) | `table4_…`, `table5_…`, `figA4_…`, `figA5_…` |

Reusable building blocks: `hb_phi` (multipliers), `hb_ratios` (κ, ρ, σ, α₀),
`hb_bounds` (all sharp bounds for given m, j, α, β, μ), `hb_coeffs` (eq. (18)),
`hb_tail` (Corollary 3), `hb_random_caratheodory` (random members of P),
`hb_sup_functional` (numerical suprema). Example:

```matlab
addpath src
b = hb_bounds(1, 1, 0.5, 0, 1)      % all bounds for (m,j)=(1,1), alpha=0.5, beta=0, mu=1
q = hb_ratios(0.5, 1.5)             % kappa, rho, sigma, alpha0
[E, N] = hb_tail(1, 1, 1, 0, 0, 0.9, 1e-6);   % N = 159 terms guarantee error <= 1e-6 at r = 0.9
```

## Figures

| File | Content |
|---|---|
| `fig1_hankel_bound_vs_alpha` | Paper Fig. 1: sharp bound of \|H₂(2)\| versus the fractional order α |
| `fig2_fekete_szego_vs_mu` | Paper Fig. 2: Fekete–Szegő bound versus real μ, markers at μ₀ |
| `fig3_lemma6_lemma7_suprema` | Paper Fig. 3 (panel a) plus the analogous check of Lemma 7 (panel b) |
| `fig4_montecarlo_ratio_histograms` | Paper Fig. 4: distribution of functional / sharp bound |
| `figA1_multipliers` | multipliers Φₙ, their asymptote, and the powers Φₙ^α |
| `figA2_class_and_extremal_maps` | the half-plane condition and images of circles under extremal functions |
| `figA3_thresholds_alpha0_alpha1` | τ = (9/8)ρ^α against 4/3 (admissible orders) and the Zalcman switch α₁ |
| `figA4_truncation_bounds` | truncation error `E_N(0.9)` and the Grünwald–Letnikov tail |
| `figA5_admissibility_test` | τ_L for Sălăgean / Al-Oboudi / Owa–Srivastava operators |

## Reproducibility notes

* The folder `results/` shipped in the archive was produced by running `main.m`
  unchanged in GNU Octave 8.4 (Linux); all 21 checks passed (see `results/run_log.txt`).
  The code uses only functions common to MATLAB and Octave, but it **was not
  executed in MATLAB itself** when the archive was prepared.
* The manuscript's computations were done in Python; this is an independent
  MATLAB re-implementation. Deterministic quantities (Tables 1, 2, 4, 5, the
  thresholds, the negative control) agree with the paper to all printed digits.
  Monte Carlo maxima (Table 3) depend on the random stream and may differ from
  the paper, and between MATLAB and Octave, in the last digits; the statements
  checked — no ratio above 1, every bound approached within 5·10⁻³ — do not.
* Dirichlet weights are generated with a built-in Marsaglia–Tsang gamma sampler
  (`hb_gamrnd`), so the Statistics Toolbox is not needed.

## Files

```
main.m                 one-cell entry point
main_single_file.m     same program in a single file (auto-generated)
src/                   functions (hb_*.m)
results/               figures, tables and log of the reference run
LICENSE                MIT (code)
CITATION.cff           citation metadata
.zenodo.json           Zenodo record metadata (title, description, keywords)
```

## Zenodo record

The metadata are in `.zenodo.json` (read automatically by the Zenodo–GitHub integration)
and can be pasted by hand for a manual upload.

* **Resource type:** Software
* **Title:** MATLAB code for "Second Hankel Determinant and Fekete–Szegő Problem for Analytic Functions Associated with a Fractional Power of a Beta-Type Integral Operator"
* **Keywords:** analytic functions; fractional integral operator; Riemann–Liouville operator; second Hankel determinant; Fekete–Szegő problem; Zalcman functional; Toeplitz determinant; MATLAB
* **License:** MIT
* **Version:** 1.0.0
* **Related identifier:** DOI of the article (*is supplement to*), once available

**Description**

This archive contains MATLAB code that reproduces the numerical results of the article "Second Hankel Determinant and Fekete–Szegő Problem for Analytic Functions Associated with a Fractional Power of a Beta-Type Integral Operator" by F. O. Salman.

The article studies the class of normalized analytic functions f in the unit disk defined by Re (T^α_{m,j} f)'(z) > β, where T_{m,j} is a beta-type integral operator (a weighted Riemann–Liouville fractional integral of order j with coefficient multipliers (m)_{n-1}/(m+j)_{n-1}) and T^α_{m,j} is its real power of order α. Sharp bounds are obtained for the Taylor coefficients, the Fekete–Szegő functional, the second Hankel determinant, the Zalcman-type functional |a2·a3 − a4| and the Toeplitz determinants T2(n).

The code runs from a single cell (main.m) and requires only base MATLAB (R2016b or newer, no toolboxes). It:

* recomputes Tables 1–5 and Figures 1–4 of the article and compares the computed values with those printed in the manuscript;
* checks the integral definition of the operator against its multiplier series by numerical quadrature;
* verifies the two coefficient inequalities for Carathéodory functions (Lemmas 6 and 7) by multi-start Nelder–Mead maximization;
* runs a Monte Carlo test of all bounds over 2×10^5 random Carathéodory functions generated from Herglotz measures, including a negative control below the admissibility threshold α0;
* evaluates the a priori truncation bounds, the exact tail of the Grünwald–Letnikov weights, and the admissibility thresholds for the Sălăgean, Al-Oboudi and Owa–Srivastava operators;
* produces five additional explanatory figures (multipliers, extremal mappings, thresholds α0 and α1, truncation error, admissibility test).

Contents: main.m (one-cell entry point), main_single_file.m (the same program in one file), src/ (functions), results/ (figures in PNG, tables in CSV and the log of a reference run), README.md, LICENSE (MIT), CITATION.cff.

The computations reported in the article were carried out in Python; this is an independent MATLAB re-implementation. The reference results in results/ were generated by running main.m in GNU Octave 8.4, where all 21 automatic reproducibility checks passed. Deterministic quantities agree with the article to all printed digits; Monte Carlo maxima depend on the random number stream and may differ in the last digits.

## Коротко українською

Проект відтворює всі таблиці (1–5) і рисунки (1–4) статті та додає п'ять
пояснювальних рисунків. Запуск з однієї комірки: відкрийте `main.m` у MATLAB і
натисніть **Run** (F5) або **Ctrl+Enter**; альтернатива — `main_single_file.m`
(увесь код в одному файлі, можна вставити в MATLAB Online). Потрібен лише
базовий MATLAB R2016b+ без тулбоксів; час роботи 1–3 хвилини. Програма друкує
пояснення до кожного кроку, зберігає рисунки в `results/figures`, таблиці в
`results/tables`, журнал у `results/run_log.txt` і наприкінці виводить підсумок
автоматичних перевірок збігу зі значеннями зі статті. Параметри (зерно
генератора, кількість випадкових функцій, показ вікон рисунків) — на початку
`main.m`.
