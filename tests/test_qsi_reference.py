import unittest
from CORE.qsi_reference import compare_candidate


class QsiReferenceTests(unittest.TestCase):
    def test_linear(self):
        r = compare_candidate([-3, 2], [], [1, 0])
        self.assertEqual((r['minimum'], r['classical_bits'], r['verdict']), (-3, [1, 0], 'OPTIMAL'))

    def test_interaction(self):
        r = compare_candidate([1, 1], [[0, 1, -5]], [0, 0])
        self.assertEqual((r['minimum'], r['optimality_gap'], r['verdict']), (-3, 3, 'SUBOPTIMAL'))

    def test_ties_and_missing(self):
        r = compare_candidate([0, 0], [])
        self.assertEqual((r['classical_bits'], r['verdict'], r['optimality_gap']), ([0, 0], 'NO_CANDIDATE', None))
        self.assertEqual(compare_candidate([0, 0], [], [1, 1])['verdict'], 'OPTIMAL')

    def test_order_invariance(self):
        self.assertEqual(compare_candidate([1, -1, 2], [[1, 2, -3], [0, 1, 4]]), compare_candidate([1, -1, 2], [[0, 1, 4], [1, 2, -3]]))

    def test_invalid_inputs(self):
        for args in [([], []), ([0]*13, []), ([True], []), ([1000001], []), ([0,0], [[1,0,1]]), ([0,0], [[0,1,1],[0,1,1]]), ([0], [], [True]), ([0], [], [2]), ([0], [], [])]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                compare_candidate(*args)

    def test_bound(self):
        self.assertEqual(compare_candidate([-1]*12, [])['minimum'], -12)


if __name__ == '__main__':
    unittest.main()
