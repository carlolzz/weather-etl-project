## Weather ETL Project

A pipeline that pulls weather data, cleans it, stores it, and answers the following question:

- "Which italian cities are warming fastest, and how have summer heat patterns changed since from 2015 to 2025?

Tools: Python, DuckDB, Polars, Postgres, PySpark, Airflow, Docker

| Word | Meaning | In my project |
| ---- | ------- | ------------- |
| Bronze | Raw data sent by the API. | `data/bronze` |
| Silver | Cleaned data: right types, no duplicates, tidy column names | `data/silver` |
| Gold   | Summarized data, ready to be queried | Postgres table |
| Idempotent | Running twice something is the same as running it once | Upsert on primary keys |
| Watermark | A saved timestamp: "I have data up to here" | `data/_watermark.json_` |

Weather archives get revised, so the same hour can arrive twice with different values. I keep the most recently ingested version.