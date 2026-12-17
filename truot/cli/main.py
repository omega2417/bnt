"""TRU-OT CLI entry point.

Provides subcommands for model checking, running experiments, analyzing
results, and generating reports.

Usage:
    truot model check [--config NAME]
    truot model factorial [--output DIR]
    truot model explore CONFIG
    truot experiment a [--reps N] [--output DIR]
    truot experiment b [--uninterrupted N] [--kills N] [--output DIR]
    truot analyze a [--input DIR]
    truot analyze b [--input DIR]
    truot report [--input DIR] [--output FILE]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def cmd_model_check(args: argparse.Namespace) -> int:
    from truot.model.explorer import explore, CONFIGS, REPORTED_COUNTS

    config_name = args.config
    if config_name and config_name not in CONFIGS:
        print(f"Unknown configuration: {config_name}")
        print(f"Available: {', '.join(CONFIGS)}")
        return 1

    configs = {config_name: CONFIGS[config_name]} if config_name else CONFIGS
    bad = 0
    for name, C in configs.items():
        result = explore(C)
        actual = result.summary()
        expected = REPORTED_COUNTS[name]
        match = actual == expected
        bad += not match
        states, trans, viol, pairs = actual
        status = "MATCH" if match else f"DIFF (expected {expected})"
        print(
            f"{name:36s}  states={states}  trans={trans}  "
            f"distinct={result.num_distinct_edges}  violated={viol or 'none':8s}  "
            f"pairs={pairs}  {status}"
        )
    return bad


def cmd_model_factorial(args: argparse.Namespace) -> int:
    from truot.model.factorial import run_factorial

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    result = run_factorial()
    n_configs = len(result.grid)
    n_all_hold = len(result.all_hold_configs)
    print(f"Factorial analysis complete: {n_configs} configurations explored")
    print(f"Configurations satisfying all 8 invariants: {n_all_hold}")
    if result.nonmonotone:
        print(f"WARNING: {len(result.nonmonotone)} non-monotone cases found")
    else:
        print("Monotonicity verified: adding a control never harms.")

    out_path = output_dir / "factorial_results.json"
    summary = {
        "n_configs": n_configs,
        "all_hold": n_all_hold,
        "nonmonotone": len(result.nonmonotone),
        "minimal": result.minimal,
        "shapley": result.shapley,
        "held_by_size": result.held_by_size,
    }
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=1)
    print(f"Results written to {out_path}")
    return 0


def cmd_model_explore(args: argparse.Namespace) -> int:
    from truot.model.explorer import explore, CONFIGS
    from truot.model.invariants import INVARIANTS
    from truot.model.state import CONTROLS

    name = args.name
    if name in CONFIGS:
        C = CONFIGS[name]
    else:
        controls = [c.strip() for c in name.split(",")]
        valid = all(c in CONTROLS for c in controls)
        if not valid:
            print(f"Unknown configuration or control: {name}")
            print(f"Available configs: {', '.join(CONFIGS)}")
            print(f"Controls: {', '.join(CONTROLS)}")
            return 1
        C = frozenset(controls)

    result = explore(C)
    v = result.violations()

    print(f"Configuration: {name}")
    print(f"Controls: {sorted(C)}")
    print(f"Reachable states: {result.num_states}")
    print(f"Labelled transitions: {result.num_transitions}")
    print(f"Distinct edges: {result.num_distinct_edges}")

    violated = [k for k in INVARIANTS if v[k]]
    if violated:
        print(f"\nViolated invariants: {', '.join(violated)}")
        for inv_name in violated:
            bad_states = v[inv_name]
            t = result.trace_to(bad_states[0])
            print(f"  {inv_name}: {len(bad_states)} bad state(s), "
                  f"shortest trace: {' -> '.join(t)}")
    else:
        print("\nNo invariant violations.")
    return 0


def cmd_experiment_a(args: argparse.Namespace) -> int:
    from truot.analysis.experiment_a import run_experiment_a

    run_experiment_a(reps=args.reps, output_dir=args.output)
    return 0


def cmd_experiment_b(args: argparse.Namespace) -> int:
    from truot.analysis.experiment_b import run_experiment_b

    run_experiment_b(
        n_uninterrupted=args.uninterrupted,
        n_kills=args.kills,
        output_dir=args.output,
    )
    return 0


def cmd_analyze_a(args: argparse.Namespace) -> int:
    from truot.analysis.results import aggregate_experiment_a, load_jsonl

    input_dir = Path(args.input)
    trials_path = input_dir / "exp_a_trials.jsonl"
    if not trials_path.exists():
        print(f"Trial file not found: {trials_path}")
        print("Run 'truot experiment a' first.")
        return 1

    trials = load_jsonl(trials_path)
    summary = aggregate_experiment_a(trials)

    for name, data in summary.items():
        agree = "YES" if data["agree"] else "NO"
        print(
            f"{name:36s}  trials={data['trials']}  killed={data['killed']}  "
            f"predicted={data['predicted']}  observed={data['observed']}  "
            f"agree={agree}"
        )
    return 0


def cmd_analyze_b(args: argparse.Namespace) -> int:
    from truot.analysis.results import aggregate_experiment_b, load_jsonl

    input_dir = Path(args.input)
    trials_path = input_dir / "exp_b_trials.jsonl"
    if not trials_path.exists():
        print(f"Trial file not found: {trials_path}")
        print("Run 'truot experiment b' first.")
        return 1

    trials = load_jsonl(trials_path)
    summary = aggregate_experiment_b(trials)

    for key, data in summary.items():
        if key == "atomic_pooled":
            print(f"\n{'Atomic rename (pooled)':36s}  "
                  f"killed={data['n_killed']}  invalid={data['invalid']}  "
                  f"upper_95={data['upper_95_one_sided']:.4f}")
        else:
            lo, hi = data.get("ci_95", (0, 0))
            print(
                f"{key:36s}  gaps={data['gaps_observed']}/{data['n_gap']}  "
                f"gap_med={data['gap_median_ms']:.2f}ms  "
                f"invalid={data['invalid_after_kill']}/{data['n_killed']}  "
                f"rate={data['failure_rate']:.4f}  "
                f"CI=[{lo:.4f}, {hi:.4f}]"
            )
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    input_dir = Path(args.input)
    output_file = Path(args.output) if args.output else None

    lines: list[str] = []
    lines.append("=" * 72)
    lines.append("TRU-OT Verification Report")
    lines.append("=" * 72)

    factorial_path = input_dir / "factorial_results.json"
    if factorial_path.exists():
        with open(factorial_path) as f:
            fac = json.load(f)
        lines.append("\n## Factorial Analysis")
        lines.append(f"  Total configurations: {fac.get('n_configs', 256)}")
        lines.append(f"  All invariants hold: {fac.get('all_hold', '?')}")
        lines.append(f"  Non-monotone cases: {fac.get('nonmonotone', '?')}")

    exp_a_path = input_dir / "exp_a_results.json"
    if exp_a_path.exists():
        with open(exp_a_path) as f:
            exp_a = json.load(f)
        lines.append("\n## Experiment A: Crossed Fault Injection")
        lines.append(f"  Repetitions: {exp_a.get('reps')}")
        lines.append(f"  Duration: {exp_a.get('seconds')} s")
        for name, data in exp_a.get("configs", {}).items():
            agree = "YES" if data.get("agree") else "NO"
            lines.append(
                f"  {name:36s}  agree={agree}  "
                f"pred={data.get('predicted')}  obs={data.get('observed')}"
            )

    exp_b_path = input_dir / "exp_b_meta.json"
    if exp_b_path.exists():
        with open(exp_b_path) as f:
            exp_b = json.load(f)
        lines.append("\n## Experiment B: Random Process Kills")
        lines.append(f"  Duration: {exp_b.get('seconds')} s")
        for key, val in exp_b.get("median_update_ms", {}).items():
            lines.append(f"  {key:36s}  median={val:.2f} ms")

    lines.append("\n" + "=" * 72)

    report = "\n".join(lines)
    if output_file:
        output_file.parent.mkdir(parents=True, exist_ok=True)
        output_file.write_text(report)
        print(f"Report written to {output_file}")
    else:
        print(report)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="truot",
        description="TRU-OT: Transactional Rollout and Update for Operational Technology",
    )
    sub = parser.add_subparsers(dest="command", help="Top-level command")

    # -- model --
    model_parser = sub.add_parser("model", help="Model checking commands")
    model_sub = model_parser.add_subparsers(dest="model_cmd")

    check_p = model_sub.add_parser("check", help="Run model checker")
    check_p.add_argument(
        "--config", "-c", default=None,
        help="Configuration name (default: all 11)",
    )

    factorial_p = model_sub.add_parser(
        "factorial", help="Run full 2^8 factorial analysis",
    )
    factorial_p.add_argument(
        "--output", "-o", default=".", help="Output directory",
    )

    explore_p = model_sub.add_parser(
        "explore", help="Explore a specific configuration",
    )
    explore_p.add_argument(
        "name", help="Configuration name or comma-separated controls",
    )

    # -- experiment --
    exp_parser = sub.add_parser("experiment", help="Run experiments")
    exp_sub = exp_parser.add_subparsers(dest="exp_cmd")

    exp_a = exp_sub.add_parser("a", help="Experiment A: crossed fault injection")
    exp_a.add_argument("--reps", "-r", type=int, default=3, help="Repetitions per cell")
    exp_a.add_argument("--output", "-o", default=".", help="Output directory")

    exp_b = exp_sub.add_parser("b", help="Experiment B: random process kills")
    exp_b.add_argument("--uninterrupted", "-u", type=int, default=300)
    exp_b.add_argument("--kills", "-k", type=int, default=600)
    exp_b.add_argument("--output", "-o", default=".", help="Output directory")

    # -- analyze --
    analyze_parser = sub.add_parser("analyze", help="Analyze results")
    analyze_sub = analyze_parser.add_subparsers(dest="analyze_cmd")

    an_a = analyze_sub.add_parser("a", help="Analyze Experiment A")
    an_a.add_argument("--input", "-i", default=".", help="Input directory")

    an_b = analyze_sub.add_parser("b", help="Analyze Experiment B")
    an_b.add_argument("--input", "-i", default=".", help="Input directory")

    # -- report --
    report_p = sub.add_parser("report", help="Generate summary report")
    report_p.add_argument("--input", "-i", default=".", help="Input directory")
    report_p.add_argument("--output", "-o", default=None, help="Output file")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "model":
        if args.model_cmd == "check":
            return cmd_model_check(args)
        elif args.model_cmd == "factorial":
            return cmd_model_factorial(args)
        elif args.model_cmd == "explore":
            return cmd_model_explore(args)
        else:
            parser.parse_args(["model", "--help"])
            return 1

    elif args.command == "experiment":
        if args.exp_cmd == "a":
            return cmd_experiment_a(args)
        elif args.exp_cmd == "b":
            return cmd_experiment_b(args)
        else:
            parser.parse_args(["experiment", "--help"])
            return 1

    elif args.command == "analyze":
        if args.analyze_cmd == "a":
            return cmd_analyze_a(args)
        elif args.analyze_cmd == "b":
            return cmd_analyze_b(args)
        else:
            parser.parse_args(["analyze", "--help"])
            return 1

    elif args.command == "report":
        return cmd_report(args)

    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
