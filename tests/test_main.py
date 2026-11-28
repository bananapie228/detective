from game import Game
from main import run
from models import load_case

SOLUTION = "/accuse arman parking_cam parking_list access_log calendar"


class FakeLLM:
    def __init__(self, fail=False):
        self.calls = []
        self.fail = fail

    def __call__(self, system, messages):
        self.calls.append((system, [dict(m) for m in messages]))
        if self.fail:
            raise RuntimeError("сеть упала")
        return "ответ персонажа"


def play(script, llm=None):
    """Прогоняет сценарий команд, возвращает (весь вывод, fake llm)."""
    llm = llm or FakeLLM()
    lines = iter(script)
    out = []

    def fake_input(prompt):
        try:
            return next(lines)
        except StopIteration:
            raise EOFError

    run(Game(load_case("cases/server.yaml")), llm, input_fn=fake_input, out=out.append)
    return "\n".join(out), llm


def test_full_walkthrough_wins():
    output, llm = play(["/talk dauren", "Где пропуск?", "/show access_log", SOLUTION])
    assert "Дело раскрыто" in output
    assert "Общий календарь встреч" in output  # объявление новой улики
    assert len(llm.calls) == 2
    _, messages = llm.calls[1]
    assert "Журнал СКУД" in messages[-1]["content"]  # улика ушла в историю диалога
    assert [m["role"] for m in messages] == ["user", "assistant", "user"]


def test_question_without_suspect_does_not_call_llm():
    output, llm = play(["Кто украл сервер?"])
    assert llm.calls == []
    assert "/talk" in output


def test_history_is_per_suspect():
    _, llm = play(["/talk dauren", "вопрос Даурену", "/talk madina", "вопрос Мадине"])
    _, madina_messages = llm.calls[1]
    assert madina_messages == [{"role": "user", "content": "вопрос Мадине"}]


def test_evidence_and_read():
    output, _ = play(["/evidence", "/read access_log", "/read calendar"])
    assert "access_log" in output and "calendar:" not in output
    assert "23:47" in output
    assert "не найдена" in output  # календарь ещё закрыт


def test_accuse_with_closed_evidence_does_not_end_game():
    output, _ = play([SOLUTION, "/talk dauren", "/show access_log", SOLUTION])
    assert "не найдена" in output
    assert "Дело раскрыто" in output


def test_wrong_accusation_ends_game():
    output, llm = play(["/accuse dauren access_log", "/talk dauren", "вопрос"])
    assert "не подтверждается" in output
    assert llm.calls == []  # после обвинения игра закончилась


def test_llm_error_does_not_crash_and_keeps_history_clean():
    llm = FakeLLM(fail=True)
    output, _ = play(["/talk dauren", "первый", "второй"], llm)
    assert "сеть упала" in output
    _, messages = llm.calls[1]
    assert messages == [{"role": "user", "content": "второй"}]


def test_unknown_command():
    output, llm = play(["/talk dauren", "/fly"])
    assert "Неизвестная команда" in output
    assert llm.calls == []
