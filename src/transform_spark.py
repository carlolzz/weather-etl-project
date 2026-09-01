
from pyspark.sql import SparkSession, functions as F
from pyspark.sql.window import Window


def build_spark():
    return (
        SparkSession.builder
            .master("local[*]")
            .appName("weather-bench")
            .config("spark.sql.shuffle.partitions", "8")
            .config("spark.ui.showConsoleProgress", "false")
            .getOrCreate()
    )


def daily_agg(spark, bronze_glob: str):
    df = spark.read.parquet(bronze_glob)
    # City and time partitioned together, not grouped, ordered by ingestion date
    w = Window.partitionBy("city", "time").orderBy(F.col("ingestion_date").desc())
    # Keeps rows with row number = 1
    deduped = df.withColumn("rn", F.row_number().over(w)).filter("rn = 1")
    daily = (
        deduped 
        .groupBy("city", F.to_date("time").alias("day"))
        .agg(
            F.avg("temperature_2m").alias("mean_temp"),
            F.max("temperature_2m").alias("max_temp"),
            F.min("temperature_2m").alias("min_temp"),
            F.sum("precipitation").alias("precip_mm"),
            F.count("*").alias("hours_observed"),
        )
    )
    return daily.count()


if __name__ == "__main__":
    spark = build_spark()
    print(daily_agg(spark, "data/bronze/*/*.parquet"))