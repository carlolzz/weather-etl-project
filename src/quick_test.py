
import duckdb


def first_test():
    duckdb.sql("SELECT city, count(*) FROM 'data/bronze/**/*.parquet' GROUP BY city").show()


def test_gold():

    with duckdb.connect("data/silver/warehouse.duckdb", read_only=True) as con:

        con.sql("""
        SELECT city, yr, round(avg_summer_temp, 2) AS avg_temp,
            days_over_35, summer_days, is_complete
        FROM gold_summer
        WHERE city = 'Milano'
        ORDER BY yr
        """).show()

        con.sql("SELECT count(*) FROM silver_raw UNION ALL SELECT count(*) FROM silver").show()


if __name__ == "__main__":
    test_gold()