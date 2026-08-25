
from src.constants import PROJECT_ROOT
import logging
import logging.config
import logging.handlers
import pathlib
import json
import atexit


def setup_logging() -> None:

    logging.getLogger("matplotlib").setLevel(logging.WARNING)
    config_file = pathlib.Path(PROJECT_ROOT, "logging_configs/config.json")
    # print(config_file)

    with open(config_file) as f_in:
        config = json.load(f_in)

    log_path = PROJECT_ROOT / config["handlers"]["file"]["filename"]
    log_path.parent.mkdir(parents=True, exist_ok=True)
    config["handlers"]["file"]["filename"] = str(log_path)

    logging.config.dictConfig(config=config)

    queue_handler = logging.getHandlerByName("queue_handler")
    if queue_handler is not None:
        queue_handler.listener.start()
        atexit.register(queue_handler.listener.stop)


if __name__ == "__main__":
    setup_logging()