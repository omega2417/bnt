"""Tests for the append-only hash-chained journal."""
import json
import os
import shutil
import tempfile

from truot.prototype.journal import append_journal, chain_ok
from truot.prototype.storage import Store, write_durable


class TestJournal:
    def setup_method(self):
        self.tmpdir = tempfile.mkdtemp(prefix="truot_test_")
        self.st = Store(self.tmpdir)
        write_durable(self.st.path("journal"), b"")

    def teardown_method(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_empty_journal_valid(self):
        assert chain_ok(self.st)

    def test_append_and_verify(self):
        controls = frozenset(["jrn"])
        append_journal(self.st, controls, "submit", digest="abc123")
        append_journal(self.st, controls, "verified")
        assert chain_ok(self.st)

    def test_tampered_journal_invalid(self):
        controls = frozenset(["jrn"])
        append_journal(self.st, controls, "submit", digest="abc123")
        append_journal(self.st, controls, "verified")
        path = self.st.path("journal")
        with open(path, "r+b") as f:
            content = f.read()
            f.seek(0)
            f.write(content.replace(b"submit", b"tamper"))
        assert not chain_ok(self.st)

    def test_no_journal_control_skips(self):
        controls = frozenset(["sig"])  # no "jrn"
        append_journal(self.st, controls, "submit", digest="abc123")
        raw = open(self.st.path("journal"), "rb").read()
        assert raw == b""

    def test_record_count(self):
        controls = frozenset(["jrn"])
        append_journal(self.st, controls, "submit")
        append_journal(self.st, controls, "verified")
        append_journal(self.st, controls, "canary")
        raw = open(self.st.path("journal"), "rb").read()
        lines = [l for l in raw.strip().split(b"\n") if l]
        assert len(lines) == 3
