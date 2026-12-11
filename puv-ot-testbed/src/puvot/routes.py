"""Route execution: applies the gate decision to the model state.

Protected memory changes only after an accepted repair, not after full deployment.
"""
from dataclasses import dataclass, field
from typing import Any

from puvot.gate import Route, GateDecision


@dataclass
class ModelState:
    model_hash: str = ""
    protected_memory_hash: str = ""
    version: int = 0

    def copy(self) -> "ModelState":
        return ModelState(
            model_hash=self.model_hash,
            protected_memory_hash=self.protected_memory_hash,
            version=self.version,
        )


@dataclass
class RouteOutcome:
    decision: GateDecision
    prior_state: ModelState
    new_state: ModelState
    memory_changed: bool


def apply_route(decision: GateDecision,
                current_state: ModelState,
                full_candidate_hash: str,
                repair_candidate_hash: str | None,
                repair_memory_hash: str | None) -> RouteOutcome:
    prior = current_state.copy()

    if decision.route == Route.FULL:
        new = ModelState(
            model_hash=full_candidate_hash,
            protected_memory_hash=current_state.protected_memory_hash,
            version=current_state.version + 1,
        )
        return RouteOutcome(decision=decision, prior_state=prior,
                            new_state=new, memory_changed=False)

    if decision.route == Route.REPAIR:
        if repair_candidate_hash is None or repair_memory_hash is None:
            raise ValueError("Repair route requires repair candidate and memory hashes")
        new = ModelState(
            model_hash=repair_candidate_hash,
            protected_memory_hash=repair_memory_hash,
            version=current_state.version + 1,
        )
        return RouteOutcome(decision=decision, prior_state=prior,
                            new_state=new, memory_changed=True)

    return RouteOutcome(decision=decision, prior_state=prior,
                        new_state=current_state.copy(), memory_changed=False)
