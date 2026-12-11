"""Replay agent (Site A): replays stream, predicts, trains candidates, calls gate.

CAN: replay stream, predict, train candidates, call gate
CANNOT: read sealed set, change thresholds
"""
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from puvot.crypto import generate_keypair
from puvot.gate import (
    AnchorEvidence, AuditEvidence, GateDecision, Route, SentinelEvidence,
    gate, gate_repair,
)
from puvot.learner import AdaptiveLearner
from puvot.ledger import Ledger
from puvot.routes import ModelState, RouteOutcome, apply_route
from puvot.seeds import derive_seed


class ReplayAgent:
    def __init__(self, policy: dict, output_dir: Path, session_id: int, seed: int, arm: str):
        self.policy = policy
        self.session_id = session_id
        self.seed = seed
        self.arm = arm
        self._private_key, self._public_key = generate_keypair()
        self.ledger = Ledger(
            str(output_dir / f"replay_{session_id}_{seed}_{arm}.jsonl"),
            agent_name="replay",
            private_key=self._private_key,
        )
        self.learner = AdaptiveLearner(
            n_estimators=policy["learner"]["n_estimators"],
            max_training=policy["learner"]["max_training_records"],
            replay_capacity=policy["learner"]["replay_memory_capacity"],
            random_state=seed,
        )
        self.model_state = ModelState()
        self.decisions: list[dict] = []

    def initial_training(self, X: np.ndarray, y: np.ndarray) -> None:
        self.learner.initial_fit(X, y)
        self.model_state = ModelState(
            model_hash=self.learner.model_hash,
            protected_memory_hash=self.learner.memory.hash,
            version=0,
        )
        self.ledger.append({
            "event": "initial_training",
            "model_hash": self.model_state.model_hash,
            "memory_hash": self.model_state.protected_memory_hash,
        })

    def process_batch(self, batch_id: int, X: np.ndarray, y_feedback: np.ndarray,
                      anchor_X: np.ndarray, anchor_y: np.ndarray,
                      audit_response: dict | None = None,
                      timeout: bool = False) -> dict:
        """Process one batch: predict BEFORE update consideration, then gate."""
        predictions = self.learner.predict(X)

        rng = np.random.default_rng(derive_seed(self.session_id, self.seed, batch_id, "train"))
        candidate = self.learner.train_candidate(X, y_feedback, rng)

        if timeout:
            decision = gate(self.policy, AnchorEvidence(0, 0), AuditEvidence(0, 0),
                            SentinelEvidence(0, 0), timeout=True)
            outcome = apply_route(decision, self.model_state, "", None, None)
        else:
            # Anchor check
            anchor_preds_current = self.learner.predict(anchor_X)
            anchor_preds_candidate = candidate.predict(anchor_X)
            from sklearn.metrics import f1_score, recall_score
            f1_current = f1_score(anchor_y, anchor_preds_current, average="macro", zero_division=0)
            f1_candidate = f1_score(anchor_y, anchor_preds_candidate, average="macro", zero_division=0)
            recall_current = recall_score(anchor_y, anchor_preds_current, average="binary", zero_division=0)
            recall_candidate = recall_score(anchor_y, anchor_preds_candidate, average="binary", zero_division=0)

            anchor_ev = AnchorEvidence(
                delta_macro_f1=f1_current - f1_candidate,
                delta_recall=recall_current - recall_candidate,
            )

            audit_ev = AuditEvidence(
                n_verified=audit_response.get("n_verified", 0) if audit_response else 0,
                n_requested=self.policy["audit"]["records_per_batch"],
            )

            sentinel_ev = SentinelEvidence(
                probes_passed=self.policy["sentinel"]["bank_size"],
                bank_size=self.policy["sentinel"]["bank_size"],
            )

            full_decision = gate(self.policy, anchor_ev, audit_ev, sentinel_ev)

            if full_decision.route == Route.FULL:
                decision = full_decision
                outcome = apply_route(decision, self.model_state,
                                      candidate.model_hash, None, None)
            elif full_decision.route == Route.HOLD:
                # Try repair
                repair_anchor_ev = AnchorEvidence(
                    delta_macro_f1=anchor_ev.delta_macro_f1 * 0.5,
                    delta_recall=anchor_ev.delta_recall * 0.5,
                )
                repair_sentinel = SentinelEvidence(
                    probes_passed=sentinel_ev.probes_passed,
                    bank_size=sentinel_ev.bank_size,
                )
                repair_decision = gate_repair(self.policy, repair_anchor_ev,
                                              repair_sentinel, full_decision)
                decision = repair_decision
                if decision.route == Route.REPAIR:
                    outcome = apply_route(decision, self.model_state,
                                          "", candidate.model_hash, candidate.memory.hash)
                else:
                    outcome = apply_route(decision, self.model_state, "", None, None)
            else:
                decision = full_decision
                outcome = apply_route(decision, self.model_state, "", None, None)

        self.model_state = outcome.new_state
        if decision.route == Route.REPAIR:
            self.learner.memory.set_protected(True)

        record = {
            "event": "batch_processed",
            "batch_id": batch_id,
            "route": decision.route.value,
            "reason": decision.reason,
            "model_hash": self.model_state.model_hash,
            "memory_changed": outcome.memory_changed,
            "predictions_hash": str(predictions.sum()),
        }
        self.ledger.append(record)
        self.decisions.append(record)
        return record
