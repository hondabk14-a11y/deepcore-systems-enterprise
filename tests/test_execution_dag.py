import unittest
from CORE.execution_dag import validate_graph


def node(name, deps=(), digest="a" * 64):
    return {"id": name, "depends_on": list(deps), "evidence_sha256": digest}


class ExecutionDagTests(unittest.TestCase):
    def test_order_and_permutation(self):
        a = [node("c", ["b", "a"]), node("b"), node("a")]
        b = [node("a"), node("b"), node("c", ["a", "b"])]
        self.assertEqual(validate_graph(a), validate_graph(b))
        self.assertEqual(validate_graph(a)["order"], ["a", "b", "c"])

    def test_commitment(self):
        nodes = [node("a"), node("b", ["a"])]
        digest = validate_graph(nodes)["sha256"]
        self.assertEqual(validate_graph(nodes, digest)["sha256"], digest)
        for changed in ([node("a", digest="b" * 64), node("b", ["a"])],
                        [node("a"), node("b")]):
            with self.assertRaises(ValueError):
                validate_graph(changed, digest)

    def test_rejection(self):
        for invalid in ([], [node("a"), node("a")], [node("a", ["a"])],
                        [node("a", ["b"])], [node("a", ["b"]), node("b", ["a"])],
                        [node("a"), node("b", ["a", "a"])], [node("a", digest="bad")],
                        [node("a\n")], [dict(node("a"), extra=True)],
                        [dict(node("a"), depends_on=[None])]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                validate_graph(invalid)

    def test_iterative_long_chain(self):
        nodes = [node(str(i), [str(i-1)] if i else []) for i in range(1500)]
        self.assertEqual(validate_graph(nodes)["order"], [str(i) for i in range(1500)])

    def test_node_limit(self):
        with self.assertRaises(ValueError):
            validate_graph([node(str(i)) for i in range(10001)])

    def test_bad_expected_digest(self):
        with self.assertRaises(ValueError):
            validate_graph([node("a")], "bad")


if __name__ == "__main__":
    unittest.main()
