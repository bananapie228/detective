import io
import json

import pytest

import llm


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


def test_chat_sends_openai_request_and_parses_answer(monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "https://example.test/v1/")
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "some-model")
    sent = {}

    def fake_urlopen(request, timeout):
        sent["url"] = request.full_url
        sent["auth"] = request.get_header("Authorization")
        sent["body"] = json.loads(request.data)
        answer = {"choices": [{"message": {"content": "  Я ничего не знаю.  "}}]}
        return FakeResponse(json.dumps(answer).encode())

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake_urlopen)

    reply = llm.chat("системный", [{"role": "user", "content": "вопрос"}])

    assert reply == "Я ничего не знаю."
    assert sent["url"] == "https://example.test/v1/chat/completions"
    assert sent["auth"] == "Bearer test-key"
    assert sent["body"]["model"] == "some-model"
    assert sent["body"]["messages"] == [
        {"role": "system", "content": "системный"},
        {"role": "user", "content": "вопрос"},
    ]


def test_load_dotenv(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text('# комментарий\nDOPROS_A="из файла"\nDOPROS_B=из файла\n\n', encoding="utf-8")
    monkeypatch.delenv("DOPROS_A", raising=False)
    monkeypatch.setenv("DOPROS_B", "из терминала")

    llm.load_dotenv(env_file)

    assert llm.os.environ["DOPROS_A"] == "из файла"
    assert llm.os.environ["DOPROS_B"] == "из терминала"  # настоящее окружение важнее файла
    monkeypatch.delenv("DOPROS_A")


def test_chat_without_model_gives_clear_error(monkeypatch):
    monkeypatch.delenv("LLM_MODEL", raising=False)
    with pytest.raises(RuntimeError, match="LLM_MODEL"):
        llm.chat("s", [])
