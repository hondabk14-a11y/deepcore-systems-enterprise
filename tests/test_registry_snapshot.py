import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from CORE.checkpoint_registry import CheckpointRegistry
from CORE.deepcore_crypto import Ed25519Identity
from CORE.registry_snapshot import registry_snapshot, verify_registry_snapshot


class RegistrySnapshotTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.path = Path(t.name) / "registry.sqlite"
        self.backup = Path(t.name) / "backup.sqlite"
        self.key = Ed25519Identity.generate()
        self.reg = CheckpointRegistry.initialize(self.path, "synthetic", self.key.public_key_bytes)

    def expected(self):
        h = self.reg.head()
        return dict(expected_sequence=h["sequence"], expected_digest=h["digest"], expected_key=h["key_id"])

    def copy(self):
        with closing(sqlite3.connect(self.path)) as src, closing(sqlite3.connect(self.backup)) as dst:
            src.backup(dst)

    def test_valid_backup(self):
        anchor = registry_snapshot(self.path)["sha256"]
        self.copy()
        self.assertEqual(verify_registry_snapshot(self.backup, anchor)["production_certification"], "NOT_CERTIFIED")

    def test_revocation_changes_commitment_and_rejects_old_backup(self):
        self.copy()
        self.reg.revoke(**self.expected())
        anchor = registry_snapshot(self.path)["sha256"]
        self.assertNotEqual(registry_snapshot(self.backup)["sha256"], anchor)
        with self.assertRaises(ValueError):
            verify_registry_snapshot(self.backup, anchor)

    def test_rotation_changes_commitment(self):
        self.copy()
        self.reg.rotate(Ed25519Identity.generate().public_key_bytes, **self.expected())
        with self.assertRaises(ValueError):
            verify_registry_snapshot(self.backup, registry_snapshot(self.path)["sha256"])

    def test_invalid_key_state_rejected(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE keys SET status='UNKNOWN'")
        with self.assertRaises(ValueError):
            registry_snapshot(self.path)

    def test_wrong_key_bytes_rejected(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE keys SET public=?", (b"0"*32,))
        with self.assertRaises(ValueError):
            registry_snapshot(self.path)

    def test_requires_external_digest_and_existing_file(self):
        with self.assertRaises(ValueError):
            verify_registry_snapshot(self.path, None)
        with self.assertRaises(FileNotFoundError):
            registry_snapshot(self.backup)
        self.assertFalse(self.backup.exists())
