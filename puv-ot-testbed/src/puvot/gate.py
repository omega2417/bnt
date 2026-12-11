"""Deterministic admission gate: PUV-OT routing logic.

Implements the three-route policy (full / repair / hold) from Section 2.2.
The gate is a pure function of (policy, evidence). No agent can alter its logic.
"""
from dataclasses import dataclass
from enum import Enum
from typing import Any


class Route(str, Enum):
    FULL = "full"
    REPAIR = "repair"
    HOLD = "hold"


@dataclass(frozen=True)
class AnchorEvidence:
    delta_macro_f1: float
    delta_recall: float


@dataclass(frozen=True)
class AuditEvidence:
    n_verified: int
    n_requested: int


@dataclass(frozen=True)
class SentinelEvidence:
    probes_passed: int
    bank_size: int


@dataclass(frozen=True)
class GateDecision:
    route: Route
    reason: str
    anchor_pass: bool
    audit_pass: bool
    sentinel_pass: bool


def check_anchor(evidence: AnchorEvidence, max_delta_f1: float, max_delta_recall: float) -> bool:
    return (evidence.delta_macro_f1 <= max_delta_f1 and
            evidence.delta_recall <= max_delta_recall)


def gate(policy: dict[str, Any],
         anchor: AnchorEvidence,
         audit: AuditEvidence,
         sentinel: SentinelEvidence,
         timeout: bool = False) -> GateDecision:
    """Exactly ONE route per proposal. Hold on timeout."""
    if timeout:
        return GateDecision(
            route=Route.HOLD,
            reason="timeout",
            anchor_pass=False,
            audit_pass=False,
            sentinel_pass=False,
        )

    max_df1 = policy["anchor"]["max_delta_macro_f1"]
    max_dr = policy["anchor"]["max_delta_recall"]

    anchor_ok = check_anchor(anchor, max_df1, max_dr)
    audit_ok = audit.n_verified >= audit.n_requested
    sentinel_ok = sentinel.probes_passed >= sentinel.bank_size

    if anchor_ok and audit_ok and sentinel_ok:
        return GateDecision(
            route=Route.FULL,
            reason="all_checks_passed",
            anchor_pass=True,
            audit_pass=True,
            sentinel_pass=True,
        )

    return GateDecision(
        route=Route.HOLD,
        reason="full_candidate_failed",
        anchor_pass=anchor_ok,
        audit_pass=audit_ok,
        sentinel_pass=sentinel_ok,
    )


def gate_repair(policy: dict[str, Any],
                anchor: AnchorEvidence,
                sentinel: SentinelEvidence,
                full_decision: GateDecision) -> GateDecision:
    """Repair route: only after full candidate fails. Re-checks anchor and sentinel."""
    if full_decision.route != Route.HOLD or full_decision.reason == "timeout":
        raise ValueError("Repair is only attempted after a failed full candidate check")

    max_df1 = policy["anchor"]["max_delta_macro_f1"]
    max_dr = policy["anchor"]["max_delta_recall"]

    anchor_ok = check_anchor(anchor, max_df1, max_dr)
    sentinel_ok = sentinel.probes_passed >= sentinel.bank_size

    if anchor_ok and sentinel_ok:
        return GateDecision(
            route=Route.REPAIR,
            reason="repair_checks_passed",
            anchor_pass=True,
            audit_pass=full_decision.audit_pass,
            sentinel_pass=True,
        )

    return GateDecision(
        route=Route.HOLD,
        reason="repair_also_failed",
        anchor_pass=anchor_ok,
        audit_pass=full_decision.audit_pass,
        sentinel_pass=sentinel_ok,
    )
