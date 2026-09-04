# Weather ETL Project

A daily pipeline that tracks how Italian cities are warming, using data from 2015 to 2026 (Jan–Aug, partial).
2M+ hourly records from Open-Meteo's API, cleaned through bronze/silver/gold architecture.
It aims to answer the following question:

- *Which Italian cities are warming fastest, and how have summer heat patterns changed from 2015 to 2026?*

Tools: Python, DuckDB, Polars, Postgres, PySpark, Airflow, Docker

| Word | Meaning | In my project |
| ---- | ------- | ------------- |
| Bronze | Raw data sent by the API. | `data/bronze` |
| Silver | Cleaned data: right types, no duplicates, tidy column names | `data/silver` |
| Gold | Summarized data, ready to be queried | Postgres table |
| Idempotent | Running twice something is the same as running it once | Upsert on primary keys |
| Watermark | A saved timestamp: "I have data up to here" | `data/_watermark.json` |

## Problem

Climate questions need years of hourly data across many locations, refreshed daily and occasionally revised.

```mermaid
flowchart LR
  A[Open-Meteo API] --> B[(Bronze<br/>raw parquet)]
  B --> D[(Silver<br/>typed, deduped)]
  D --> C{quality}
  C --> E[(Gold<br/>aggregates)]
  E --> F[(Postgres)]
  F --> G[SQL analytics]
```

 Since weather archives get revised, the same hour can arrive twice with different values, therefore I keep the most recently ingested version. The watermark serves as a useful timestamp that always keeps track of the date regarding the most recent complete version of the data.

The analytical queries in `sql/analytics` answer the following **questions**:

1. What is the average summer temperature per year, per city?
2. Which 5 cities warmed the most?
3. What is the number of days each city had days with a temperature above 30° and 35°, from 2015 to 2026?
4. What is the temperature gap over the years between the northern and southern part of Italy?

**Answers**:

1. Mean trend +1.19 C/decade (sd 0.56, median +1.07), fastest Bari +2.08, slowest Bologna +0.27, 20/20 cities warming.
2. Bari, Catanzaro, Potenza, Torino, Roma
3. Days above 30 °C: +546.6 city-days/decade. Days above 35 °C: +211.1/decade. Worst year 2026 (Jan–Aug, partial) with 347 city-days above 35 °C.
4. Gap trend +0.51 C/decade, north warming +1.56 C/decade vs south +2.07

## Warming Trend Graph

![Warming Trend](docs/warming.png)

## DAGs

![Success DAG](docs/dags-graph.png)
*A successful DAG graph, showing all 4 stages of the pipeline working correctly. `extract → transform → quality → load`, scheduled `0 6 * * *`, `catchup=False`, `max_active_runs=1`, 3 retries with exponential backoff. Tasks pass paths and row
counts through XCom, never the data itself.*

![Failed DAG](docs/dag-retry.jpg)
*I broke a task deliberately to watch the retry policy work: the task failed, backed off, and succeeded on retry. The watermark did not advance in between, so nothing was lost or double-counted.*

## Spark vs DuckDB comparison

### Environment

| | |
| --- | --- |
| CPU | AMD Ryzen 7 7730U (8 cores / 16 threads) |
| Host RAM | 13.8 GB |
| Host OS | Windows 11 |
| Container | `benchmark/Dockerfile` — python:3.12-slim-bookworm + OpenJDK 17 JRE |
| Docker Desktop allocation | 16 CPUs, 6.7 GB RAM |
| Versions | PySpark 3.5.3, DuckDB (see `uv.lock`) |

### Method

- **Same input:** both engines read `data/bronze/*/*.parquet` — 2,054,880 hourly rows.
- **Same output:** dedupe on `(city, time)` keeping the newest `ingestion_date`, then
  aggregate to daily. Both end on a materialised `count()`; neither writes to disk, so
  this measures compute, not SSD throughput.
