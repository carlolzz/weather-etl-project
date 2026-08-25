## Weather ETL Project

A pipeline that pulls weather data from open-meteo API, cleans it, stores it, and answers the following question: 
 - *Which italian cities are warming fastest, and how have summer heat patterns changed since from 2015 to 2025?*

Tools: Python, DuckDB, Polars, Postgres, PySpark, Airflow, Docker

| Word | Meaning | In my project |
| ---- | ------- | ------------- |
| Bronze | Raw data sent by the API. | `data/bronze` |
| Silver | Cleaned data: right types, no duplicates, tidy column names | `data/silver` |
| Gold   | Summarized data, ready to be queried | Postgres table |
| Idempotent | Running twice something is the same as running it once | Upsert on primary keys |
| Watermark | A saved timestamp: "I have data up to here" | `data/_watermark.json_` |

The weather data is extracted from the API, and is first saved in Bronze tables. This same data is then cleaned and saved to a new table called Silver. Then, new summarized data which is ready to be queries and transformed into Postgres table is saved into Gold tables. Since weather archives get revised, the same hour can arrive twice with different values, therefore I keep the most recently ingested version. The watermark serves as a useful timestamp that always keeps track of the date regarding the most recent complete version of the data.

The analytical queries in `sql/analytical` answer the following questions:
 1. What is the average summer temperature per year, per city?
 2. Which 5 cities warmed the most?
 3. What is the number of days each city had days with a temperature above 30° and 35°, from 2015 to 2025?
 4. What is the temperature gap over the years between the northern and southern part of Italy

And the answers are as follows:
 1. The average summer temperature for each city, for each year, seems to hover around 24°.
 2. The 5 cities that warmed the most were: Bari, Catanzaro, Potenza, Torino, Roma 
 3. The cities that had the most days above 30° were Rome (882 days), Florence (773 days), Bologna (710 days), Cagliari (686 days), Catanzaro (674 days); for 35°, it's basically the same: Rome (245 days), Florence (198 days), Bologna (124 days), Bari (117 days), Catanzaro (106 days)
 4. The gap doesn't seem linear and oscillates between 1.4 and -0.8.
