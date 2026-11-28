from models import Case, Evidence, Fact, Suspect
from prompt import build_system_prompt


class Game:
    """Вся правда игры: какие улики открыты и что кому показано. LLM сюда не заглядывает."""

    def __init__(self, case: Case):
        self.case = case
        self._suspects = {s.id: s for s in case.suspects}
        self._evidence = {e.id: e for e in case.evidence}
        self.opened: set[str] = {e.id for e in case.evidence if e.start}
        self.shown: dict[str, set[str]] = {s.id: set() for s in case.suspects}

    def get_suspect(self, suspect_id: str) -> Suspect:
        if suspect_id not in self._suspects:
            raise ValueError(f"Нет подозреваемого {suspect_id!r}")
        return self._suspects[suspect_id]

    def get_evidence(self, evidence_id: str) -> Evidence:
        # закрытая и несуществующая улика выглядят одинаково, чтобы не выдавать, что улика есть
        if evidence_id not in self.opened:
            raise ValueError(f"Улика {evidence_id!r} не найдена")
        return self._evidence[evidence_id]

    def visible_facts(self, suspect_id: str) -> list[Fact]:
        shown = self.shown[self.get_suspect(suspect_id).id]
        return [
            f for f in self._suspects[suspect_id].facts
            if (f.after is None or f.after in shown) and (f.until is None or f.until not in shown)
        ]

    def system_prompt(self, suspect_id: str) -> str:
        s = self.get_suspect(suspect_id)
        facts = [f.text for f in self.visible_facts(suspect_id)]
        return build_system_prompt(s.name, s.role, s.persona, self.case.intro, facts)

    def show(self, suspect_id: str, evidence_id: str) -> list[str]:
        """Предъявить улику. Возвращает id улик, которые открылись впервые."""
        self.get_suspect(suspect_id)
        self.get_evidence(evidence_id)
        self.shown[suspect_id].add(evidence_id)
        new = [u for f in self.visible_facts(suspect_id) for u in f.unlocks if u not in self.opened]
        new = list(dict.fromkeys(new))
        self.opened.update(new)
        return new

    def accuse(self, culprit_id: str, evidence_ids: list[str]) -> tuple[bool, str]:
        """Проверка обвинения кодом. ValueError — ошибка ввода, обвинение не засчитано."""
        culprit = self.get_suspect(culprit_id)
        for eid in evidence_ids:
            self.get_evidence(eid)

        solution = self.case.solution
        if culprit_id != solution.culprit:
            return False, f"Обвинение против {culprit.name} не подтверждается."
        missing = [e for e in solution.required_evidence if e not in evidence_ids]
        if missing:
            titles = ", ".join(self._evidence[e].title for e in missing)
            return False, f"Подозреваемый верный, но доказательств не хватает: {titles}."
        return True, f"Дело раскрыто: это {culprit.name}."
