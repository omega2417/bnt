"""Orchestrator agent: locks manifest, randomizes arm order, clones state at branch.

CAN: block manifest, randomize arm order, clone state at branch point, set deadlines
CANNOT: change policy.yaml, labels, results
"""
import hashlib
import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from puvot.crypto import file_sha256, generate_keypair
from puvot.ledger import Ledger
from puvot.seeds import derive_seed


@dataclass
class SessionManifest:
    session_id: int
    policy_hash: str
    policy_version: str
    generator_version: str
    python_version: str
    library_versions: dict[str, str]
    seed_scheme: str
    arm_order: list[str]
    input_hashes: dict[str, str]
    created_at: str = ""


class OrchestratorAgent:
    def __init__(self, policy_path: Path, output_dir: Path):
        self.policy_path = policy_path
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

        with open(policy_path) as f:
            self.policy = yaml.safe_load(f)

        self.policy_hash = file_sha256(str(policy_path))
        self._private_key, self._public_key = generate_keypair()
        self.ledger = Ledger(
            str(output_dir / "orchestrator.jsonl"),
            agent_name="orchestrator",
            private_key=self._private_key,
        )

    def create_manifest(self, session_id: int, arm_order: list[str],
                        input_hashes: dict[str, str]) -> SessionManifest:
        import sys
        import sklearn
        import numpy
        import pandas

        manifest = SessionManifest(
            session_id=session_id,
            policy_hash=self.policy_hash,
            policy_version=self.policy["policy_version"],
            generator_version="synth-1.0",
            python_version=sys.version,
            library_versions={
                "scikit-learn": sklearn.__version__,
                "numpy": numpy.__version__,
                "pandas": pandas.__version__,
            },
            seed_scheme="H(session, replicate, batch, purpose)",
            arm_order=arm_order,
            input_hashes=input_hashes,
            created_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        )

        self.ledger.append({
            "event": "manifest_created",
            "session_id": session_id,
            "policy_hash": self.policy_hash,
            "arm_order": arm_order,
        })
        return manifest

    def randomize_arm_order(self, session_id: int, seed: int) -> list[str]:
        """Randomize execution order of the 4 arms within a session."""
        import numpy as np
        rng = np.random.default_rng(derive_seed(session_id, seed, 0, "arm_order"))
        arms = ["CT", "ST", "CL", "SL"]
        rng.shuffle(arms)
        return list(arms)

    def set_deadline(self, session_id: int, batch_id: int, deadline: float) -> None:
        self.ledger.append({
            "event": "deadline_set",
            "session_id": session_id,
            "batch_id": batch_id,
            "deadline": deadline,
        })

    def check_identity(self, predictions: dict[str, Any], batch_id: int) -> bool:
        """Verify identical predictions across all 4 arms in batches 0-29."""
        hashes = set()
        for arm, preds in predictions.items():
            h = hashlib.sha256(str(preds).encode()).hexdigest()
            hashes.add(h)
        identical = len(hashes) == 1
        if not identical:
            self.ledger.append({
                "event": "identity_mismatch",
                "batch_id": batch_id,
                "arm_hashes": {arm: hashlib.sha256(str(p).encode()).hexdigest()
                               for arm, p in predictions.items()},
            })
        return identical
