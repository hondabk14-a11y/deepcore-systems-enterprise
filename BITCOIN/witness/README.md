# BKILLINGS Bitcoin Witness for Termux

This directory contains a read-only Bitcoin Core witness intended for a local
Termux deployment. It records Bitcoin mainnet tip observations and rechecks
previously recorded heights after later observations or restarts.

## Security boundary

The witness:

- calls `bitcoin-cli` against `127.0.0.1`;
- requires Bitcoin mainnet;
- reads block height and block hashes;
- stores observations in a local SQLite database;
- does not load wallet keys;
- does not create or broadcast transactions;
- does not mine blocks;
- does not authorize DeepCore ledger state;
- does not claim DC-PROD-2.0 or production certification.

Do not commit Bitcoin RPC cookies, wallet files, private keys, node IP
inventories, SQLite runtime state, or raw Termux backups.

## Termux installation

From the repository root:

```bash
pkg update
pkg install python bitcoin -y
mkdir -p ~/.bkillings
chmod 700 ~/.bkillings
```

The default Bitcoin Core data directory expected by the witness is:

```text
~/bkillings-mainnet
```

Run one observation:

```bash
python BITCOIN/witness/bkillings_witness.py \
  --datadir ~/bkillings-mainnet
```

Run continuously every five minutes:

```bash
python BITCOIN/witness/bkillings_witness.py \
  --datadir ~/bkillings-mainnet \
  --watch 300
```

View recent stored reports:

```bash
python BITCOIN/witness/bkillings_witness.py --history
```

Explain the latest saved observation:

```bash
python BITCOIN/witness/bkillings_investigate.py
```

## Preflight

Before treating an observation as useful evidence, verify Bitcoin Core itself:

```bash
bitcoin-cli -datadir=$HOME/bkillings-mainnet -chain=main getblockchaininfo
bitcoin-cli -datadir=$HOME/bkillings-mainnet -chain=main getnetworkinfo
bitcoin-cli -datadir=$HOME/bkillings-mainnet -chain=main getconnectioncount
```

A fully synchronized witness run should eventually show
`initialblockdownload=false`. The witness intentionally records the sync flag
rather than pretending a partially synchronized node is current.

## Tests

Run the focused tests from the repository root:

```bash
python -m pytest -q tests/test_bitcoin_witness.py
```

These tests use simulated Bitcoin Core responses. They do not establish live
mainnet operation.

## Evidence status

The original Termux milestone used simulated responses to test restart recovery,
matching and changed historical hashes, behind-node handling, moving-tip
rejection, and persistent history. Live phone evidence must still be captured
against an exact source revision before the implementation can be promoted as a
verified BKILLINGS integration.

A future hardening stage should add canonical record hashing, signed observation
records, node/version metadata, chainwork and ancestry evidence, explicit
restart-test bundles, and independent verification.
