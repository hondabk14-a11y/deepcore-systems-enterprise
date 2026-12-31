import copy
import json
import tempfile
import unittest
from pathlib import Path

from CORE.deepcore_runtime import DeepCoreLedger
from CORE.integrated_evidence import build_receipt
from CORE.receipt_verification import verify_receipt


class ReceiptVerificationTests(unittest.TestCase):
    def setUp(self):
        self.root = DeepCoreLedger(["v1", "v2", "v3", "v4"]).state_root()
        self.receipt = build_receipt(self.root, [1, 1], [[0, 1, -5]], [1, 1])
        self.digest = self.receipt["graph"]["sha256"]

    def verify(self, obj):
        return verify_receipt(json.dumps(obj).encode("ascii"), self.digest, self.root)

    def test_valid(self):
        self.assertEqual(self.verify(self.receipt)["verdict"], "MATCHES_SUPPLIED_ANCHORS")

    def test_stored_copy_recovery(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "receipt.json"
            backup = Path(folder) / "backup.json"
            data = json.dumps(self.receipt).encode("ascii")
            p.write_bytes(data)
            backup.write_bytes(data)
            p.write_bytes(b'{}')
            with self.assertRaises(ValueError):
                verify_receipt(p.read_bytes(), self.digest, self.root)
            self.assertEqual(verify_receipt(backup.read_bytes(), self.digest, self.root)["verdict"],
                             "MATCHES_SUPPLIED_ANCHORS")
            p.write_bytes(backup.read_bytes())
            self.assertEqual(verify_receipt(p.read_bytes(), self.digest, self.root)["sha256"], self.digest)

    def test_modified_receipt(self):
        for key, value in [("authority", "AUTHORIZED"), ("version", True),
                           ("production_certification", "CERTIFIED")]:
            obj = copy.deepcopy(self.receipt)
            obj[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.verify(obj)
        obj = copy.deepcopy(self.receipt)
        obj["records"]["qsi-result"]["minimum"] = -99
        with self.assertRaises(ValueError):
            self.verify(obj)

    def test_recomputed_replacement_rejected(self):
        replacement = build_receipt(self.root, [1, 1], [[0, 1, -5]], [0, 0])
        with self.assertRaises(ValueError):
            self.verify(replacement)

    def test_wrong_anchor(self):
        data = json.dumps(self.receipt).encode("ascii")
        for digest, root in [(None, self.root), ("0"*64, self.root), (self.digest, "0"*64)]:
            with self.subTest(digest=digest, root=root), self.assertRaises(ValueError):
                verify_receipt(data, digest, root)

    def test_invalid_json(self):
        for raw in [b'{"version":1,"version":2}', b'{"x":NaN}', b'{', b'[]',
                    b' '*32769, b'\xff', b'['*2000]:
            with self.subTest(raw=raw[:20]), self.assertRaises(ValueError):
                verify_receipt(raw, self.digest, self.root)


if __name__ == "__main__":
    unittest.main()
