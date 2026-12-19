import json
from pathlib import Path

DATA_DIR = Path("data")

for json_file in sorted(DATA_DIR.glob("*.json")):
    print(f"\n=== {json_file.name} ===")
    with open(json_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    for key, value in data.items():
        if isinstance(value, list):
            print(f"  {key:<20}: {len(value)} records")
        elif isinstance(value, dict):
            print(f"  {key:<20}: dict with {len(value)} keys")
        else:
            print(f"  {key:<20}: {value}")