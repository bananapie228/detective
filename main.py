"""Терминальный интерфейс. Запуск: python main.py [путь/к/делу.yaml]"""

import sys
from pathlib import Path

from game import Game
from models import load_case
from prompt import show_message

HELP = """Команды:
  /evidence                  открытые улики
  /read <улика>              прочитать улику
  /talk <подозреваемый>      начать допрос
  /show <улика>              предъявить улику тому, кого допрашиваешь
  /accuse <кто> <улика> ...  обвинить и назвать доказательства (попытка одна!)
  /help, /quit
Любой другой текст — вопрос подозреваемому."""


def one_id(args, usage):
    if len(args) != 1:
        raise ValueError(f"Формат: {usage}")
    return args[0]


def run(game: Game, chat, input_fn=input, out=print):
    out(f"=== {game.case.title} ===\n{game.case.intro}\n")
    out("Подозреваемые:")
    for s in game.case.suspects:
        out(f"  {s.id}: {s.name}, {s.role}")
    out(HELP)

    history = {s.id: [] for s in game.case.suspects}  # отдельный диалог с каждым
    current = None

    def ask(message):
        history[current].append({"role": "user", "content": message})
        try:
            reply = chat(game.system_prompt(current), history[current])
        except RuntimeError as e:
            history[current].pop()  # чтобы в истории не осталось вопроса без ответа
            out(f"[ошибка LLM] {e}")
            return
        history[current].append({"role": "assistant", "content": reply})
        out(f"{game.get_suspect(current).name}: {reply}")

    while True:
        try:
            line = input_fn(f"\n[{current or 'никто'}] > ").strip()
        except (EOFError, KeyboardInterrupt):
            return
        if not line:
            continue
        cmd, *args = line.split()
        try:
            if cmd == "/quit":
                return
            elif cmd == "/help":
                out(HELP)
            elif cmd == "/evidence":
                for e in game.case.evidence:
                    if e.id in game.opened:
                        out(f"  {e.id}: {e.title}")
            elif cmd == "/read":
                e = game.get_evidence(one_id(args, "/read <улика>"))
                out(f"«{e.title}»\n{e.text}")
            elif cmd == "/talk":
                s = game.get_suspect(one_id(args, "/talk <подозреваемый>"))
                current = s.id
                out(f"Допрос: {s.name}, {s.role}.")
            elif cmd == "/show":
                if current is None:
                    out("Сначала выбери, кого допрашивать: /talk <подозреваемый>")
                    continue
                eid = one_id(args, "/show <улика>")
                new = game.show(current, eid)
                ask(show_message(game.get_evidence(eid)))
                for n in new:
                    out(f"Новая улика: {n}: {game.get_evidence(n).title}")
            elif cmd == "/accuse":
                if len(args) < 2:
                    raise ValueError("Формат: /accuse <кто> <улика> <улика> ...")
                ok, message = game.accuse(args[0], args[1:])
                out(message)
                out("Победа!" if ok else "Игра окончена.")
                return
            elif cmd.startswith("/"):
                out("Неизвестная команда, список: /help")
            elif current is None:
                out("Сначала выбери, кого допрашивать: /talk <подозреваемый>")
            else:
                ask(line)
        except ValueError as e:
            out(str(e))


if __name__ == "__main__":
    import llm

    case_path = sys.argv[1] if len(sys.argv) > 1 else Path(__file__).with_name("cases") / "server.yaml"
    run(Game(load_case(case_path)), llm.chat)
