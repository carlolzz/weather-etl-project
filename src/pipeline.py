
from src.extract import run_extract
from src.transform import run_transform
from src.quality import run_checks
from src.load import load_daily
from src.constants import PROJECT_ROOT
from src.logging_config import setup_logging
import logging


logger = logging.getLogger(__name__)


def main() -> None:
    """Run extraction, transformation, quality checks in one single python script. Bronze -> Silver -> Gold"""
    extract_stats = run_extract()
    transform_stats = run_transform(PROJECT_ROOT)
    run_checks(PROJECT_ROOT / "data" / "silver" / "warehouse.duckdb")
    load_stats = load_daily(PROJECT_ROOT)
    logger.info("Pipeline OK! - %s - %s -%s", extract_stats, transform_stats, load_stats)


if __name__ == "__main__":
    setup_logging()
    main()