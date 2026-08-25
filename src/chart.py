
import logging
from src.constants import PROJECT_ROOT
from src.logging_config import setup_logging
from src.load import pg_connect, read_sql
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


logger = logging.getLogger(__name__)


HIGHLIGHT = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00"]
GREY = "#CCCCCC"
QUERY_ONE = read_sql(PROJECT_ROOT, "analytics", "01_avg_summer_temp_year.sql")
QUERY_TWO = read_sql(PROJECT_ROOT, "analytics", "02_warming_leaders.sql")


def fetch_summer_by_city() -> tuple[dict[str, tuple[list, list]], list[str]]:

    conn = pg_connect()
    try:
        with conn, conn.cursor() as cur:
            # One result set per cursor, fetch before running another query
            cur.execute(QUERY_ONE)
            summer_rows = cur.fetchall()
            cur.execute(QUERY_TWO)
            leader_rows = cur.fetchall()
    finally:
        conn.close()

    cities_data: dict[str, tuple[list, list]] = {}
    for city, temp, yr, _days in summer_rows:
        yrs, temps = cities_data.setdefault(city, ([], []))
        yrs.append(int(yr))
        temps.append(float(temp))

    highlight_cities = [row[0] for row in leader_rows]
    logger.info("Fetched %s cities, highlighting %s", len(cities_data), highlight_cities)

    return cities_data, highlight_cities


def plot(series: dict, highlight: list[str], out_path:str):

    colors = dict(zip(highlight, HIGHLIGHT))

    fig, ax = plt.subplots(figsize=(10, 6))
    for city, (yrs, temps) in series.items():
        # Not a highlighted city, draw it in grey
        if city not in colors:
            ax.plot(yrs, temps, color=GREY, linewidth=1, zorder=1)

    for city in highlight:
        yrs, temps = series[city]
        ax.plot(yrs, temps, color=colors[city], linewidth=2.2, zorder=2)

    # If cities collide in the labels, sort by final temperature 
    # Then push each label up until it clears the one below it
    ends = sorted((series[city][1][-1], city) for city in highlight)
    min_gap = (ax.get_ylim()[-1] - ax.get_ylim()[0]) * 0.04
    label_y = []
    for temp, _city in ends:
        if label_y and temp - label_y[-1] < min_gap:
            temp = label_y[-1] + min_gap
        label_y.append(temp)

    for(_temp, city), y in zip(ends, label_y):
        # city, last temperature
        ax.annotate(city, (series[city][0][-1], y), xytext=(6,0),
                    textcoords="offset points", color=colors[city],
                    va="center", fontsize=10, fontweight="bold")
       
    ax.set_ylabel("Mean summer temperature (°C)")
    ax.set_xlabel("Years")
    ax.set_title("Italian cities summer trends", fontsize=13, fontweight="bold", loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25, linewidth=0.6)
    ax.set_xticks(range(2015, 2026, 2))
    fig.savefig(out_path, dpi=150, bbox_inches="tight")

    logger.info("Wrote chart to %s", out_path)


if __name__ == "__main__":
    setup_logging()
    out_path = PROJECT_ROOT / "docs" / "warming.png"
    cities_data, highlight_cities = fetch_summer_by_city()
    plot(cities_data, highlight_cities, out_path)
