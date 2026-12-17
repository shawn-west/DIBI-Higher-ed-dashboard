"""
Transform and validate faculty researcher records.

Normalize text fields, parse multi-value attributes, and
standardize geographic information for downstream ingestion.

This module operates independently of the database layer
and does not perform database operations.

"""
import csv

STATE_MAPPING = {
    "ma": "Massachusetts",
    "tx": "Texas",
    "ca": "California",
    "ny": "New York",
    "dc": "District of Columbia"
}

COUNTRY_MAPPING = {
    "us": "United States",
    "usa": "United States",
    "uk": "United Kingdom"
}

def clean_text(value: str | None) -> str | None:
    """Normalize a text value by removing surrounding whitespace.

    Args:
        value: The text value to normalize.

    Returns:
        The cleaned string, or None if the value is empty
        or missing.

    Raises:
        TypeError: If the value is neither a string nor None.
    """
    if value is None:
        return None

    if not isinstance(value, str):
        raise TypeError("Expected a string or None")

    return value.strip() or None


def parse_multivalue(value: str | None) -> list[str]:
    """Parse a CSV-formatted string into unique, ordered values.

    Args:
        value: A comma-separated string or None.

    Returns:
        A list of cleaned, unique values in their original order.

    Raises:
        TypeError: If the value is neither a string nor None.
        csv.Error: If the CSV formatting is invalid.
    """
    value = clean_text(value)

    if value is None:
        return []

    # Preserve commas within quoted expertise categories.
    items = next(csv.reader([value], skipinitialspace=True, strict=True))

    cleaned_items = []

    for item in items:
        cleaned = clean_text(item)

        if cleaned is not None:
            cleaned_items.append(cleaned)

    return list(dict.fromkeys(cleaned_items))

def normalize_location(
    value: str | None,
    mapping: dict[str, str]
) -> str | None:
    """Standardize a geographic value using known aliases.

    Args:
        value: The geographic value to normalize.
        mapping: A dictionary of geographic aliases.

    Returns:
        The standardized geographic name, the original cleaned
        value if no alias exists, or None if missing.

    Raises:
        TypeError: If the value is neither a string nor None.
    """
    value = clean_text(value)

    if value is None:
        return None

    return mapping.get(value.lower(), value)

def validate_researcher(researcher: dict) -> list[str]:
    """Validate a transformed researcher against data requirements.

    Args:
        researcher: A standardized researcher dictionary.

    Returns:
        A list of validation errors. An empty list indicates
        that the researcher is valid.
    """
    errors = []

    researcher_id = researcher.get("researcher_id")

    if type(researcher_id) is not int or researcher_id <= 0:
        errors.append("researcher_id: Expected a positive integer")

    if not researcher.get("name"):
        errors.append("name: Researcher name is required")

    university = researcher.get("university") or {}

    if not university.get("name"):
        errors.append("university: University name is required")

    for field in ["expertise_categories", "tags", "pillars"]:
        values = researcher.get(field)

        if not isinstance(values, list):
            errors.append(f"{field}: Expected a list")
        elif not all(isinstance(item, str) for item in values):
            errors.append(f"{field}: Expected strings")

    return errors

def transform_researcher(researcher: dict) -> dict:
    """Transform a raw researcher record into a standardized dictionary.

    Args:
        researcher: A researcher record from the source dataset.

    Returns:
        A standardized researcher dictionary containing cleaned
        text, normalized locations, and parsed multi-value fields.

    Raises:
        TypeError: If a field contains an unsupported data type.
        csv.Error: If a multi-value field contains malformed CSV.
    """
    return {
        "researcher_id": researcher.get("Researcher_ID"),
        "name": clean_text(researcher.get("Name")),
        "title": clean_text(researcher.get("Title")),
        "email": clean_text(researcher.get("Email")),

        "university": {
            "name": clean_text(researcher.get("University")),
            "type": clean_text(researcher.get("university_type")),
            "link": clean_text(researcher.get("Link"))
        },

        "city": clean_text(researcher.get("City")),
        "state": normalize_location(
            researcher.get("State_"), STATE_MAPPING
        ),
        "country": normalize_location(
            researcher.get("Country"), COUNTRY_MAPPING
        ),

        "expertise_categories": parse_multivalue(
            researcher.get("Expertise_categories")
        ),
        "tags": parse_multivalue(researcher.get("Other_tags")),
        "pillars": parse_multivalue(researcher.get("Dibi_Pillar")),

        "key_terms": clean_text(researcher.get("Key_terms")),
        "self_identified_expertise": clean_text(
            researcher.get("Self_identified_expertise")
        ),

        "phone_number": clean_text(researcher.get("Phone_Number")),
        "bio_link": clean_text(researcher.get("Bio_Link")),
        "bio": clean_text(researcher.get("BIO")),
        "related_sites": clean_text(researcher.get("Related_Sites")),
        "may_9th": clean_text(researcher.get("May_9th"))
    }

def transform_dataset(dataset: list[dict]) -> dict:
    """Transform and validate a dataset of researcher records.

    Skip invalid records and collect their errors without
    interrupting the processing of remaining researchers.

    Args:
        dataset: A list of raw researcher dictionaries.

    Returns:
        A dictionary containing valid researchers, errors,
        and transformation summary statistics.
    """
    valid_researchers = []
    errors = []
    seen_ids = set()

    for index, researcher in enumerate(dataset):
        researcher_id = researcher.get("Researcher_ID")

        try:
            transformed = transform_researcher(researcher)
            validation_errors = validate_researcher(transformed)

            if not validation_errors:
                if researcher_id in seen_ids:
                    validation_errors.append(
                        "researcher_id: Duplicate ID"
                    )

            if validation_errors:
                errors.append({
                    "row_index": index,
                    "researcher_id": researcher_id,
                    "error_type": "ValidationError",
                    "messages": validation_errors
                })
                continue

            seen_ids.add(researcher_id)
            valid_researchers.append(transformed)

        except (TypeError, csv.Error) as error:
            errors.append({
                "row_index": index,
                "researcher_id": researcher_id,
                "error_type": type(error).__name__,
                "messages": [str(error)]
            })

    return {
        "researchers": valid_researchers,
        "errors": errors,
        "summary": {
            "total": len(dataset),
            "successful": len(valid_researchers),
            "failed": len(errors)
        }
    } 