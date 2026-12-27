import json
import tempfile
import unittest
from pathlib import Path

from CORE.deepcore_crypto import Ed25519Identity
from CORE.evidence_checkpoint import checkpoint_bytes, verify_checkpoint
from CORE.evidence_inventory import inventory_commitment
from CORE.evidence_store import EvidenceStore
from CORE.integrated_evidence import build_receipt


class EvidenceCheckpointTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "receipts.sqlite"
        root = "1" * 64
        receipt = build_receipt(root, [-1], [], [1])
        digest = receipt["graph"]["sha256"]
        EvidenceStore(self.path).put(json.dumps(receipt).encode("ascii"), digest, root)
        self.entries = [[digest, root]]
        self.identity = Ed25519Identity.generate()
        self.body = {"version": 1, "stream": "synthetic-pilot", "key_id": self.identity.key_id,
                     "sequence": 1, "issued_at": 1000, "previous": "0"*64,
                     "inventory_sha256": inventory_commitment(self.entries)}

    def check(self, body=None, signature=None, **kwargs):
        body = self.body if body is None else body
        signature = self.identity.sign(checkpoint_bytes(body)) if signature is None else signature
        policy = dict(stream="synthetic-pilot", prior_sequence=0, prior_digest="0"*64,
                      now=1100, max_age=300)
        policy.update(kwargs)
        return verify_checkpoint(self.path, self.entries, body, signature,
                                 self.identity.public_key_bytes, **policy)

    def test_valid(self):
        self.assertEqual(self.check()["verdict"], "SIGNED_INVENTORY_MATCH")

    def test_signature_and_wrong_key(self):
        signature = self.identity.sign(checkpoint_bytes(self.body))
        changed = dict(self.body, issued_at=1001)
        with self.assertRaises(ValueError):
            self.check(changed, signature)
        other = Ed25519Identity.generate()
        with self.assertRaises(ValueError):
            verify_checkpoint(self.path, self.entries, self.body, signature,
                              other.public_key_bytes, stream="synthetic-pilot",
                              prior_sequence=0, prior_digest="0"*64, now=1100)

    def test_sequence_and_link(self):
        first = self.check()
        for changed in (dict(self.body, sequence=3), dict(self.body, previous="2"*64)):
            with self.assertRaises(ValueError):
                self.check(changed)
        with self.assertRaises(ValueError):
            self.check(prior_sequence=1, prior_digest=first["checkpoint_sha256"])
        next_body = dict(self.body, sequence=2, previous=first["checkpoint_sha256"])
        self.assertEqual(self.check(next_body, prior_sequence=1,
                                    prior_digest=first["checkpoint_sha256"])["sequence"], 2)

    def test_freshness(self):
        for now in (999, 1301):
            with self.subTest(now=now), self.assertRaises(ValueError):
                self.check(now=now)

    def test_stream_and_inventory(self):
        with self.assertRaises(ValueError):
            self.check(stream="other")
        with self.assertRaises(ValueError):
            self.check(dict(self.body, inventory_sha256="3"*64))

    def test_schema(self):
        for body in (dict(self.body, version=True), dict(self.body, sequence=True),
                     dict(self.body, extra=1)):
            with self.assertRaises(ValueError):
                checkpoint_bytes(body)


if __name__ == "__main__":
    unittest.main()
