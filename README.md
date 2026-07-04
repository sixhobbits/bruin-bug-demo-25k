# bruin ≥ v0.11.592 loads wrong timestamps into DuckDB

A Python asset returns a DataFrame. bruin loads it into DuckDB in 25,000-row
chunks. From row 25,000 on, each row gets the timestamp of the row 25,000
positions earlier. Every other column is correct. The run reports success.

Triggers when all three hold:

- `parameters: enforce_schema: true`
- a column declared `TIMESTAMP`
- more than 25,000 rows

## The asset

One asset, self-checking rows. `timestamp` is 2026-01-01 + `id` hours.
`expected_epoch` is the same instant as a unix epoch:

```python
BASE = datetime(2026, 1, 1)

def materialize() -> pd.DataFrame:
    rows = []
    for i in range(30_000):
        ts = BASE + timedelta(hours=i)
        rows.append({"id": i, "timestamp": ts,
                     "expected_epoch": ts.replace(tzinfo=timezone.utc).timestamp()})
    return pd.DataFrame(rows)
```

A correct load satisfies `epoch(timestamp) == expected_epoch` on every row.
`verify.py` counts violations.

## Expected vs got (bruin v0.11.663)

| id | asset wrote | table contains | |
|---|---|---|---|
| 0 | 2026-01-01 00:00 | 2026-01-01 00:00 | ok |
| 24,999 | 2028-11-07 15:00 | 2028-11-07 15:00 | ok |
| 25,000 | 2028-11-07 16:00 | 2026-01-01 00:00 | row 0's timestamp |
| 25,001 | 2028-11-07 17:00 | 2026-01-01 01:00 | row 1's timestamp |
| 25,002 | 2028-11-07 18:00 | 2026-01-01 02:00 | row 2's timestamp |

5,000 of 30,000 rows wrong — everything past the first chunk.

## Run it

Needs `curl` and [`uv`](https://astral.sh/uv):

```
./compare.sh          # downloads good + bad bruin, runs both, prints verdicts
./run.sh <bruin>      # test any binary
```

```
=== bruin v0.11.587 ===
OK: all 30000 rows kept their own timestamp

=== bruin v0.11.663 ===
CORRUPTED: 5000 of 30000 rows were loaded with another row's timestamp
```

## Experiments

Versions (same machine, python 3.11, pandas 3.0.2, duckdb 1.5.2):

| bruin | result |
|---|---|
| v0.11.587 | ok — last good release |
| v0.11.592 | corrupted — first broken release (588–591 unpublished) |
| v0.11.663 | corrupted |

Row count (v0.11.663):

| rows | corrupted rows |
|---|---|
| 25,000 | 0 |
| 25,001 | 1 — row 25,000 gets row 0's timestamp |
| 30,000 | 5,000 |

`enforce_schema` (v0.11.663, 30,000 rows):

| enforce_schema | corrupted rows |
|---|---|
| true | 5,000 |
| absent | 0 |

Also checked: NULLs mixed into the column make no difference; happens with
both `create+replace` and `merge`; reproduces on macOS arm64 and Linux
x86_64.

## How we hit it

Production pipeline (unofficialeskom.com), ~1M rows of scraped hourly
generation data. 97% of timestamps landed wrong, up to years off. Same code
and data under v0.11.574: correct.
