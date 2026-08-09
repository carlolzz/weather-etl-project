
import duckdb


def first_test():
    duckdb.sql("SELECT city, count(*) FROM 'data/bronze/**/*.parquet' GROUP BY city").show()


first_test()