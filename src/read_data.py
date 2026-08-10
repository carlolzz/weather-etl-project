
import duckdb


def first_test():
    duckdb.sql("SELECT city, count(*) FROM 'data/bronze/**/*.parquet' GROUP BY city").show()


if __name__ == "__main__":
    first_test()