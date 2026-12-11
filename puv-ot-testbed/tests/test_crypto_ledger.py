"""Tests for crypto utilities and append-only ledger."""
import os
import tempfile

import pytest

from puvot.crypto import generate_keypair, sign_record, verify_signature, hash_record, public_key_bytes
from puvot.ledger import Ledger


class TestCrypto:
    def test_sign_verify(self):
        priv, pub = generate_keypair()
        data = b"test message"
        sig = sign_record(priv, data)
        assert verify_signature(pub, data, sig)

    def test_verify_wrong_data(self):
        priv, pub = generate_keypair()
        sig = sign_record(priv, b"original")
        assert not verify_signature(pub, b"tampered", sig)

    def test_hash_chain(self):
        h1 = hash_record({"a": 1}, "0" * 64)
        h2 = hash_record({"a": 1}, h1)
        assert h1 != h2
        assert len(h1) == 64


class TestLedger:
    def test_append_and_verify(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "test.jsonl")
            ledger = Ledger(path, "test_agent")
            ledger.append({"event": "test1", "value": 42})
            ledger.append({"event": "test2", "value": 43})
            valid, count = ledger.verify_chain()
            assert valid
            assert count == 2

    def test_signed_ledger(self):
        with tempfile.TemporaryDirectory() as td:
            priv, pub = generate_keypair()
            path = os.path.join(td, "signed.jsonl")
            ledger = Ledger(path, "signed_agent", private_key=priv)
            ledger.append({"event": "signed_event"})
            valid, count = ledger.verify_chain()
            assert valid
            assert count == 1

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "persist.jsonl")
            l1 = Ledger(path, "agent")
            l1.append({"event": "first"})
            l2 = Ledger(path, "agent")
            assert l2.count == 1
            l2.append({"event": "second"})
            valid, count = l2.verify_chain()
            assert valid
            assert count == 2
