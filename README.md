# bruin DuckDB loader scrambles TIMESTAMP columns across rows (v0.11.592+)

Minimal reproduction of a silent data-corruption regression in bruin's
Python-asset → DuckDB load path.

## The bug

When a Python asset with `parameters: enforce_schema: true` and a declared
`TIMESTAMP` column returns a DataFrame of more than 25,000 rows, every row
from 25,000 onward is loaded with the timestamp of the row 25,000 positions
earlier — the loader processes the frame in 25,000-row chunks and misaligns
the timestamp column by one chunk. All other columns stay correct, so real
values are silently stamped with wrong times (in our production case, months
to years off). The run reports success.

Not required to trigger: NULLs in the column, mixed dtypes, any particular
strategy (seen with `create+replace` and `merge`). Required: `enforce_schema:
true`, a TIMESTAMP column, > 25,000 rows.

## Versions tested (macOS arm64, python 3.11, pandas 3.0.2, duckdb 1.5.2)

| bruin | result |
|---|---|
| v0.11.574 | intact |
| v0.11.585 | intact |
| v0.11.587 | intact — last good release |
| v0.11.592 | scrambled — first broken release (588–591 were never published) |
| v0.11.593 | scrambled |
| v0.11.600 | scrambled |
| v0.11.620 | scrambled |
| v0.11.663 | scrambled |

## Run it

```bash
./run.sh /path/to/bruin
```

The single asset (`pipeline/assets/rows.py`) emits 30,000 self-checking rows:
`timestamp` = 2026-01-01 + id hours, `expected_epoch` = the same instant as a
unix epoch. `verify.py` counts rows where `epoch(timestamp) !=
expected_epoch`.

Good version:

```
rows: 30000, scrambled: 0
table is intact
```

v0.11.592+:

```
rows: 30000, scrambled: 5000
sample of scrambled rows (id, epoch loaded, epoch the row was created with):
  (25000, 1767225600.0, 1857225600.0)   <- row 25000 got row 0's timestamp
  (25001, 1767229200.0, 1857229200.0)   <- row 25001 got row 1's, etc.
```

## Real-world impact

Found on unofficialeskom.com's data pipeline (2026-07-03): a server freshly
installed with the latest bruin loaded scraped hourly generation data with
timestamps shifted up to years, so dashboards plotted "actuals" into 2027.
Same code and data on a machine with bruin v0.11.574 loaded correctly.
