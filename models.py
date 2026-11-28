import yaml
from pydantic import BaseModel, ConfigDict, model_validator


class Strict(BaseModel):
    # опечатка в YAML (например, "untill") должна падать, а не молча игнорироваться
    # str_strip_whitespace: YAML-блоки `>` оставляют \n в конце текста
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Fact(Strict):
    text: str
    after: str | None = None  # факт появляется после предъявления этой улики
    until: str | None = None  # факт действует до предъявления этой улики
    unlocks: list[str] = []  # улики, которые открываются, когда факт становится видимым


class Evidence(Strict):
    id: str
    title: str
    text: str
    start: bool = False  # открыта с начала игры


class Suspect(Strict):
    id: str
    name: str
    role: str
    persona: str
    facts: list[Fact]


class Solution(Strict):
    culprit: str
    required_evidence: list[str]


class Case(Strict):
    title: str
    intro: str
    evidence: list[Evidence]
    suspects: list[Suspect]
    solution: Solution

    @model_validator(mode="after")
    def check_refs(self):
        evidence_ids = [e.id for e in self.evidence]
        suspect_ids = [s.id for s in self.suspects]
        if len(set(evidence_ids)) != len(evidence_ids):
            raise ValueError("повторяющиеся id улик")
        if len(set(suspect_ids)) != len(suspect_ids):
            raise ValueError("повторяющиеся id подозреваемых")

        def check(ref, where):
            if ref not in evidence_ids:
                raise ValueError(f"{where}: неизвестная улика {ref!r}")

        for s in self.suspects:
            for f in s.facts:
                for ref in [f.after, f.until, *f.unlocks]:
                    if ref is not None:
                        check(ref, f"подозреваемый {s.id}")
                if f.after is not None and f.after == f.until:
                    raise ValueError(f"подозреваемый {s.id}: after == until ({f.after!r})")
                if f.unlocks and f.after is None:
                    # улики открываются только через /show, значит у такого факта должен быть after
                    raise ValueError(f"подозреваемый {s.id}: unlocks без after")

        if self.solution.culprit not in suspect_ids:
            raise ValueError(f"solution: неизвестный подозреваемый {self.solution.culprit!r}")
        for ref in self.solution.required_evidence:
            check(ref, "solution")
        return self


def load_case(path) -> Case:
    with open(path, encoding="utf-8") as f:
        return Case.model_validate(yaml.safe_load(f))
