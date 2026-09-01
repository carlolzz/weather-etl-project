
# Benchmark comparison

**Rows in**:  2,054,880
**Rows out**: 85,140 (both engines agree)
**SparkSession startup**: 6.1 s (excluded from timings)

| Engine           | Median of 3 | Runs (s)         |
|------------------|------------:|------------------|
| DuckDB           |     1.37 s  | 1.42, 1.15, 1.37 |
| PySpark local[*] |     7.66 s  | 7.66, 9.51, 7.34 |