import pytest

from game import Game
from models import load_case
from prompt import show_message


@pytest.fixture
def game():
    return Game(load_case("cases/server.yaml"))


def all_states(game):
    """Обходит игру: показывает каждую открытую улику каждому, отдаёт состояние после каждого шага."""
    yield
    while True:
        before = set(game.opened)
        for s in game.case.suspects:
            for eid in sorted(game.opened):
                if eid not in game.shown[s.id]:
                    game.show(s.id, eid)
                    yield
        if game.opened == before:
            return


def test_hidden_facts_never_in_prompt(game):
    checked = 0
    for _ in all_states(game):
        for s in game.case.suspects:
            prompt = game.system_prompt(s.id)
            visible = game.visible_facts(s.id)
            for other in game.case.suspects:
                for f in other.facts:
                    if other.id == s.id and f in visible:
                        assert f.text in prompt
                    else:
                        assert f.text not in prompt
                        checked += 1
    assert checked > 0


def test_unshown_evidence_never_in_prompt(game):
    for _ in all_states(game):
        for s in game.case.suspects:
            prompt = game.system_prompt(s.id)
            for e in game.case.evidence:
                assert e.text not in prompt  # улики попадают к персонажу только через историю /show


def test_solution_not_in_prompt(game):
    for _ in all_states(game):
        for s in game.case.suspects:
            prompt = game.system_prompt(s.id)
            for eid in game.case.solution.required_evidence:
                assert eid not in prompt
            assert "виновн" not in prompt.lower()


def test_show_changes_only_that_suspects_prompt(game):
    before = {s.id: game.system_prompt(s.id) for s in game.case.suspects}
    game.show("dauren", "access_log")
    assert game.system_prompt("dauren") != before["dauren"]
    assert game.system_prompt("madina") == before["madina"]
    assert game.system_prompt("arman") == before["arman"]


def test_prompt_has_persona_and_intro(game):
    prompt = game.system_prompt("madina")
    madina = game.get_suspect("madina")
    assert madina.name in prompt
    assert madina.persona in prompt
    assert game.case.intro in prompt


def test_show_message_contains_evidence(game):
    e = game.get_evidence("access_log")
    message = show_message(e)
    assert e.title in message and e.text in message
