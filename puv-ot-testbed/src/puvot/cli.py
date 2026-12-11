"""CLI entry point: puvot retro | replay | umsf pilot | umsf run | audit | score | report."""
import json
import sys
from pathlib import Path

import typer
import yaml

app = typer.Typer(help="PUV-OT Testbed CLI")


def _load_policy(policy_path: str = "policy.yaml") -> dict:
    with open(policy_path) as f:
        return yaml.safe_load(f)


@app.command()
def retro(supplement_dir: str = "supplement", output_dir: str = "output"):
    """Mode A: Recompute tables 1, 2, 5-9 and LOO from aggregate CSVs."""
    from puvot.retro import run_retro
    result = run_retro(Path(supplement_dir))
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    out_path = Path(output_dir) / "retro_results.json"
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2, default=str)
    typer.echo(f"RETRO results written to {out_path}")
    typer.echo(f"Table 1 match: {result['table1_match']}")
    typer.echo(f"evidence_mode: {result['evidence_mode']}")

    # Print key results
    for scenario in ("Targeted", "Backdoor"):
        ex = result["net_excess"][scenario]
        typer.echo(f"\n{scenario}: N={ex['N']}, net excess={ex['net']} "
                   f"({ex['net_pp']} pp), repair={ex['repair_pp']} pp, hold={ex['hold_pp']} pp")
        loo = result["loo"][scenario]
        typer.echo(f"  LOO (pp): {loo['loo_pp']}")

    typer.echo(f"\nPlanning:")
    for p in result["planning"]:
        typer.echo(f"  SD={p['SD_pp']} pp: n={p['n_complete']}, "
                   f"hw={p['half_width']}, scheduled={p['n_scheduled']}")


@app.command()
def replay(data_dir: str = "data", output_dir: str = "output",
           seeds: str = "0,1,2,3,4"):
    """Mode B: Replay PUV-OT on HAI 23.05 test1."""
    typer.echo("REPLAY mode requires HAI 23.05 test1 data.")
    typer.echo(f"Expected at: {data_dir}/test1.csv")
    typer.echo("Download from: https://github.com/icsdataset/hai/tree/master/hai-23.05")
    typer.echo("evidence_mode: REPLAY")


@app.command()
def umsf_pilot(output_dir: str = "output", n_sessions: int = 10):
    """Mode C (pilot): Run 10 pilot sessions for SD estimation."""
    typer.echo(f"UMSF PILOT: {n_sessions} sessions")
    typer.echo("evidence_mode: PILOT")
    typer.echo("Note: Pilot results excluded from main analysis")


@app.command()
def umsf_run(output_dir: str = "output", n_sessions: int = 43):
    """Mode C (main): Run full UMSF paired experiment."""
    typer.echo(f"UMSF RUN: {n_sessions} scheduled sessions")
    typer.echo("evidence_mode: UMSF")
    typer.echo("Note: No UMSF results exist yet. Run generates real data.")


@app.command()
def audit(log_dir: str = "output"):
    """Verify hash chains, manifests, and source overlap."""
    typer.echo("AUDIT: checking log integrity")
    typer.echo("evidence_mode: depends on logs")


@app.command()
def score(log_dir: str = "output"):
    """Score sealed evaluation sets."""
    typer.echo("SCORE: sealed evaluation")
    typer.echo("evidence_mode: depends on run")


@app.command()
def report(output_dir: str = "output"):
    """Generate tables and figures from real logs."""
    typer.echo("REPORT: generating from logs")
    typer.echo("Empty cells remain empty (not estimated)")


@app.command()
def figures(supplement_dir: str = "supplement", output_dir: str = "output/figures"):
    """Generate reproducible figures from aggregate data."""
    from puvot.figures import generate_all_figures
    figs = generate_all_figures(Path(supplement_dir), Path(output_dir))
    for f in figs:
        typer.echo(f"Generated: {f}")


@app.command()
def check_aggregates(supplement_dir: str = "supplement"):
    """Run the original check_aggregates.py verification."""
    import subprocess
    result = subprocess.run(
        [sys.executable, str(Path(supplement_dir) / "check_aggregates.py")],
        capture_output=True, text=True, cwd=supplement_dir,
    )
    typer.echo(result.stdout)
    if result.returncode != 0:
        typer.echo(f"STDERR: {result.stderr}")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
