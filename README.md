# bruin ≥ v0.11.592: DuckDB loader silently gives rows other rows' timestamps

A Python asset with `enforce_schema: true`, a declared `TIMESTAMP` column, and
more than 25,000 rows loads corrupted into DuckDB: the loader processes the
frame in 25,000-row chunks and misaligns the timestamp column by one chunk, so
every row past 25,000 receives the timestamp of the row 25,000 positions
earlier. All other columns stay correct and the run reports success — real
values get silently stamped with the wrong time.

## Verify in one command

Needs `curl` and [`uv`](https://astral.sh/uv). Downloads the last-good and a
current bruin release, runs the same one-asset pipeline with each:

```
$ ./compare.sh

=== bruin v0.11.587 ===
OK: all 30000 rows kept their own timestamp

=== bruin v0.11.663 ===
CORRUPTED: 5000 of 30000 rows were loaded with another row's timestamp

 row id  timestamp the asset wrote   timestamp in the table
  25000  2028-11-07 16:00            2026-01-01 00:00   <- row 25000 got row 0's timestamp
  25001  2028-11-07 17:00            2026-01-01 01:00   <- row 25001 got row 1's timestamp
  ...
```

To test any other version: `./run.sh /path/to/bruin`.

## How the repro works

The whole pipeline is one asset, [`pipeline/assets/rows.py`](pipeline/assets/rows.py):
it emits rows where `timestamp` = 2026-01-01 + id hours and `expected_epoch` =
that same instant as a unix epoch. So a correctly loaded row always satisfies
`epoch(timestamp) == expected_epoch`, and [`verify.py`](verify.py) is a single
SQL count of rows violating it.

## Boundary and trigger conditions

- 25,000 rows: loads intact. 25,001 rows: exactly one corrupted row (row
  25,000 gets row 0's timestamp). Tested at the boundary.
- `enforce_schema: true` is required — without it, the same asset loads
  correctly on all versions tested.
- NULLs / mixed dtypes in the column are NOT required; a clean all-datetime
  column corrupts identically.
- Seen with both `create+replace` and `merge` strategies.

## Versions tested (same machine: python 3.11, pandas 3.0.2, duckdb 1.5.2)

| bruin | result |
|---|---|
| v0.11.574 | ok |
| v0.11.585 | ok |
| v0.11.587 | ok — last good release |
| v0.11.592 | corrupted — first broken release (588–591 were never published) |
| v0.11.593 / 600 / 620 / 663 | corrupted |

Reproduced on macOS arm64; first observed in production on Linux x86_64
(Ubuntu 20.04), so it is not platform-specific.

## Real-world impact

Found via unofficialeskom.com's pipeline (2026-07-03): a server with a fresh
(latest) bruin install loaded ~1M rows of scraped hourly generation data with
97% of timestamps wrong — dashboards plotted "actuals" years into the future.
The identical code, data, and Python environment under bruin v0.11.574 loads
correctly.
