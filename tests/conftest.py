
import json, pytest
from src.constants import PROJECT_ROOT


# Function that I can reuse across tests
@pytest.fixture(scope="session")
def cities() -> dict:
    path = PROJECT_ROOT / "src" / "json_data" / "cities_geodata.json"
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def milan(cities):
    return cities["Milano"]