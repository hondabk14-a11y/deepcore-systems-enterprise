import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from CORE.evidence_inventory import inventory_commitment, verify_inventory
from CORE.evidence_store import EvidenceStore
from CORE.integrated_evidence import build_receipt


class EvidenceInventoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "receipts.sqlite"
        self.old = Path(temp.name) / "old.sqlite"
        self.store = EvidenceStore(self.path)
        self.entries = []
        self.add(1)
        with closing(sqlite3.connect(self.path)) as src, closing(sqlite3.connect(self.old)) as dst:
            src.backup(dst)
        self.add(2)

    def add(self, value):
        root = str(value) * 64
        receipt = build_receipt(root, [-value], [], [1])
        digest = receipt["graph"]["sha256"]
        self.store.put(json.dumps(receipt).encode("ascii"), digest, root)
        self.entries.append([digest, root])

    def check(self, path=None):
        return verify_inventory(path or self.path, self.entries, inventory_commitment(self.entries))

    def test_exact_inventory(self):
        self.assertEqual(self.check()["count"], 2)
        self.assertEqual(inventory_commitment(self.entries), inventory_commitment(self.entries[::-1]))

    def test_old_backup_rejected(self):
        with self.assertRaises(ValueError):
            self.check(self.old)

    def test_missing_record(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("DELETE FROM receipts WHERE digest=?", (self.entries[0][0],))
        with self.assertRaises(ValueError):
            self.check()

    def test_corruption(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE receipts SET body=?", (b'{}',))
        with self.assertRaises(ValueError):
            self.check()

    def test_unexpected_record(self):
        expected = list(self.entries)
        self.add(3)
        with self.assertRaises(ValueError):
            verify_inventory(self.path, expected, inventory_commitment(expected))

    def test_invalid_anchor_and_duplicate(self):
        with self.assertRaises(ValueError):
            verify_inventory(self.path, self.entries, "0"*64)
        with self.assertRaises(ValueError):
            inventory_commitment(self.entries + [self.entries[0]])

    def test_absent_database_is_not_created(self):
        missing = self.path.parent / "missing.sqlite"
        with self.assertRaises(FileNotFoundError):
            self.check(missing)
        self.assertFalse(missing.exists())


if __name__ == "__main__":
    unittest.main()
