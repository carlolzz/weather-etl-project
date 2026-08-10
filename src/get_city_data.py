
import json
import requests
from typing import List, Optional
import os 
import time
import logging
from pathlib import Path


logger = logging.getLogger(__name__)


CITIES = [
    "Trento", "Potenza", "Catanzaro", "Napoli", "Bologna",
    "Trieste", "Roma", "Genova", "Milano", "Ancona",
    "Campobasso", "Torino", "Bari", "Cagliari", "Palermo",
    "Firenze", "Bolzano", "Perugia", "Aosta", "Venezia"
]


BASE_URL = "https://api.api-ninjas.com/v1/geocoding?city={}&country={}"
OUT_FILE = "json_data/cities_geodata.jsonl"


def read_api_key(filename: str) -> Optional[str]:
    f_path = os.path.join((os.path.dirname(os.path.realpath(__file__))), filename)
    with open(f_path, mode='r', encoding='utf-8') as f:
        api_key = f.readline()
    return api_key if api_key else None


def write_to_file(filename:str, data:List[dict]) -> None:
    f_path = os.path.join((os.path.dirname(os.path.realpath(__file__))), filename)
    with open(f_path, mode='w', encoding='utf-8') as out_f:
        for city_data in data:
            # writelines does not add a new line, so we add it
            if city_data:
                out_f.write(json.dumps(city_data) + "\n")
            else:
                continue


def extract_cities_data(api_key: str, cities_list: List[str], out_file: str, replace_existing: bool=True) -> None:

    if api_key:
        cities_json = []
        try:
            for idx, city in enumerate(cities_list):

                print(f"Extracting city data, processing item: {str(idx + 1)}...")
                logger.info("Extracting city data, processing item: %s...", str(idx + 1))                
                
                api_url = BASE_URL.format(city, "IT")
                headers = {
                    "X-Api-Key": api_key,
                }

                r = requests.get(url=api_url, timeout=30, headers=headers)
                r.raise_for_status()
                # Append the italian hardcoded name defined in the list above
                cities_json.append({"city": city, "geodata": r.json()})
                time.sleep(0.2)

        except Exception as e:
            logger.exception("Encountered an exception when requesting data from the API. %s", e)
        # If file already exists, we don't replace; idempotency
        f_path = os.path.join((os.path.dirname(os.path.realpath(__file__))), out_file)
        if os.path.exists(f_path) and not replace_existing:
            logger.info("File already found, not replacing.")
            return
        write_to_file(out_file, cities_json)
    else:
        logger.warning("Please provide a valid api key.")
        return


if __name__ == "__main__":
    key_path = Path(__file__).parent / "API_NINJA_KEY.txt"
    key = read_api_key(key_path)
    extract_cities_data(key, CITIES, OUT_FILE, True)