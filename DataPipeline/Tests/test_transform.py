
from transform import clean_text
import pytest
from transform import clean_text, parse_multivalue, validate_researcher, transform_researcher, transform_dataset

@pytest.fixture
def raw_researcher():
    return {
        "Researcher_ID": 1,
        "Name": "  Jane Smith  ",
        "University": "Northeastern University",
        "State_": "MA",
        "Country": "USA",
        "Expertise_categories": 'AI,"Law, Policy & Ethics"',
        "Other_tags": "GRRN,GRRN",
        "Dibi_Pillar": "Manufacturing Innovation",
        "Email": None
    }

@pytest.fixture
def valid_researcher():
    return {
        "researcher_id": 1,
        "name": "Jane Smith",
        "university": {
            "name": "Northeastern University"
        },
        "expertise_categories": ["AI & Machine Learning"],
        "tags": [],
        "pillars": []
    }

def test_clean_text_whitespace():
    assert clean_text("  Boston  ") == "Boston"


def test_clean_text_missing():
    assert clean_text(None) is None


def test_clean_text_empty():
    assert clean_text("") is None


def test_parse_multivalue_basic():
    assert parse_multivalue("AI,Robotics") == ["AI", "Robotics"]


def test_parse_multivalue_duplicates():
    assert parse_multivalue("AI,Robotics,AI") == ["AI", "Robotics"]


def test_parse_multivalue_quoted():
    assert parse_multivalue(
        'AI,"Law, Policy & Ethics"'
    ) == ["AI", "Law, Policy & Ethics"]


def test_parse_multivalue_whitespace():
    assert parse_multivalue(" AI, Robotics ") == ["AI", "Robotics"]


def test_parse_multivalue_missing():
    assert parse_multivalue(None) == []


def test_parse_multivalue_empty():
    assert parse_multivalue("") == []


def test_parse_multivalue_invalid_type():
    with pytest.raises(TypeError):
        parse_multivalue(123)

from transform import (
    normalize_location,
    STATE_MAPPING,
    COUNTRY_MAPPING
)


def test_normalize_state():
    assert normalize_location("MA", STATE_MAPPING) == "Massachusetts"


def test_normalize_country():
    assert normalize_location("USA", COUNTRY_MAPPING) == "United States"


def test_normalize_case():
    assert normalize_location("ma", STATE_MAPPING) == "Massachusetts"


def test_normalize_existing():
    assert normalize_location("Texas", STATE_MAPPING) == "Texas"


def test_normalize_missing():
    assert normalize_location(None, STATE_MAPPING) is None


def test_normalize_unknown():
    assert normalize_location("Ontario", STATE_MAPPING) == "Ontario"



def test_valid_researcher(valid_researcher):
    assert validate_researcher(valid_researcher) == []


def test_missing_name(valid_researcher):
    valid_researcher["name"] = None
    assert len(validate_researcher(valid_researcher)) == 1


def test_invalid_id(valid_researcher):
    valid_researcher["researcher_id"] = -1
    assert len(validate_researcher(valid_researcher)) == 1


def test_missing_university(valid_researcher):
    valid_researcher["university"]["name"] = None
    assert len(validate_researcher(valid_researcher)) == 1


def test_invalid_categories(valid_researcher):
    valid_researcher["expertise_categories"] = "AI"
    assert len(validate_researcher(valid_researcher)) == 1


def test_multiple_errors(valid_researcher):
    valid_researcher["name"] = None
    valid_researcher["researcher_id"] = -1
    assert len(validate_researcher(valid_researcher)) == 2


def test_transform_identity(raw_researcher):
    result = transform_researcher(raw_researcher)

    assert result["researcher_id"] == 1
    assert result["name"] == "Jane Smith"


def test_transform_university(raw_researcher):
    result = transform_researcher(raw_researcher)

    assert result["university"]["name"] == "Northeastern University"


def test_transform_location(raw_researcher):
    result = transform_researcher(raw_researcher)

    assert result["state"] == "Massachusetts"
    assert result["country"] == "United States"


def test_transform_multivalue(raw_researcher):
    result = transform_researcher(raw_researcher)

    assert result["expertise_categories"] == [
        "AI", "Law, Policy & Ethics"
    ]
    assert result["tags"] == ["GRRN"]


def test_transform_missing_fields(raw_researcher):
    result = transform_researcher(raw_researcher)

    assert result["email"] is None
    assert result["title"] is None


def test_transform_validation(raw_researcher):
    result = transform_researcher(raw_researcher)

    assert validate_researcher(result) == []


def test_transform_preserves_source(raw_researcher):
    transform_researcher(raw_researcher)

    assert raw_researcher["Name"] == "  Jane Smith  "
def test_dataset_valid(raw_researcher):
    result = transform_dataset([raw_researcher])

    assert result["summary"]["successful"] == 1
    assert result["errors"] == []


def test_dataset_invalid(raw_researcher):
    raw_researcher["Name"] = None

    result = transform_dataset([raw_researcher])

    assert result["summary"]["failed"] == 1
    assert result["researchers"] == []


def test_dataset_duplicate_id(raw_researcher):
    result = transform_dataset([
        raw_researcher,
        raw_researcher.copy()
    ])

    assert result["summary"]["successful"] == 1
    assert result["summary"]["failed"] == 1


def test_dataset_type_error(raw_researcher):
    raw_researcher["Name"] = 123

    result = transform_dataset([raw_researcher])

    assert result["errors"][0]["error_type"] == "TypeError"


def test_dataset_partial_success(raw_researcher):
    invalid = raw_researcher.copy()
    invalid["Researcher_ID"] = 2
    invalid["Name"] = None

    result = transform_dataset([invalid, raw_researcher])

    assert result["summary"] == {
        "total": 2,
        "successful": 1,
        "failed": 1
    }


def test_dataset_empty():
    result = transform_dataset([])

    assert result["summary"] == {
        "total": 0,
        "successful": 0,
        "failed": 0
    }