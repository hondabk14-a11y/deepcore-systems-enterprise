import importlib.util
import json
import sqlite3
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "BITCOIN" / "witness" / "bkillings_witness.py"
SPEC = importlib.util.spec_from_file_location("bkillings_witness", MODULE_PATH)
witness = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(witness)

A = "a" * 64
B = "b" * 64
C = "c" * 64


def db():
    connection = sqlite3.connect(":memory:")
    connection.execute(
        "CREATE TABLE observations (id INTEGER PRIMARY KEY, height INTEGER, hash TEXT, report TEXT)"
    )
    return connection


def query_for(height, tip, *, previous=None, best=None, syncing=False):
    def query(method, *args):
        if method == "getblockchaininfo":
            return json.dumps({
                "chain": "main",
                "blocks": height,
                "bestblockhash": tip,
                "initialblockdownload": syncing,
            })
        if method == "getblockhash":
            assert previous is not None
            return previous
        if method == "getbestblockhash":
            return best if best is not None else tip
        raise AssertionError(method)
    return query


def test_first_observation_records_mainnet_tip():
    connection = db()
    report = witness.observe(connection, query_for(100, A))
    assert report["height"] == 100
    assert report["tip"] == A
    assert report["verdict"] == "first_observation"
    assert connection.execute("SELECT COUNT(*) FROM observations").fetchone()[0] == 1


def test_previous_checkpoint_is_rechecked():
    connection = db()
    witness.observe(connection, query_for(100, A))
    report = witness.observe(connection, query_for(101, B, previous=A))
    assert report["previous_height"] == 100
    assert report["hash_at_previous_height"] == A
    assert report["verdict"] == "previous_claim_confirmed"


def test_tip_move_aborts_without_committing_observation():
    connection = db()
    before = connection.execute("SELECT COUNT(*) FROM observations").fetchone()[0]
    try:
        witness.observe(connection, query_for(100, A, best=B))
    except RuntimeError as exc:
        assert "Tip moved" in str(exc)
    else:
        raise AssertionError("expected inconsistent observation to fail")
    after = connection.execute("SELECT COUNT(*) FROM observations").fetchone()[0]
    assert after == before


def test_behind_node_defers_prior_checkpoint():
    connection = db()
    witness.observe(connection, query_for(100, A))
    report = witness.observe(connection, query_for(90, B))
    assert report["verdict"] == "previous_height_unavailable"
    assert connection.execute("SELECT height, hash FROM pending").fetchone() == (100, A)
