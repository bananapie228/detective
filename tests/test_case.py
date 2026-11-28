import pytest
from pydantic import ValidationError

from models import Case, load_case


def minimal_case():
    return {
        "title": "Тест",
        "intro": "Вводная",
        "evidence": [
            {"id": "e1", "title": "Улика 1", "text": "...", "start": True},
            {"id": "e2", "title": "Улика 2", "text": "..."},
        ],
        "suspects": [
            {
                "id": "s1",
                "name": "Подозреваемый",
                "role": "роль",
                "persona": "характер",
                "facts": [
                    {"text": "ложь", "until": "e1"},
                    {"text": "правда", "after": "e1", "unlocks": ["e2"]},
                ],
            }
        ],
        "solution": {"culprit": "s1", "required_evidence": ["e1", "e2"]},
    }


def test_real_case_loads():
    case = load_case("cases/server.yaml")
    assert len(case.suspects) == 3
    assert 8 <= len(case.evidence) <= 10


def test_minimal_case_is_valid():
    Case.model_validate(minimal_case())


@pytest.mark.parametrize("field", ["after", "until"])
def test_unknown_evidence_in_fact_rejected(field):
    data = minimal_case()
    data["suspects"][0]["facts"][0] = {"text": "x", field: "nope"}
    with pytest.raises(ValidationError, match="nope"):
        Case.model_validate(data)


def test_unknown_evidence_in_unlocks_rejected():
    data = minimal_case()
    data["suspects"][0]["facts"][1]["unlocks"] = ["nope"]
    with pytest.raises(ValidationError, match="nope"):
        Case.model_validate(data)


@pytest.mark.parametrize("fact", [
    {"text": "x", "unlocks": ["e2"]},
    {"text": "x", "until": "e1", "unlocks": ["e2"]},
])
def test_unlocks_without_after_rejected(fact):
    data = minimal_case()
    data["suspects"][0]["facts"][0] = fact
    with pytest.raises(ValidationError, match="unlocks без after"):
        Case.model_validate(data)


def test_after_equal_until_rejected():
    data = minimal_case()
    data["suspects"][0]["facts"][0] = {"text": "x", "after": "e1", "until": "e1"}
    with pytest.raises(ValidationError):
        Case.model_validate(data)


def test_unknown_culprit_rejected():
    data = minimal_case()
    data["solution"]["culprit"] = "nobody"
    with pytest.raises(ValidationError, match="nobody"):
        Case.model_validate(data)


def test_unknown_required_evidence_rejected():
    data = minimal_case()
    data["solution"]["required_evidence"] = ["nope"]
    with pytest.raises(ValidationError, match="nope"):
        Case.model_validate(data)


def test_duplicate_ids_rejected():
    data = minimal_case()
    data["evidence"][1]["id"] = "e1"
    with pytest.raises(ValidationError):
        Case.model_validate(data)


def test_typo_in_field_rejected():
    data = minimal_case()
    data["suspects"][0]["facts"][0] = {"text": "x", "untill": "e1"}
    with pytest.raises(ValidationError, match="untill"):
        Case.model_validate(data)
