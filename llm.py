"""Единственная точка связи с LLM.

Работает с любым OpenAI-совместимым API: Groq, OpenRouter, Gemini, OpenAI, локальная Ollama.
Настройка через переменные окружения или файл .env рядом с этим модулем:
  LLM_BASE_URL  адрес API (по умолчанию Groq)
  LLM_API_KEY   ключ (для Ollama не нужен)
  LLM_MODEL     имя модели у провайдера
"""

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"


def load_dotenv(path: Path) -> None:
    # shortcut: только простые строки KEY=value, без многострочных значений; если понадобится больше — python-dotenv
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))  # переменные из терминала важнее файла


load_dotenv(Path(__file__).with_name(".env"))


def chat(system: str, messages: list[dict]) -> str:
    model = os.environ.get("LLM_MODEL")
    if not model:
        raise RuntimeError("Не задана переменная окружения LLM_MODEL")
    base_url = os.environ.get("LLM_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
    body = {"model": model, "messages": [{"role": "system", "content": system}, *messages]}
    request = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(body).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {os.environ.get('LLM_API_KEY', '')}",
            "User-Agent": "dopros/0.1",  # Cloudflare у некоторых провайдеров режет стандартный Python-urllib
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            data = json.load(response)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"LLM API ответил {e.code}: {e.read().decode(errors='replace')[:500]}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Не удалось связаться с LLM API ({base_url}): {e.reason}") from e
    except TimeoutError as e:
        raise RuntimeError(f"LLM API не ответил за 60 секунд ({model}), попробуй другую модель") from e
    return data["choices"][0]["message"]["content"].strip()


if __name__ == "__main__":
    # ручная проверка подключения: python llm.py
    print(chat("Ты вежливый собеседник. Отвечай одной фразой по-русски.", [{"role": "user", "content": "Привет! Ты меня слышишь?"}]))
