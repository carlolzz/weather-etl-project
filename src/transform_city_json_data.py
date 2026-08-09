
import json
from typing import List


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
            out_data[city["name"]] = [city["latitude"], city["longitude"]]
    write_to_file(out_file, out_data)


if __name__ == "__main__":
    in_file = "cities_geodata.jsonl"
    out_file = "cities_geodata.json"
    city_json_to_dict(in_file, out_file)