import pytest

from game import Game
from models import load_case


@pytest.fixture
def game():
    return Game(load_case("cases/server.yaml"))


def test_every_evidence_reachable(game):
    # показываем всё открытое всем, пока открываются новые улики
    while True:
        before = set(game.opened)
        for s in game.case.suspects:
            for eid in list(game.opened):
                game.show(s.id, eid)
        if game.opened == before:
            break
    assert set(game.case.solution.required_evidence) <= game.opened
    assert game.opened == {e.id for e in game.case.evidence}


def test_walkthrough(game):
    assert game.show("dauren", "access_log") == ["calendar", "stream"]
    assert game.show("madina", "access_log") == ["taxi", "offer"]
    ok, message = game.accuse("arman", ["parking_cam", "parking_list", "access_log", "calendar"])
    assert ok, message


def test_calendar_closed_until_dauren_confronted(game):
    with pytest.raises(ValueError):
        game.accuse("arman", ["parking_cam", "parking_list", "access_log", "calendar"])
    game.show("arman", "access_log")  # Арману показали, но календарь открывает только Даурен
    assert "calendar" not in game.opened


def test_innocents_cannot_be_convicted(game):
    game.show("dauren", "access_log")
    game.show("madina", "access_log")
    everything = sorted(game.opened)
    for innocent in ["dauren", "madina"]:
        ok, _ = game.accuse(innocent, everything)
        assert not ok
