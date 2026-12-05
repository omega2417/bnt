"""Обчислювальний експеримент: мутаційне тестування, розгортка допуску, аудит рисунків."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import pearsonr

from . import checker, figure_audit
from .checker import CONFIRMED
from .generator import ERROR_TYPES, MUTATIONS, is_equivalent, make_claims, make_report, \
    make_table, mutate
from .stats import wilson

CONFIGS = {"V0": checker.check_v0, "V1": checker.check_v1, "V2": checker.check_v2}
EPS_REL_GRID = [0.001, 0.0025, 0.005, 0.01, 0.015, 0.02, 0.03, 0.05]
EPS_ABS_GRID = [0.01, 0.06]


def run_mutation_testing(n_reports: int = 400, seed: int = 2026, p_error: float = 0.45):
    """Згенерувати звіти й перевірити кожне твердження трьома конфігураціями.

    Повертає (claims, tables, n_equivalent)."""
    rng = np.random.default_rng(seed)
    rows, tables, n_equivalent = [], {}, 0
    for r in range(n_reports):
        table, claims, n_eq = make_report(rng, p_error)
        tables[r] = table
        n_equivalent += n_eq
        for claim in claims:
            row = {"report_id": r, **asdict(claim),
                   "recomputed": checker.recompute(table, claim)}
            for name, check in CONFIGS.items():
                row[f"status_{name}"] = check(table, claim)
            rows.append(row)
    return pd.DataFrame(rows), tables, n_equivalent


def detection_table(claims: pd.DataFrame) -> pd.DataFrame:
    """Табл. 1: частка не підтверджених тверджень за типами (формула (3)) з ДІ Вілсона."""
    rows = []
    for etype in ERROR_TYPES:
        sub = claims[claims["error_type"] == etype]
        for name in CONFIGS:
            k = int((sub[f"status_{name}"] != CONFIRMED).sum())
            lo, hi = wilson(k, len(sub))
            rows.append({"error_type": etype, "config": name, "n": len(sub), "flagged": k,
                         "share": k / len(sub) if len(sub) else np.nan,
                         "ci_low": lo, "ci_high": hi})
    return pd.DataFrame(rows)


def report_level(claims: pd.DataFrame, config: str = "V2") -> tuple[pd.DataFrame, dict]:
    """Оцінена (U) та істинна частка помилкових тверджень на рівні звіту."""
    flagged = claims[f"status_{config}"] != CONFIRMED
    wrong = claims["error_type"] != "correct"
    per = pd.DataFrame({"report_id": claims["report_id"], "flagged": flagged, "wrong": wrong}) \
        .groupby("report_id").mean().rename(columns={"flagged": "estimated", "wrong": "true"})
    k, n = int(flagged.sum()), len(claims)
    lo, hi = wilson(k, n)
    summary = {"U": k / n, "ci_low": lo, "ci_high": hi, "true_share": float(wrong.mean()),
               "correlation": float(pearsonr(per["estimated"], per["true"])[0])}
    return per.reset_index(), summary


def tolerance_sweep(n_each: int = 3000, seed: int = 2027) -> pd.DataFrame:
    """Табл. 2: хибні тривоги та виявлення тонких відхилень залежно від допуску (V1)."""
    rng = np.random.default_rng(seed)
    pools: dict[str, list[tuple[float, float]]] = {"correct": [], "subtle": []}
    while min(len(p) for p in pools.values()) < n_each:
        table = make_table(rng)
        for claim in make_claims(rng, table):
            recomputed = checker.recompute(table, claim)
            pools["correct"].append((recomputed, claim.value))
            mutant = mutate(rng, table, claim, "subtle")
            if not is_equivalent(claim, mutant):
                pools["subtle"].append((recomputed, mutant.value))
    arr = {k: np.array(v[:n_each]) for k, v in pools.items()}
    rows = []
    for eps_abs in EPS_ABS_GRID:
        for eps_rel in EPS_REL_GRID:
            def flagged(a):
                return float(np.mean(np.abs(a[:, 0] - a[:, 1])
                                     > np.maximum(eps_abs, eps_rel * np.abs(a[:, 0]))))
            rows.append({"eps_abs": eps_abs, "eps_rel": eps_rel,
                         "false_alarm": flagged(arr["correct"]),
                         "detected": flagged(arr["subtle"])})
    return pd.DataFrame(rows)


def run_all(n_reports: int = 400, seed: int = 2026) -> dict:
    """Повний експеримент статті. Повертає словник таблиць результатів."""
    claims, tables, n_equivalent = run_mutation_testing(n_reports, seed)
    per_report, report_summary = report_level(claims)
    rng_fig = np.random.default_rng(seed + 2)
    bars = figure_audit.audit_bar_pairs(rng_fig)
    smoothing = figure_audit.audit_smoothing(rng_fig)
    units = claims[claims["error_type"] == "units"]
    truncated = bars[bars["y0"] > 0]
    summary = {
        "seed": seed, "n_reports": n_reports, "n_claims": len(claims),
        "n_equivalent_removed": n_equivalent,
        "counts_by_type": claims["error_type"].value_counts().reindex(ERROR_TYPES).to_dict(),
        "units_diagnosed_V2": int((units["status_V2"] == checker.UNITS).sum()),
        "units_total": len(units),
        "report_level_V2": report_summary,
        "bars_truncated": len(truncated),
        "bars_truncated_flagged": int(truncated["flagged"].sum()),
        "bars_honest_flagged": int(bars[bars["y0"] == 0]["flagged"].sum()),
        "lie_factor_median_truncated": float(truncated["lie_factor"].median()),
        "lie_factor_max": float(bars["lie_factor"].max()),
    }
    return {"claims": claims, "tables": tables, "table1": detection_table(claims),
            "per_report": per_report, "tolerance_sweep": tolerance_sweep(seed=seed + 1),
            "bars": bars, "smoothing": smoothing, "summary": summary}


def save_results(results: dict, out_dir: str | Path) -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    results["claims"].to_csv(out / "claims.csv", index=False)
    results["table1"].to_csv(out / "table1_detection.csv", index=False)
    results["per_report"].to_csv(out / "per_report.csv", index=False)
    results["tolerance_sweep"].to_csv(out / "tolerance_sweep.csv", index=False)
    results["bars"].to_csv(out / "figure_audit_bars.csv", index=False)
    results["smoothing"].to_csv(out / "figure_audit_smoothing.csv", index=False)
    (out / "summary.json").write_text(
        json.dumps(results["summary"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Приклад звіту для команди `check`: таблиця та реєстр першого звіту
    results["tables"][0].to_csv(out / "example_table.csv", index=False)
    first = results["claims"][results["claims"]["report_id"] == 0]
    first[REGISTER_COLUMNS].to_csv(out / "example_register.csv", index=False)
    return out


REGISTER_COLUMNS = ["claim_id", "value", "unit", "expected_unit", "filter_col", "filter_val",
                    "column", "transform", "denom_column"]
