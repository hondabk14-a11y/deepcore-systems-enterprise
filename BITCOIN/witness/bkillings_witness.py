"""BKILLINGS Bitcoin Witness. Run once per observation or use --watch 300."""
import argparse
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

STATE = Path.home() / ".bkillings" / "witness.sqlite3"


def rpc(datadir, method, *args):
    result = subprocess.run(
        ["bitcoin-cli", f"-datadir={datadir}", "-chain=main", "-rpcconnect=127.0.0.1", method, *map(str, args)],
        capture_output=True, text=True, timeout=20, check=False)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "Bitcoin Core RPC failed")
    return result.stdout.strip()


def block_hash(value):
    if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value):
        raise ValueError("Invalid block hash from Bitcoin Core")
    return value


def observe(db, query):
    db.execute("BEGIN IMMEDIATE")
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS pending (height INTEGER, hash TEXT, PRIMARY KEY(height, hash))")
        prior = db.execute("SELECT height, hash FROM observations ORDER BY id DESC LIMIT 1").fetchone()
        info = json.loads(query("getblockchaininfo"))
        if info["chain"] != "main":
            raise ValueError("Expected Bitcoin mainnet")
        height, tip = info["blocks"], block_hash(info["bestblockhash"])
        if type(height) is not int or height < 0:
            raise ValueError("Invalid tip height")
        report = {"height": height, "tip": tip, "syncing": info["initialblockdownload"]}
        verdict = "first_observation"
        if prior:
            old_height, old_hash = prior
            report.update(previous_height=old_height, previous_hash=old_hash)
            if height < old_height:
                db.execute("INSERT OR IGNORE INTO pending VALUES (?, ?)", prior)
                verdict = "previous_height_unavailable"
            else:
                current = block_hash(query("getblockhash", old_height))
                report["hash_at_previous_height"] = current
                verdict = "previous_claim_confirmed" if old_hash == current else "previous_claim_changed"
        pending = db.execute(
            "SELECT height, hash FROM pending WHERE height <= ? ORDER BY height, hash LIMIT 1",
            (height,)).fetchone()
        if pending:
            saved_height, saved_hash = pending
            if prior and saved_height == prior[0]:
                seen = report["hash_at_previous_height"]
            else:
                seen = block_hash(query("getblockhash", saved_height))
            report["checkpoint_recheck"] = {
                "height": saved_height, "saved_hash": saved_hash, "observed_hash": seen,
                "verdict": "confirmed" if seen == saved_hash else "changed"}
            db.execute("DELETE FROM pending WHERE height = ? AND hash = ?", pending)
        if block_hash(query("getbestblockhash")) != tip:
            raise RuntimeError("Tip moved during observation. Retry for a consistent reading.")
        report["verdict"] = verdict
        report["observed_at_unix"] = int(time.time())
        db.execute("INSERT INTO observations(height, hash, report) VALUES(?,?,?)",
                   (height, tip, json.dumps(report, sort_keys=True)))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--datadir", type=Path, default=Path.home() / "bkillings-mainnet",
                        help="Bitcoin Core mainnet data directory")
    parser.add_argument("--watch", type=int, metavar="SECONDS")
    parser.add_argument("--history", action="store_true", help="show the latest ten reports")
    args = parser.parse_args()
    if args.watch is not None and args.watch < 10:
        parser.error("--watch requires at least 10 seconds")
    os.umask(0o077)
    STATE.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(STATE, timeout=30) as db:
        db.execute("CREATE TABLE IF NOT EXISTS observations "
                   "(id INTEGER PRIMARY KEY, height INTEGER, hash TEXT, report TEXT)")
        if args.history:
            for row in db.execute("SELECT report FROM observations ORDER BY id DESC LIMIT 10"):
                print(row[0])
            return 0
        while True:
            try:
                print(json.dumps(observe(db, lambda method, *a: rpc(args.datadir.expanduser(), method, *a))), flush=True)
            except (RuntimeError, ValueError, OSError, KeyError, subprocess.TimeoutExpired) as exc:
                print(f"Observation unavailable: {exc}", file=sys.stderr, flush=True)
                if not args.watch:
                    return 1
            if not args.watch:
                return 0
            time.sleep(args.watch)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
