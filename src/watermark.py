
import json
from pathlib import Path


# Watermark: we have data up to here
WM = Path("data/_watermark.json")


def read_watermark(default="2020-01-01") -> str:
    if not WM.exists():
        return default  
    return json.loads(WM.read_text())["last_date"]


def write_watermark(d: str) -> None:
    WM.parent.mkdir(parents=True, exist_ok=True)
    WM.write_text(json.dumps({"last_date": d}))