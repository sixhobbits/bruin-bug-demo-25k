#!/usr/bin/env python3
"""Check whether raw.rows survived the load intact.

The asset wrote each row so that epoch(timestamp) == expected_epoch. Any row
violating that means the loader gave the row a different row's timestamp.
"""
import sys
from datetime import datetime, timezone

import duckdb

con = duckdb.connect("repro.duckdb", read_only=True)
total = con.execute("SELECT COUNT(*) FROM raw.rows").fetchone()[0]
bad = con.execute("""
    SELECT COUNT(*) FROM raw.rows
    WHERE timestamp IS NULL OR epoch(timestamp) != expected_epoch
""").fetchone()[0]

if not bad:
    print(f"OK: all {total} rows kept their own timestamp")
    sys.exit(0)

print(f"CORRUPTED: {bad} of {total} rows were loaded with another row's timestamp\n")
print(f"{'row id':>7}  {'timestamp the asset wrote':<26}  {'timestamp in the table':<26}")
fmt = lambda e: datetime.fromtimestamp(e, tz=timezone.utc).strftime("%Y-%m-%d %H:%M")
for rid, got, want in con.execute("""
    SELECT id, epoch(timestamp), expected_epoch FROM raw.rows
    WHERE timestamp IS NULL OR epoch(timestamp) != expected_epoch
    ORDER BY id LIMIT 5
""").fetchall():
    print(f"{rid:>7}  {fmt(want):<26}  {fmt(got)}   <- row {rid} got row {rid - 25000}'s timestamp")
sys.exit(1)
