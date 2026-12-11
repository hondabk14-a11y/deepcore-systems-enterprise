"""Explain the latest saved BKILLINGS Bitcoin Witness observation."""
import argparse
import json
import re
import sqlite3
import sys
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


def height(value):
    if type(value) is not int or value < 0:
        raise ValueError("invalid height or timestamp")
    return value


def digest(value):
    if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value):
        raise ValueError("invalid block hash")
    return value


def comparison(h, saved, seen, verdict):
    changed = digest(saved) != digest(seen)
    expected = "changed" if changed else "confirmed"
    if verdict != expected:
        raise ValueError("stored verdict conflicts with its hashes")
    result = "a different hash" if changed else "the same hash"
    return (f"Height {height(h)} returned {result}.",
            f"Saved {saved}\n  Observed {seen}", changed)


def investigate(path):
    with closing(sqlite3.connect(path.expanduser().resolve().as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute("SELECT id, height, hash, report FROM observations ORDER BY id DESC LIMIT 2").fetchall()
    if not rows:
        return "No saved observations. Run the witness once to establish a baseline."
    row_id, h, tip, raw = rows[0]
    report = json.loads(raw)
    if height(report["height"]) != h or digest(report["tip"]) != tip:
        raise ValueError("row and report disagree on the tip")
    timestamp = height(report["observed_at_unix"])
    utc = datetime.fromtimestamp(timestamp, timezone.utc).isoformat()
    facts = [f"Observation #{row_id} at {utc}", f"Tip at height {h}: {tip}"]
    unknown = ["Current node status requires a fresh observation."]
    if type(report["syncing"]) is not bool:
        raise ValueError("invalid initial-sync flag")
    facts.append(f"Initial block download: {report['syncing']}")
    verdict = report["verdict"]
    changed = False
    if verdict == "first_observation":
        summary = ["A baseline was recorded."]
    else:
        old = height(report["previous_height"])
        saved = digest(report["previous_hash"])
        if verdict == "previous_height_unavailable" and h < old:
            summary = [f"The tip was below checkpoint {old}. Its hash could not be checked."]
            facts.append(f"Saved checkpoint {old}: {saved}")
        elif verdict in ("previous_claim_confirmed", "previous_claim_changed") and h >= old:
            message, evidence, changed = comparison(old, saved, report["hash_at_previous_height"],
                                                    verdict.removeprefix("previous_claim_"))
            summary = [message]
            facts.append(evidence)
        else:
            raise ValueError("unsupported or inconsistent verdict")
    if "checkpoint_recheck" in report:
        check = report["checkpoint_recheck"]
        message, evidence, recheck_changed = comparison(check["height"], check["saved_hash"],
                                                       check["observed_hash"], check["verdict"])
        summary.append("Delayed checkpoint recheck: " + message)
        facts.append(evidence)
        changed = changed or recheck_changed
    if len(rows) == 2:
        previous_id, previous_height, previous_tip, previous_raw = rows[1]
        if (report.get("previous_height"), report.get("previous_hash")) != (previous_height, previous_tip):
            raise ValueError("checkpoint differs from preceding row")
        elapsed = timestamp - height(json.loads(previous_raw)["observed_at_unix"])
        facts.append(f"Preceding observation: #{previous_id}")
        if elapsed >= 0:
            facts.append(f"Time between saved observations: {elapsed} seconds.")
            unknown.append("Events between samples and the reason for the interval are unknown.")
        else:
            unknown.append("Device time moved backward. Elapsed time is unreliable.")
    if changed:
        unknown.append("The cause and fork depth require additional node identity and ancestry evidence.")
    return "\n\n".join(["What changed?\n" + "\n".join(summary),
                        "What supports it?\n" + "\n".join(facts),
                        "What is still unknown?\n" + "\n".join(unknown)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path.home() / ".bkillings" / "witness.sqlite3")
    args = parser.parse_args()
    try:
        print(investigate(args.db))
    except (sqlite3.Error, ValueError, KeyError, TypeError, OSError, OverflowError) as error:
        print(f"Report unavailable: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
