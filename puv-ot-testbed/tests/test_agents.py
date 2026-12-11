"""E4 Agents: basic agent tests (without docker-compose)."""
import os
import tempfile
from pathlib import Path

import numpy as np
import pytest
import yaml

from puvot.agents.orchestrator import OrchestratorAgent
from puvot.agents.verification import VerificationAgent
from puvot.agents.delivery import DeliveryAgent, DeliveryRecord
from puvot.agents.audit import AuditAgent
from puvot.agents.scorer import SealedScorer


POLICY_PATH = Path(__file__).resolve().parent.parent / "policy.yaml"


class TestOrchestrator:
    def test_manifest_creation(self):
        with tempfile.TemporaryDirectory() as td:
            orch = OrchestratorAgent(POLICY_PATH, Path(td))
            manifest = orch.create_manifest(
                session_id=0,
                arm_order=["CT", "ST", "CL", "SL"],
                input_hashes={"stream": "abc123"},
            )
            assert manifest.session_id == 0
            assert manifest.policy_hash == orch.policy_hash

    def test_arm_randomization(self):
        with tempfile.TemporaryDirectory() as td:
            orch = OrchestratorAgent(POLICY_PATH, Path(td))
            order = orch.randomize_arm_order(0, 42)
            assert set(order) == {"CT", "ST", "CL", "SL"}
            assert len(order) == 4

    def test_identity_check_pass(self):
        with tempfile.TemporaryDirectory() as td:
            orch = OrchestratorAgent(POLICY_PATH, Path(td))
            preds = {"CT": [1, 0, 1], "ST": [1, 0, 1], "CL": [1, 0, 1], "SL": [1, 0, 1]}
            assert orch.check_identity(preds, batch_id=5)

    def test_identity_check_fail(self):
        with tempfile.TemporaryDirectory() as td:
            orch = OrchestratorAgent(POLICY_PATH, Path(td))
            preds = {"CT": [1, 0, 1], "ST": [1, 0, 0], "CL": [1, 0, 1], "SL": [1, 0, 1]}
            assert not orch.check_identity(preds, batch_id=5)


class TestVerification:
    def test_audit_response(self):
        with tempfile.TemporaryDirectory() as td:
            vf = VerificationAgent(Path(td), session_id=0)
            resp = vf.answer_audit(
                batch_id=10,
                request_ids=[0, 1, 2],
                true_labels={0: 1, 1: 0, 2: 1},
            )
            assert resp["status"] == "ok"
            assert resp["n_verified"] == 3

    def test_withheld_response(self):
        with tempfile.TemporaryDirectory() as td:
            vf = VerificationAgent(Path(td), session_id=0)
            resp = vf.answer_audit(batch_id=42, request_ids=[0], true_labels={}, withhold=True)
            assert resp["status"] == "expired"
            assert resp["n_verified"] == 0


class TestDelivery:
    def test_delivery(self):
        with tempfile.TemporaryDirectory() as td:
            dl = DeliveryAgent(Path(td), session_id=0)
            record = DeliveryRecord(batch_id=5, payload={"data": "test"}, signature=b"sig")
            result = dl.deliver(record)
            assert result["status"] == "delivered"
            assert not result["is_duplicate"]

    def test_duplicate_detection(self):
        with tempfile.TemporaryDirectory() as td:
            dl = DeliveryAgent(Path(td), session_id=0)
            record = DeliveryRecord(batch_id=5, payload={"data": "test"}, signature=b"sig")
            dl.deliver(record)
            result = dl.deliver(record)
            assert result["is_duplicate"]


class TestAudit:
    def test_source_overlap_clean(self):
        with tempfile.TemporaryDirectory() as td:
            au = AuditAgent(Path(td), session_id=0)
            result = au.check_source_overlap(
                scoring_ids={100, 101, 102},
                training_ids={0, 1, 2},
                audit_ids={50, 51},
                sentinel_ids={70, 71},
            )
            assert result["clean"]
            assert len(au.get_violations()) == 0

    def test_source_overlap_violation(self):
        with tempfile.TemporaryDirectory() as td:
            au = AuditAgent(Path(td), session_id=0)
            result = au.check_source_overlap(
                scoring_ids={1, 2, 3},
                training_ids={2, 4, 6},
                audit_ids=set(),
                sentinel_ids=set(),
            )
            assert not result["clean"]
            assert len(au.get_violations()) == 1


class TestScorer:
    def test_scoring(self):
        with tempfile.TemporaryDirectory() as td:
            sc = SealedScorer(Path(td), session_id=0)
            rng = np.random.default_rng(42)
            X, y = sc.generate_sealed_set(100, rng, n_features=10)
            assert X.shape == (100, 10)
            assert len(y) == 100
            assert sum(y) == 50
