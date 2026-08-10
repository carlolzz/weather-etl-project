
import json, pytest
from pathlib import Path


# Function that I can reuse across tests
@pytest.fixture(scope="session")
def cities() -> dict:
    path = Path(__file__).parent.parent / "src" / "json_data" / "cities_geodata.json"
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def milan(cities):
    return cities["Milan"]