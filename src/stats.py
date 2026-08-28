import logging
import numpy as np
from src.constants import PROJECT_ROOT
from src.logging_config import setup_logging
from src.load import pg_connect, read_sql


logger = logging.getLogger(__name__)


QUERY_ONE = read_sql(PROJECT_ROOT, "analytics", "01_avg_summer_temp_year.sql")
QUERY_THREE = read_sql(PROJECT_ROOT, "analytics", "03_days_above_35.sql")
QUERY_FOUR = read_sql(PROJECT_ROOT, "analytics", "04_north_vs_south.sql")


def fetch_rows() -> tuple[list, list, list]:
    """Run the three analytical queries on one connection, one cursor at a time."""
    conn = pg_connect()
    try:
        with conn, conn.cursor() as cur:
            cur.execute(QUERY_ONE)
            summer = cur.fetchall()
            cur.execute(QUERY_THREE)
            hot_days = cur.fetchall()
            cur.execute(QUERY_FOUR)
            north_south = cur.fetchall()
    finally:
        conn.close()
    return summer, hot_days, north_south


def trend(x, y) -> tuple[float, float]:
    """Least-squares slope (per decade) and R² of y against year x."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if x.size < 3:
        return float("nan"), float("nan")

    slope, intercept = np.polyfit(x, y, 1)
    residual_ss = np.sum((y - (slope * x + intercept)) ** 2)
    total_ss = np.sum((y - y.mean()) ** 2)
    r2 = 1 - residual_ss / total_ss if total_ss else float("nan")
    return slope * 10, r2


def bootstrap_slope_ci(x, y, n_draws: int = 2000, seed: int = 0) -> tuple[float, float]:
    """95% CI on the per-decade slope, resampling years with replacement."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    rng = np.random.default_rng(seed)
    picks = rng.integers(0, x.size, size=(n_draws, x.size))
    slopes = np.array([np.polyfit(x[p], y[p], 1)[0] for p in picks]) * 10
    low, high = np.percentile(slopes, [2.5, 97.5])
    return float(low), float(high)


def group_by_city(rows, year_idx: int, value_idx: int) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Collapse query rows into {city: (years, values)}, both as float arrays."""
    grouped: dict[str, tuple[list, list]] = {}
    for row in rows:
        years, values = grouped.setdefault(row[0], ([], []))
        years.append(int(row[year_idx]))
        values.append(float(row[value_idx]))
    return {c: (np.array(y, float), np.array(v, float)) for c, (y, v) in grouped.items()}


# Q1: average summer temperature per city, per year
def summer_stats(rows) -> None:
    series = group_by_city(rows, year_idx=2, value_idx=1)

    slopes = {}
    for city, (years, temps) in sorted(series.items()):
        slope, r2 = trend(years, temps)
        slopes[city] = slope
        logger.info(
            "%-11s n=%2d mean=%5.2f sd=%4.2f range=%5.2f..%5.2f trend=%+5.2f C/decade R2=%.2f",
            city, years.size, temps.mean(), temps.std(ddof=1),
            temps.min(), temps.max(), slope, r2,
        )

    all_slopes = np.array(list(slopes.values()))
    fastest = max(slopes, key=slopes.get)
    slowest = min(slopes, key=slopes.get)
    logger.info(
        "Q1 national: mean trend %+.2f C/decade (sd %.2f, median %+.2f); "
        "fastest %s %+.2f, slowest %s %+.2f; %d/%d cities warming",
        all_slopes.mean(), all_slopes.std(ddof=1), np.median(all_slopes),
        fastest, slopes[fastest], slowest, slopes[slowest],
        int((all_slopes > 0).sum()), all_slopes.size,
    )


# Q3: days above 30 C and 35 C, per city, per year
def hot_days_stats(rows) -> None:
    over_35 = group_by_city(rows, year_idx=1, value_idx=2)
    over_30 = group_by_city(rows, year_idx=1, value_idx=3)

    for city in sorted(over_30):
        years, d30 = over_30[city]
        _, d35 = over_35[city]
        # first three years vs last three: a shift that needs no model
        early, late = d30[:3].mean(), d30[-3:].mean()
        slope30, _ = trend(years, d30)
        slope35, _ = trend(years, d35)
        logger.info(
            "%-11s >30C: total=%4d mean=%5.1f/yr trend=%+5.1f d/decade (%.1f -> %.1f) | "
            ">35C: total=%3d trend=%+4.1f d/decade",
            city, int(d30.sum()), d30.mean(), slope30, early, late,
            int(d35.sum()), slope35,
        )

    # national totals: sum across cities for each year, then fit once
    years = next(iter(over_30.values()))[0]
    national_30 = np.sum([v for _, v in over_30.values()], axis=0)
    national_35 = np.sum([v for _, v in over_35.values()], axis=0)
    slope30, r2_30 = trend(years, national_30)
    low, high = bootstrap_slope_ci(years, national_30)
    logger.info(
        "Q3 national >30C: %+.1f city-days/decade (R2=%.2f, 95%% CI %+.1f..%+.1f); "
        ">35C: %+.1f/decade; worst year %d with %d city-days over 35C",
        slope30, r2_30, low, high, trend(years, national_35)[0],
        int(years[national_35.argmax()]), int(national_35.max()),
    )


# Q4: north/south summer temperature gap, per year
def north_south_stats(rows) -> None:
    years = np.array([int(r[0]) for r in rows], dtype=float)
    north = np.array([float(r[1]) for r in rows], dtype=float)
    south = np.array([float(r[2]) for r in rows], dtype=float)
    gap = np.array([float(r[3]) for r in rows], dtype=float)

    gap_slope, gap_r2 = trend(years, gap)
    low, high = bootstrap_slope_ci(years, gap)
    # do the two halves of the country move together year to year?
    correlation = np.corrcoef(north, south)[0, 1]

    logger.info(
        "Q4 gap (south - north): mean=%.2f C sd=%.2f min=%.2f (%d) max=%.2f (%d)",
        gap.mean(), gap.std(ddof=1),
        gap.min(), int(years[gap.argmin()]), gap.max(), int(years[gap.argmax()]),
    )
    logger.info(
        "Q4 gap trend %+.2f C/decade (R2=%.2f, 95%% CI %+.2f..%+.2f) -- "
        "north warming %+.2f C/decade vs south %+.2f, year-to-year r=%.2f",
        gap_slope, gap_r2, low, high,
        trend(years, north)[0], trend(years, south)[0], correlation,
    )


if __name__ == "__main__":
    setup_logging()
    summer, hot_days, north_south = fetch_rows()
    summer_stats(summer)
    hot_days_stats(hot_days)
    north_south_stats(north_south)