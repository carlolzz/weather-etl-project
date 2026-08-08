
import duckdb
duckdb.sql("SELECT city, count(*) FROM 'data/bronze/**/*.parquet' GROUP BY city").show()