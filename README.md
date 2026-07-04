# bruin ≥ v0.11.592 loads wrong timestamps into DuckDB tables over 25,000 rows

## What I did

I have a pipeline with one Python asset. It returns a DataFrame where each
row's timestamp is 2026-01-01 plus `id` hours:

```python
def materialize() -> pd.DataFrame:
    rows = []
    for i in range(30_000):
        rows.append({"id": i, "timestamp": datetime(2026, 1, 1) + timedelta(hours=i)})
    return pd.DataFrame(rows)
```

So the DataFrame looks like:

```
id      timestamp
0       2026-01-01 00:00
1       2026-01-01 01:00
...
24999   2028-11-07 15:00
25000   2028-11-07 16:00
```

The asset declares its columns and has `enforce_schema: true`
(full version: [pipeline/assets/rows.py](pipeline/assets/rows.py)).

## What I expected

The DuckDB table contains the same rows as the DataFrame.

## What I got (v0.11.664)

The first 25,000 rows are correct. From row 25,000 on, each row has the
timestamp of the row 25,000 positions earlier. All other columns are correct,
and bruin reports the run as successful.

```sql
SELECT id, timestamp FROM raw.rows WHERE id IN (24999, 25000, 25001, 25002);
```

```
id      timestamp                 should be
24999   2028-11-07 15:00          2028-11-07 15:00
25000   2026-01-01 00:00          2028-11-07 16:00   <- row 0's timestamp
25001   2026-01-01 01:00          2028-11-07 17:00   <- row 1's timestamp
25002   2026-01-01 02:00          2028-11-07 18:00   <- row 2's timestamp
```

## Experiments

| bruin | rows | result |
|---|---|---|
| v0.11.664 (latest) | 25,000 | correct |
| v0.11.664 (latest) | 25,001 | broken — row 25,000 has row 0's timestamp |
| v0.11.592 | 30,000 | broken — first bad release |
| v0.11.587 | 25,001 | correct — last good release |

Releases 588–591 were never published, so the regression landed between 587
and 592. Removing `enforce_schema: true` makes the same asset load correctly
on every version, so that flag is required to trigger it. Also checked: same
result with `merge` instead of `create+replace`, with or without NULLs in the
timestamp column, on macOS arm64 and Linux x86_64. Same machine throughout:
python 3.11, pandas 3.0.2, duckdb 1.5.2.

## Reproduce

Needs `curl` and [`uv`](https://astral.sh/uv):

```
./compare.sh
```

downloads v0.11.587 and v0.11.664, runs the pipeline with both, and checks
the table:

```
=== bruin v0.11.587 ===
OK: all 30000 rows kept their own timestamp

=== bruin v0.11.664 ===
CORRUPTED: 5000 of 30000 rows were loaded with another row's timestamp
```

`./run.sh /path/to/bruin` tests any other binary.

## How I found this

A production pipeline (unofficialeskom.com) loads ~1M rows of scraped
hourly electricity data. On a server with the latest bruin, 97% of the rows
got wrong timestamps — dashboards plotted measured generation years into the
future. The same code and data on a machine with v0.11.574 loaded correctly.
