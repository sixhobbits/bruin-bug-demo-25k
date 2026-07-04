#!/usr/bin/env python3
"""Check whether raw.rows survived the load intact.

Every row was created with epoch(timestamp) == expected_epoch. Any row
violating that means the loader reassigned timestamps across rows.
"""
import sys

import duckdb

con = duckdb.connect("repro.duckdb", read_only=True)
total = con.execute("SELECT COUNT(*) FROM raw.rows").fetchone()[0]
scrambled = con.execute("""
    SELECT COUNT(*) FROM raw.rows
    WHERE timestamp IS NULL OR epoch(timestamp) != expected_epoch
""").fetchone()[0]
print(f"rows: {total}, scrambled: {scrambled}")
if scrambled:
    print("\nsample of scrambled rows (id, epoch loaded, epoch the row was created with):")
    for r in con.execute("""
        SELECT id, epoch(timestamp), expected_epoch
        FROM raw.rows
        WHERE timestamp IS NULL OR epoch(timestamp) != expected_epoch
        ORDER BY id LIMIT 5
    """).fetchall():
        print(" ", r)
    sys.exit(1)
print("table is intact")
