"""Bounded classical reference for QSI binary optimization; no external execution."""
from itertools import product

MAX_BITS = 12
MAX_COEFF = 1_000_000


def _validate(linear, quadratic):
    if type(linear) is not list or not 1 <= len(linear) <= MAX_BITS:
        raise ValueError("invalid linear terms")
    n = len(linear)
    if any(type(c) is not int or abs(c) > MAX_COEFF for c in linear):
        raise ValueError("invalid coefficient")
    if type(quadratic) is not list or len(quadratic) > n * (n - 1) // 2:
        raise ValueError("invalid quadratic terms")
    terms = {}
    for term in quadratic:
        if type(term) is not list or len(term) != 3:
            raise ValueError("invalid term")
        i, j, c = term
        if any(type(x) is not int for x in term) or not 0 <= i < j < n or abs(c) > MAX_COEFF or (i, j) in terms:
            raise ValueError("invalid or duplicate quadratic term")
        terms[i, j] = c
    return tuple(linear), tuple((i, j, c) for (i, j), c in sorted(terms.items()))


def _score(linear, terms, bits):
    return sum(c * b for c, b in zip(linear, bits)) + sum(c * bits[i] * bits[j] for i, j, c in terms)


def compare_candidate(linear, quadratic, candidate=None):
    """Minimize an integer QUBO; verify candidate against exact classical fallback.

    A candidate is untrusted input, not proof of quantum execution. Ties select
    the lexicographically smallest optimum. No result authorizes an action.
    """
    linear, terms = _validate(linear, quadratic)
    n = len(linear)
    if candidate is not None and (type(candidate) is not list or len(candidate) != n or any(type(b) is not int or b not in (0, 1) for b in candidate)):
        raise ValueError("invalid candidate")
    score, bits = min((_score(linear, terms, b), b) for b in product((0, 1), repeat=n))
    candidate_score = None if candidate is None else _score(linear, terms, candidate)
    return {"version": 1, "classical_bits": list(bits), "minimum": score,
            "candidate_score": candidate_score,
            "optimality_gap": None if candidate_score is None else candidate_score - score,
            "verdict": "NO_CANDIDATE" if candidate_score is None else "OPTIMAL" if candidate_score == score else "SUBOPTIMAL"}
