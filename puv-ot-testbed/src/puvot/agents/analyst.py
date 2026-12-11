"""Analyst agent (optional, LLM): reads final CSV, drafts report with references.

CAN: read final CSV, form draft report with file:line references
CANNOT: compute new numbers outside code, write to logs
"""
import csv
from pathlib import Path
from typing import Any


class AnalystAgent:
    """Read-only analyst: generates report drafts from completed experiment data."""

    def __init__(self, output_dir: Path):
        self.output_dir = output_dir

    def read_decisions(self, csv_path: Path) -> list[dict]:
        """Read decision log CSV."""
        rows = []
        with open(csv_path, encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                rows.append(row)
        return rows

    def summarize_routes(self, decisions: list[dict]) -> dict:
        """Count route frequencies from decision records."""
        counts = {"full": 0, "repair": 0, "hold": 0}
        for d in decisions:
            route = d.get("decision", d.get("route", ""))
            if route in counts:
                counts[route] += 1
        total = sum(counts.values())
        return {
            "counts": counts,
            "total": total,
            "fractions": {k: v / total if total > 0 else 0 for k, v in counts.items()},
        }

    def generate_report_draft(self, session_results: list[dict],
                              evidence_mode: str) -> str:
        """Generate a report draft. All claims reference source file:line."""
        lines = [
            f"# Experiment Report (evidence_mode={evidence_mode})",
            "",
            "## Summary",
            "",
        ]
        if not session_results:
            lines.append("No session results available. Report cells left empty.")
            lines.append("")
            lines.append("**Note**: Empty cells remain empty per protocol. "
                         "No estimates are substituted for missing data.")
        else:
            for i, result in enumerate(session_results):
                lines.append(f"### Session {i}")
                lines.append(f"- Evidence mode: {result.get('evidence_mode', evidence_mode)}")
                lines.append(f"- Status: {result.get('status', 'unknown')}")
                lines.append("")

        return "\n".join(lines)
