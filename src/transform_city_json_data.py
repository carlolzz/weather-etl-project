
import json
from typing import List
from pathlib import Path
import logging
from src.logging_config import setup_logging


logger = logging.getLogger(__name__)


# Note for myself
# json.dump()  serialize object as a json formatted stream
# json.dumps() serialize object to a json formatted str
def write_to_file(out_file:str, data: List[dict]) -> None:
    with open(file=out_file, mode='w', encoding='utf-8') as f:
        json.dump(data, f)


# Load jsonl file, populate a new json dictionary with city names as keys, and fields lat and lon as values
def city_json_to_dict(in_file: str, out_file:str) -> None:

    with open(file=in_file, mode='r', encoding='utf-8') as f:
        out_data = dict()
        lines = list(map(json.loads, f))
        assert isinstance(lines, list) and all(isinstance(x, dict) for x in lines), "Expected a json lines file."
        for city in lines:
            # "Milan": (..., ...)
            out_data[city["city"]] = [city["geodata"][0]["latitude"], city["geodata"][0]["longitude"]]
            
    write_to_file(out_file, out_data)
    logger.info("Successfully transformed the original raw jsonl file.")


if __name__ == "__main__":
    setup_logging()
    in_file = Path(__file__).parent / "json_data" / "cities_geodata.jsonl"
    out_file = Path(__file__).parent / "json_data" / "cities_geodata.json"
    city_json_to_dict(in_file, out_file)