- **Same container.** Both engines run inside `weather-bench` from one `docker run`.
  Comparing DuckDB on Windows against Spark in Linux would have been a comparison of
  operating systems, not engines.
- **One warm-up run discarded** (OS page cache), then 3 timed runs, **median** reported.
  Median rather than mean: the second Spark run took 9.51 s against 7.66 and 7.34, and
  one noisy run should not set the headline number.
- **SparkSession creation is excluded** from the timings and reported separately at 6.1 s.
  Excluding it is the charitable choice for Spark; stating it is the honest one.
- `src/benchmark.py` **asserts the two row counts match** before reporting. If they
  diverge the benchmark raises instead of printing a number — otherwise it would be
  timing two queries that computed different things.

### Benchmark comparison

**Rows in**:  2,054,880
**Rows out**: 85,140 (both engines agree)
**SparkSession startup**: 6.1 s (excluded from timings)

| Engine           | Median of 3 | Runs (s)         |
|------------------|------------:|------------------|
| DuckDB           |     1.37 s  | 1.42, 1.15, 1.37 |
| PySpark local[*] |     7.66 s  | 7.66, 9.51, 7.34 |

### What this does and doesn't show

DuckDB was **5.6× faster** on 2M rows on a single machine. That is the expected result
and not a criticism of Spark. Spark pays for a JVM, a query planner, a task scheduler
and a shuffle stage that writes to disk; at this size there is nothing to amortise
those costs against. DuckDB runs in-process and vectorised, with no serialisation
boundary to cross.

**This is a small-data benchmark. It is not a claim that Spark is slow.** Spark earns
its overhead when the data no longer fits in one machine's memory, when a long job
needs fault tolerance mid-run, or when the cluster and the data are already there.
Roughly: past the RAM limit of a single node.

Spark was also *tuned* before measuring — `spark.sql.shuffle.partitions` is set to 8
rather than the default 200, which would have produced 200 near-empty tasks on this
data and inflated the gap. The 5.6× is the honest number, not the flattering one.

## Quickstart

(the exact commands, tested from a fresh clone)

Requires Docker Desktop, [uv](https://docs.astral.sh/uv/), and ~4 GB of RAM free for Airflow.

```bash
git clone https://github.com/carlolzz/weather-etl-project.git
cd weather-etl-project
uv sync                       # Python 3.12 venv + locked dependencies
```

### Option A — run the pipeline directly (fastest way to see it work)

```bash
docker compose up -d                     # Postgres on localhost:5432 (user/pass/db: etl/etl/weather)
uv run python -m src.pipeline            # extract -> transform -> quality -> load
uv run python -m src.chart               # writes docs/warming.png
```

The first run has no watermark, so it backfills from 2015-01-01 for all 20 cities (~1M hourly rows, roughly 10 minutes on a home connection). Every later run reads `data/_watermark.json` and fetches only the new days, plus a 3-day overlap to pick up upstream revisions. Running it twice produces the same table, since the load is an upsert on `(city, day)`.

Results land in Postgres and in `docs/results.md`:

```bash
docker compose exec postgres psql -U etl -d weather -c "SELECT count(*) FROM daily_weather;"
```

### Option B — run it on the Airflow schedule

Stop Option A first (`docker compose down`) — both bind port 5432.

```bash
cp airflow/.env.example airflow/.env     # AIRFLOW_UID + a local Fernet key
cd airflow
docker compose up -d                     # builds the image, ~3 minutes the first time
```

Open <http://localhost:8080> (login `airflow` / `airflow`), unpause `weather_pipeline`,
and trigger it. The DAG is `extract -> transform -> quality -> load`, scheduled
`0 6 * * *`, `catchup=False`, `max_active_runs=1`, 3 retries. Tasks pass row counts
and paths through XCom, never the data itself.

```bash
docker compose down          # stop
docker compose down -v       # stop and delete the databases
```


## Tooling note

Built with AI-assisted development (Claude Code). Architecture, evaluation design, and all technical decisions are my own.


