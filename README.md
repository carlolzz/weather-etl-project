# Weather ETL Project

A daily pipeline that tracks how Italian cities are warming, using data from 2015 to 2026.
1M+ hourly records from Open-Meteo's API, cleaned through bronze/silver/gold architecture.
It aims to answer the following question:

- *Which italian cities are warming fastest, and how have summer heat patterns changed since from 2015 to 2025?*

Tools: Python, DuckDB, Polars, Postgres, PySpark, Airflow, Docker

| Word | Meaning | In my project |
| ---- | ------- | ------------- |
| Bronze | Raw data sent by the API. | `data/bronze` |
| Silver | Cleaned data: right types, no duplicates, tidy column names | `data/silver` |
| Gold | Summarized data, ready to be queried | Postgres table |
| Idempotent | Running twice something is the same as running it once | Upsert on primary keys |
| Watermark | A saved timestamp: "I have data up to here" | `data/_watermark.json_` |

## Problem

Climate questions need years of hourly data across many locations, refreshed daily and occasionally revised.

```mermaid
flowchart LR
  A[Open-Meteo API] --> B[(Bronze<br/>raw parquet)]
  B --> C{quality}
  C --> D[(Silver<br/>typed, deduped)]
  D --> E[(Gold<br/>aggregates)]
  E --> F[(Postgres)]
  F --> G[SQL analytics]
```

 Since weather archives get revised, the same hour can arrive twice with different values, therefore I keep the most recently ingested version. The watermark serves as a useful timestamp that always keeps track of the date regarding the most recent complete version of the data.

The analytical queries in `sql/analytical` answer the following **questions**:

1. What is the average summer temperature per year, per city?
2. Which 5 cities warmed the most?
3. What is the number of days each city had days with a temperature above 30° and 35°, from 2015 to 2025?
4. What is the temperature gap over the years between the northern and southern part of Italy?

**Answers**:

1. Mean trend +1.19 C/decade (sd 0.56, median +1.07), fastest Bari +2.08, slowest Bologna +0.27, 20/20 cities warming.
2. Bari, Catanzaro, Potenza, Torino, Roma
3. +546.6 city-days/decade >35C: +211.1/decade; worst year 2026 with 347 city-days over 35C
4. Gap trend +0.51 C/decade, north warming +1.56 C/decade vs south +2.07

![Warming Trend](docs/warming.png)


## Quickstart

(the exact commands, tested from a fresh clone)

Requires Docker Desktop, [uv](https://docs.astral.sh/uv/), and ~4 GB of RAM free for Airflow.

```bash
git clone https://github.com/<user>/weather-etl-project.git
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

Open http://localhost:8080 (login `airflow` / `airflow`), unpause `weather_pipeline`,
and trigger it. The DAG is `extract -> transform -> quality -> load`, scheduled
`0 6 * * *`, `catchup=False`, `max_active_runs=1`, 3 retries. Tasks pass row counts
and paths through XCom, never the data itself.

```bash
docker compose down          # stop
docker compose down -v       # stop and delete the databases
```


## Tooling note

Built with AI-assisted development (Claude Code). Architecture, evaluation design, and all technical decisions are my own.


