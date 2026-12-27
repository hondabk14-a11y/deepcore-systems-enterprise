import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from CORE.evidence_store import EvidenceStore
from CORE.integrated_evidence import build_receipt


class EvidenceStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "evidence.sqlite"
        self.root = "1" * 64
        receipt = build_receipt(self.root, [1, 1], [[0, 1, -5]], [1, 1])
        self.digest = receipt["graph"]["sha256"]
        self.raw = json.dumps(receipt).encode("ascii")
        self.store = EvidenceStore(self.path)

    def test_persist_and_reopen(self):
        self.assertEqual(self.store.put(self.raw, self.digest, self.root), "STORED")
        self.assertEqual(EvidenceStore(self.path).get(self.digest, self.root), self.raw)

    def test_idempotence(self):
        self.store.put(self.raw, self.digest, self.root)
        self.assertEqual(self.store.put(self.raw, self.digest, self.root), "ALREADY_PRESENT")
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM receipts").fetchone()[0], 1)

    def test_invalid_write_leaves_no_receipt(self):
        with self.assertRaises(ValueError):
            self.store.put(b'{}', self.digest, self.root)
        with self.assertRaises(KeyError):
            self.store.get(self.digest, self.root)

    def test_wrong_external_root(self):
        self.store.put(self.raw, self.digest, self.root)
        with self.assertRaises(ValueError):
            self.store.get(self.digest, "2"*64)

    def test_corruption_fails_closed(self):
        self.store.put(self.raw, self.digest, self.root)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE receipts SET body=? WHERE digest=?", (b'{}', self.digest))
        with self.assertRaises(ValueError):
            self.store.get(self.digest, self.root)
        with self.assertRaises(ValueError):
            self.store.put(self.raw, self.digest, self.root)

    def test_sqlite_backup_restore(self):
        self.store.put(self.raw, self.digest, self.root)
        target = Path(self.temp.name) / "restored.sqlite"
        with closing(sqlite3.connect(self.path)) as src, closing(sqlite3.connect(target)) as dst:
            src.backup(dst)
        recovered = EvidenceStore(target)
        self.assertEqual(recovered.get(self.digest, self.root), self.raw)


if __name__ == "__main__":
    unittest.main()
