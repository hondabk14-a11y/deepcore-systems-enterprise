import copy
import hashlib
import tempfile
import unittest
from pathlib import Path

from CORE.checkpoint_registry import CheckpointRegistry
from CORE.deepcore_crypto import Ed25519Identity
from CORE.operational_attestations import KINDS, statement_bytes, verify_bundle
from CORE.registry_snapshot import registry_snapshot


class OperationalAttestationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "registry.sqlite"
        self.key = Ed25519Identity.generate()
        self.reg = CheckpointRegistry.initialize(self.path, "pilot", self.key.public_key_bytes)
        self.release = "a"*40
        self.env = "synthetic"
        self.statements = {}
        self.policies = {}
        self.signers = {}
        for kind in KINDS:
            key = Ed25519Identity.generate()
            self.signers[kind] = key
            body = dict(version=1, kind=kind, release=self.release, environment=self.env,
                        subject_sha256=registry_snapshot(self.path)["sha256"] if kind == "registry" else "b"*64,
                        key_id=key.key_id, issued_at=100, expires_at=200, sequence=1)
            self.set_statement(kind, key, body)

    def set_statement(self, kind, key, body):
        payload = statement_bytes(body)
        self.statements[kind] = dict(body=body, signature=key.sign(payload))
        self.policies[kind] = dict(public_key=key.public_key_bytes,
                                   sha256=hashlib.sha256(payload).hexdigest(), sequence=body["sequence"])

    def verify(self, **kw):
        args = dict(release=self.release, environment=self.env, now=150)
        args.update(kw)
        return verify_bundle(self.path, self.statements, self.policies, **args)

    def test_complete_bundle_not_certification(self):
        self.assertEqual(self.verify()["production_certification"], "NOT_CERTIFIED")

    def test_missing_role(self):
        del self.statements["custody"]
        with self.assertRaises(ValueError):
            self.verify()

    def test_wrong_release_or_environment(self):
        for args in (dict(release="c"*40), dict(environment="other")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.verify(**args)

    def test_expired_and_future(self):
        for now in (99, 200):
            with self.subTest(now=now), self.assertRaises(ValueError):
                self.verify(now=now)

    def test_external_pin_and_sequence(self):
        policy = self.policies["registry"]
        original = copy.deepcopy(policy)
        policy["sha256"] = "d"*64
        with self.assertRaises(ValueError):
            self.verify()
        policy.update(original)
        policy["sequence"] = 2
        with self.assertRaises(ValueError):
            self.verify()

    def test_distinct_role_keys(self):
        body = dict(self.statements["custody"]["body"], key_id=self.signers["registry"].key_id)
        self.set_statement("custody", self.signers["registry"], body)
        with self.assertRaises(ValueError):
            self.verify()

    def test_invalid_signature(self):
        self.statements["telemetry"]["signature"] = "A"*86
        with self.assertRaises(ValueError):
            self.verify()

    def test_registry_revocation_changes_state(self):
        h = self.reg.head()
        self.reg.revoke(expected_sequence=h["sequence"], expected_digest=h["digest"], expected_key=h["key_id"])
        with self.assertRaises(ValueError):
            self.verify()
