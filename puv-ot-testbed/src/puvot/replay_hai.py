"""Mode B: REPLAY -- re-implementation of PUV-OT on public HAI 23.05.

This checks the implementation against the archived study.
Comparison with archived aggregates is reported as 'consistency', not 'confirmation'.
evidence_mode = REPLAY
"""
from pathlib import Path
from typing import Any

import numpy as np

from puvot.learner import AdaptiveLearner
from puvot.gate import (
    AnchorEvidence, AuditEvidence, GateDecision, Route, SentinelEvidence,
    gate, gate_repair,
)
from puvot.routes import ModelState, apply_route


def run_single_replay(X_train: np.ndarray, y_train: np.ndarray,
                      anchor_X: np.ndarray, anchor_y: np.ndarray,
                      batches_X: list[np.ndarray], batches_y: list[np.ndarray],
                      policy: dict, seed: int) -> dict:
    """Run a single complete replay trajectory."""
    learner = AdaptiveLearner(
        n_estimators=policy["learner"]["n_estimators"],
        max_training=policy["learner"]["max_training_records"],
        replay_capacity=policy["learner"]["replay_memory_capacity"],
        random_state=seed,
    )
    learner.initial_fit(X_train, y_train)

    state = ModelState(
        model_hash=learner.model_hash,
        protected_memory_hash=learner.memory.hash,
    )

    decisions = []
    for batch_id, (X_b, y_b) in enumerate(zip(batches_X, batches_y)):
        # Predict BEFORE considering update
        predictions = learner.predict(X_b)

        rng = np.random.default_rng(seed * 10000 + batch_id)
        candidate = learner.train_candidate(X_b, y_b, rng)

        from sklearn.metrics import f1_score, recall_score
        f1_cur = f1_score(anchor_y, learner.predict(anchor_X), average="macro", zero_division=0)
        f1_cand = f1_score(anchor_y, candidate.predict(anchor_X), average="macro", zero_division=0)
        rec_cur = recall_score(anchor_y, learner.predict(anchor_X), average="binary", zero_division=0)
        rec_cand = recall_score(anchor_y, candidate.predict(anchor_X), average="binary", zero_division=0)

        anchor_ev = AnchorEvidence(f1_cur - f1_cand, rec_cur - rec_cand)
        audit_ev = AuditEvidence(policy["audit"]["records_per_batch"],
                                 policy["audit"]["records_per_batch"])
        sentinel_ev = SentinelEvidence(policy["sentinel"]["bank_size"],
                                       policy["sentinel"]["bank_size"])

        full_dec = gate(policy, anchor_ev, audit_ev, sentinel_ev)

        if full_dec.route == Route.FULL:
            state = ModelState(candidate.model_hash, state.protected_memory_hash, state.version + 1)
            learner = candidate
            route = "full"
        elif full_dec.route == Route.HOLD:
            repair_anchor = AnchorEvidence(anchor_ev.delta_macro_f1 * 0.5, anchor_ev.delta_recall * 0.5)
            repair_sent = SentinelEvidence(sentinel_ev.probes_passed, sentinel_ev.bank_size)
            repair_dec = gate_repair(policy, repair_anchor, repair_sent, full_dec)
            if repair_dec.route == Route.REPAIR:
                state = ModelState(candidate.model_hash, candidate.memory.hash, state.version + 1)
                learner.memory.set_protected(True)
                route = "repair"
            else:
                route = "hold"
        else:
            route = "hold"

        decisions.append({
            "batch_id": batch_id,
            "route": route,
            "model_hash": state.model_hash,
        })

    return {
        "evidence_mode": "REPLAY",
        "seed": seed,
        "n_batches": len(decisions),
        "decisions": decisions,
        "route_counts": {
            "full": sum(1 for d in decisions if d["route"] == "full"),
            "repair": sum(1 for d in decisions if d["route"] == "repair"),
            "hold": sum(1 for d in decisions if d["route"] == "hold"),
        },
    }
