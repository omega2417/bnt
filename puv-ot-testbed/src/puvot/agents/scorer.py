"""Sealed scorer: evaluates models on reserved cases AFTER run closes.

CAN: score selected model and full candidate on 1000 sealed cases (after run)
CANNOT: influence policy during the run
"""
from pathlib import Path
from typing import Any

import numpy as np

from puvot.crypto import generate_keypair
from puvot.ledger import Ledger


class SealedScorer:
    def __init__(self, output_dir: Path, session_id: int):
        self.session_id = session_id
        self._private_key, self._public_key = generate_keypair()
        self.ledger = Ledger(
            str(output_dir / f"scorer_{session_id}.jsonl"),
            agent_name="sealed_scorer",
            private_key=self._private_key,
        )

    def generate_sealed_set(self, n_cases: int, rng: np.random.Generator,
                            n_features: int = 172) -> tuple[np.ndarray, np.ndarray]:
        """Generate balanced sealed evaluation set: half positive, half negative."""
        half = n_cases // 2
        X = rng.standard_normal((n_cases, n_features))
        y = np.array([1] * half + [0] * (n_cases - half))
        return X, y

    def score_models(self, batch_id: int,
                     sealed_X: np.ndarray, sealed_y: np.ndarray,
                     selected_model: Any, full_candidate: Any) -> dict:
        """Score both models on sealed cases. Returns loss difference."""
        preds_selected = selected_model.predict(sealed_X)
        preds_full = full_candidate.predict(sealed_X)

        errors_selected = int(np.sum(preds_selected != sealed_y))
        errors_full = int(np.sum(preds_full != sealed_y))
        loss_diff = errors_selected - errors_full

        result = {
            "event": "sealed_scoring",
            "batch_id": batch_id,
            "n_cases": len(sealed_y),
            "errors_selected": errors_selected,
            "errors_full": errors_full,
            "loss_difference": loss_diff,
        }
        self.ledger.append(result)
        return result
