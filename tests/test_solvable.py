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
    assert game.show("denis", "access_log") == ["calendar", "stream"]
    assert game.show("marina", "access_log") == ["taxi", "offer"]
    ok, message = game.accuse("artem", ["parking_cam", "parking_list", "access_log", "calendar"])
    assert ok, message


def test_calendar_closed_until_denis_confronted(game):
    with pytest.raises(ValueError):
        game.accuse("artem", ["parking_cam", "parking_list", "access_log", "calendar"])
    game.show("artem", "access_log")  # Артёму показали, но календарь открывает только Денис
    assert "calendar" not in game.opened


def test_innocents_cannot_be_convicted(game):
    game.show("denis", "access_log")
    game.show("marina", "access_log")
    everything = sorted(game.opened)
    for innocent in ["denis", "marina"]:
        ok, _ = game.accuse(innocent, everything)
        assert not ok
