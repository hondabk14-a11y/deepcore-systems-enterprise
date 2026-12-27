# Integrated evidence reference v1

This is an advisory demonstration combining the draft execution-DAG and QSI reference implementations with a caller-supplied DeepCore state root. It does not establish finality, authenticate a ledger root, verify source truth, execute workloads, or authorize transactions.

The receipt binds the root reference, canonical integer QUBO input (including optional candidate), and exact classical result using domain-separated SHA-256 hashes and the DAG commitment. The expected commitment must originate from a separately trusted source; an attacker who replaces all records and recomputes hashes can otherwise produce a self-consistent receipt. All input/output schemas here are proposed and versioned. Use only bounded synthetic inputs, not production custody or personal data.

## Review gates

- Compare source hashes to the exact #64 and #65 candidates.
- Run the existing and new Python test suites; record actual hosted run IDs.
- Review canonical encoding and ledger-root trust boundaries independently.
- Keep live infrastructure, custody, recovery, observability, and independent certification as distinct operational gates.
- A QSI stability index and real quantum execution are outside this reference's scope.
