
import polars as pl
from src.write_parquet import to_bronze


def test_to_bronze_writes_readable_parquet(tmp_path):
    raw = {"hourly": {
        "time": ["2026-08-05T00:00", "2026-08-05T01:00"],
        "temperature_2m": [21.3, 20.8],
        "precipitation": [0.0, 0.1],
    }}

    path = to_bronze(raw, "Milan", base_dir=tmp_path)

    assert path.exists()
    df = pl.read_parquet(path)
    assert df.height == 2
    assert {"city", "ingestion_date", "time", "temperature_2m"} <= set(df.columns)
    assert df["city"].unique().to_list() == ["Milan"]


def test_to_bronze_is_idempotent(tmp_path):
    raw = {
        "hourly": {
            "time": ["2026-08-05T00:00"], 
            "temperature_2m": [21.3]
        }
    }
    to_bronze(raw, "Milan", base_dir=tmp_path)
    path = to_bronze(raw, "Milan", base_dir=tmp_path)
    # overwrote, didn't append
    assert pl.read_parquet(path).height == 1  