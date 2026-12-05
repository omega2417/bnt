#!/usr/bin/env python3
"""Верифікація кількісних тверджень і рисунків у звітах з кіберстійкості.

  python a5_report_integrity.py experiment            # відтворити експеримент статті
  python a5_report_integrity.py check --table T.csv --register R.csv   # перевірити звіт
"""

from __future__ import annotations

import argparse
import sys

import matplotlib

matplotlib.use("Agg")

import pandas as pd  # noqa: E402

from integrity import checker  # noqa: E402
from integrity.experiment import run_all, save_results  # noqa: E402
from integrity.generator import ERROR_LABELS, Claim  # noqa: E402
from integrity.plots import save_article_figures  # noqa: E402


def cmd_experiment(args) -> int:
    results = run_all(args.reports, args.seed)
    out = save_results(results, args.out)
    save_article_figures(results, out)
    s, t = results["summary"], results["table1"]
    print(f"Звітів: {s['n_reports']}, тверджень: {s['n_claims']}, "
          f"вилучено еквівалентних мутантів: {s['n_equivalent_removed']}")
    pivot = (t.assign(pct=(t["share"] * 100).round(1), error=t["error_type"].map(ERROR_LABELS))
             .pivot(index="error", columns="config", values="pct")
             .loc[list(ERROR_LABELS.values())])
    print("\nПозначено як не підтверджені, %:\n" + pivot.to_string())
    r = s["report_level_V2"]
    print(f"\nU (V2) = {r['U']:.3f} [{r['ci_low']:.3f}; {r['ci_high']:.3f}], "
          f"істинна частка помилок = {r['true_share']:.3f}, r = {r['correlation']:.3f}")
    print(f"Результати збережено в {out}/")
    return 0


def cmd_check(args) -> int:
    table = pd.read_csv(args.table)
    register = pd.read_csv(args.register, dtype={"filter_val": str})
    register = register.astype(object).where(register.notna(), None)
    rows = []
    for rec in register.to_dict("records"):
        claim = Claim(kind="", **{k: rec.get(k) for k in (
            "claim_id", "value", "unit", "expected_unit", "filter_col", "filter_val",
            "column", "transform", "denom_column")})
        recomputed = checker.recompute(table, claim)
        rows.append({"claim_id": claim.claim_id, "value": claim.value, "unit": claim.unit,
                     "recomputed": None if recomputed is None else round(recomputed, 3),
                     "status": checker.check_v2(table, claim, args.eps_abs, args.eps_rel)})
    result = pd.DataFrame(rows)
    print(result.to_string(index=False))
    bad = int((result["status"] != checker.CONFIRMED).sum())
    print(f"\nНе підтверджено: {bad} з {len(result)}")
    if args.out:
        result.to_csv(args.out, index=False)
    return 1 if bad else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command")
    p = sub.add_parser("experiment", help="мутаційне тестування, розгортка допуску, аудит рисунків")
    p.add_argument("--reports", type=int, default=400)
    p.add_argument("--seed", type=int, default=2026)
    p.add_argument("--out", default="out_a5")
    p.set_defaults(func=cmd_experiment)
    p = sub.add_parser("check", help="перевірити звіт за таблицею та реєстром простежуваності")
    p.add_argument("--table", required=True)
    p.add_argument("--register", required=True)
    p.add_argument("--eps-abs", type=float, default=checker.EPS_ABS)
    p.add_argument("--eps-rel", type=float, default=checker.EPS_REL)
    p.add_argument("--out")
    p.set_defaults(func=cmd_check)
    args = parser.parse_args()
    if not args.command:
        args = parser.parse_args(["experiment"])
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
