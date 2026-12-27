import unittest
from CORE.deepcore_runtime import DeepCoreLedger
from CORE.integrated_evidence import build_receipt
from CORE.execution_dag import validate_graph


class IntegratedEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.ledger = DeepCoreLedger(["v1", "v2", "v3", "v4"])
        self.root = self.ledger.state_root()

    def test_read_only_ledger_reference(self):
        r = build_receipt(self.root, [1, 1], [[0, 1, -5]], [1, 1])
        self.assertEqual(r["records"]["qsi-result"]["minimum"], -3)
        self.assertEqual(r["records"]["qsi-result"]["verdict"], "OPTIMAL")
        self.assertEqual(r["authority"], "ADVISORY_ONLY")
        self.assertEqual(r["records"]["ledger-context"]["root_authority"], "UNVERIFIED_REFERENCE")
        self.assertEqual(r["graph"], validate_graph(r["nodes"]))
        self.assertEqual(self.ledger.state_root(), self.root)
        self.assertEqual(self.ledger.events, [])
        self.assertEqual(self.ledger.blocks, [])

    def test_deterministic_order(self):
        a = build_receipt(self.root, [1, 2, 3], [[1, 2, -7], [0, 1, 1]], [1, 1, 1])
        b = build_receipt(self.root, [1, 2, 3], [[0, 1, 1], [1, 2, -7]], [1, 1, 1])
        self.assertEqual(a, b)

    def test_changed_inputs_rejected(self):
        r = build_receipt(self.root, [1, 1], [[0, 1, -5]], [1, 1])
        d = r["graph"]["sha256"]
        self.assertEqual(r, build_receipt(self.root, [1, 1], [[0, 1, -5]], [1, 1], d))
        for args in [("0"*64, [1, 1], [[0, 1, -5]], [1, 1]),
                     (self.root, [2, 1], [[0, 1, -5]], [1, 1]),
                     (self.root, [1, 1], [[0, 1, -4]], [1, 1]),
                     (self.root, [1, 1], [[0, 1, -5]], [0, 0])]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                build_receipt(*args, expected_digest=d)

    def test_classical_fallback_and_gap(self):
        self.assertEqual(build_receipt(self.root, [-1], [])["records"]["qsi-result"]["verdict"],
                         "NO_CANDIDATE")
        self.assertEqual(build_receipt(self.root, [-1], [], [0])["records"]["qsi-result"]["optimality_gap"], 1)

    def test_malformed_input(self):
        for args in [("bad", [0], []), (self.root, [True], []), (self.root, [0], [], [2])]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                build_receipt(*args)


if __name__ == "__main__":
    unittest.main()
