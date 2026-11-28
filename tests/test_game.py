import pytest

from game import Game
from models import Case


def make_game():
    """Маленькое дело: у A есть ложь до e1 и правда после e1, которая открывает e2."""
    case = Case.model_validate({
        "title": "Тест",
        "intro": "Вводная",
        "evidence": [
            {"id": "e1", "title": "Улика 1", "text": "...", "start": True},
            {"id": "e2", "title": "Улика 2", "text": "..."},
            {"id": "e3", "title": "Улика 3", "text": "...", "start": True},
        ],
        "suspects": [
            {
                "id": "a", "name": "Анна", "role": "р", "persona": "п",
                "facts": [
                    {"text": "A-ВСЕГДА"},
                    {"text": "A-ЛОЖЬ", "until": "e1"},
                    {"text": "A-ПРАВДА", "after": "e1", "unlocks": ["e2"]},
                ],
            },
            {
                "id": "b", "name": "Борис", "role": "р", "persona": "п",
                "facts": [
                    {"text": "B-ЛОЖЬ", "until": "e1"},
                    {"text": "B-ПРАВДА", "after": "e1"},
                ],
            },
        ],
        "solution": {"culprit": "a", "required_evidence": ["e1", "e2"]},
    })
    return Game(case)


def texts(game, suspect_id):
    return [f.text for f in game.visible_facts(suspect_id)]


def test_only_start_evidence_is_open():
    assert make_game().opened == {"e1", "e3"}


def test_before_show_until_visible_after_hidden():
    assert texts(make_game(), "a") == ["A-ВСЕГДА", "A-ЛОЖЬ"]


def test_show_hides_until_and_reveals_after():
    game = make_game()
    game.show("a", "e1")
    assert texts(game, "a") == ["A-ВСЕГДА", "A-ПРАВДА"]


def test_show_affects_only_that_suspect():
    game = make_game()
    game.show("a", "e1")
    assert texts(game, "b") == ["B-ЛОЖЬ"]


def test_show_unlocks_evidence():
    game = make_game()
    assert game.show("a", "e1") == ["e2"]
    assert "e2" in game.opened


def test_show_irrelevant_evidence_unlocks_nothing():
    game = make_game()
    assert game.show("a", "e3") == []
    assert game.opened == {"e1", "e3"}


def test_cannot_show_closed_or_unknown_evidence():
    game = make_game()
    for eid in ["e2", "nope"]:
        with pytest.raises(ValueError):
            game.show("a", eid)


def test_cannot_show_to_unknown_suspect():
    with pytest.raises(ValueError):
        make_game().show("nobody", "e1")


def test_accuse_correct():
    game = make_game()
    game.show("a", "e1")
    ok, _ = game.accuse("a", ["e1", "e2"])
    assert ok


def test_accuse_extra_evidence_allowed():
    game = make_game()
    game.show("a", "e1")
    ok, _ = game.accuse("a", ["e1", "e2", "e3"])
    assert ok


def test_accuse_wrong_suspect():
    game = make_game()
    game.show("a", "e1")
    ok, _ = game.accuse("b", ["e1", "e2"])
    assert not ok


def test_accuse_missing_evidence():
    game = make_game()
    game.show("a", "e1")
    ok, message = game.accuse("a", ["e1"])
    assert not ok
    assert "Улика 2" in message


def test_accuse_with_closed_evidence_rejected():
    game = make_game()
    with pytest.raises(ValueError):
        game.accuse("a", ["e1", "e2"])  # e2 ещё не открыта
