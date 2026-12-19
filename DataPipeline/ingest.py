"""Coordinate the extraction, transformation, and loading of researcher data."""

import json
from pathlib import Path
from database import load_dataset
from transform import transform_dataset


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "Backend" / "researchers_cleaned.json"


def extract_data(path: Path) -> list[dict]:
    """Load raw researcher records from a JSON file.

    Args:
        path: Path to the source JSON file.

    Returns:
        A list of raw researcher dictionaries.

    Raises:
        FileNotFoundError: If the source file does not exist.
        json.JSONDecodeError: If the file contains invalid JSON.
        ValueError: If the source is not a list of dictionaries.
    """
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, list):
        raise ValueError("Expected a list of researcher records")

    if not all(isinstance(record, dict) for record in data):
        raise ValueError("Expected researcher dictionaries")

    return data

def main():
    """Execute the researcher data ingestion pipeline."""
    dataset = extract_data(DATA_PATH)
    result = transform_dataset(dataset)


    print("===== Transformation Summary =====")
    print(json.dumps(result["summary"], indent=4))
    
    print("===== Transformation Errors =====")
    print(json.dumps(result["errors"], indent=4))
    
    loaded_count = load_dataset(result["researchers"])


    print("===== Loading Summary =====")
    print(f"Successfully loaded {loaded_count} researchers")

if __name__ == "__main__":
    main()