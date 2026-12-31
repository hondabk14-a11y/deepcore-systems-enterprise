import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from CORE.checkpoint_registry import CheckpointRegistry
from CORE.deepcore_crypto import Ed25519Identity
from CORE.evidence_checkpoint import checkpoint_bytes
from CORE.evidence_inventory import inventory_commitment
from CORE.evidence_store import EvidenceStore
from CORE.integrated_evidence import build_receipt


class CheckpointRegistryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "registry.sqlite"
        self.evidence = Path(temp.name) / "evidence.sqlite"
        root = "1"*64
        receipt = build_receipt(root, [-1], [], [1])
        digest = receipt["graph"]["sha256"]
        EvidenceStore(self.evidence).put(json.dumps(receipt).encode("ascii"), digest, root)
        self.entries = [[digest, root]]
        self.identity = Ed25519Identity.generate()
        self.reg = CheckpointRegistry.initialize(self.path, "pilot", self.identity.public_key_bytes)

    def expected(self, head=None):
        h = self.reg.head() if head is None else head
        return dict(expected_sequence=h["sequence"], expected_digest=h["digest"],
                    expected_key=h["key_id"])

    def advance(self, identity=None, head=None, issued_at=1000):
        identity = self.identity if identity is None else identity
        h = self.reg.head() if head is None else head
        body = dict(version=1, stream="pilot", key_id=identity.key_id,
                    sequence=h["sequence"]+1, issued_at=issued_at, previous=h["digest"],
                    inventory_sha256=inventory_commitment(self.entries))
        return self.reg.advance(self.evidence, self.entries, body,
                                identity.sign(checkpoint_bytes(body)), now=1100, **self.expected(h))

    def test_persistent_head(self):
        r = self.advance()
        self.assertEqual(CheckpointRegistry(self.path).head()["digest"], r["checkpoint_sha256"])
        self.assertEqual(self.reg.head()["sequence"], 1)

    def test_concurrent_compare_and_swap(self):
        initial = self.reg.head()
        def attempt(_):
            try:
                self.advance(head=initial)
                return True
            except ValueError:
                return False
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(attempt, range(2)))
        self.assertEqual(sorted(outcomes), [False, True])
        self.assertEqual(self.reg.head()["sequence"], 1)

    def test_rotation(self):
        self.advance()
        new = Ed25519Identity.generate()
        self.reg.rotate(new.public_key_bytes, **self.expected())
        with self.assertRaises(ValueError):
            self.advance()
        self.assertEqual(self.advance(new)["sequence"], 2)
        with self.assertRaises(ValueError):
            self.reg.rotate(self.identity.public_key_bytes, **self.expected())

    def test_revocation(self):
        self.reg.revoke(**self.expected())
        with self.assertRaises(ValueError):
            self.advance()
        self.assertEqual(self.reg.head()["sequence"], 0)
        new = Ed25519Identity.generate()
        self.reg.rotate(new.public_key_bytes, **self.expected())
        self.assertEqual(self.advance(new)["sequence"], 1)

    def test_timestamp_regression_and_failed_write(self):
        self.advance()
        h = self.reg.head()
        with self.assertRaises(ValueError):
            self.advance(issued_at=999)
        self.assertEqual(self.reg.head(), h)

    def test_no_silent_reset(self):
        with self.assertRaises(FileExistsError):
            CheckpointRegistry.initialize(self.path, "pilot", self.identity.public_key_bytes)
        absent = self.path.parent / "absent.sqlite"
        with self.assertRaises(FileNotFoundError):
            CheckpointRegistry(absent)
        self.assertFalse(absent.exists())


if __name__ == "__main__":
    unittest.main()
