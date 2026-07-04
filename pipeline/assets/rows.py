""" @bruin
name: raw.rows
connection: repro_db
materialization:
    type: table
    strategy: create+replace

parameters:
    enforce_schema: true

columns:
    - name: id
      type: BIGINT
    - name: timestamp
      type: TIMESTAMP
    - name: expected_epoch
      type: DOUBLE
@bruin """

from datetime import datetime, timedelta, timezone

import pandas as pd

# Self-checking rows: each row's `timestamp` is BASE + id hours, and
# `expected_epoch` is that same instant as a UTC unix epoch. If the loader
# keeps rows intact, epoch(timestamp) == expected_epoch holds for every row.
#
# The loader processes the frame in 25,000-row chunks; the bug needs at least
# two chunks. Chunk 1 loads intact — from row 25,000 on, every row receives
# the timestamp of the row 25,000 positions earlier.

BASE = datetime(2026, 1, 1)
N = 30_000


def materialize() -> pd.DataFrame:
    rows = []
    for i in range(N):
        ts = BASE + timedelta(hours=i)
        epoch = ts.replace(tzinfo=timezone.utc).timestamp()
        rows.append({"id": i, "timestamp": ts, "expected_epoch": epoch})
    return pd.DataFrame(rows, columns=["id", "timestamp", "expected_epoch"])
