"""Shared evidence contract and local rule baseline."""

import re
from importlib.metadata import version
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

from skillpulse.nlp.taxonomy import ALIASES, CATEGORIES, VERSION, regex_matches

type Kind = Literal[
    "skill", "experience", "education", "seniority", "certification", "responsibility"
]
type Priority = Literal["required", "preferred", "unspecified"]


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    kind: Kind
    value: str = Field(min_length=1)
    category: str | None = None
    priority: Priority
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    quote: str = Field(min_length=1)
    confidence: float | None = Field(default=None, ge=0, le=1)


class Extractor(Protocol):
    method: str
    version: str

    def extract(self, text: str) -> list[Evidence]: ...


def validate(text: str, items: list[Evidence]) -> list[Evidence]:
    unique = {}
    for item in items:
        if item.end > len(text) or text[item.start : item.end] != item.quote:
            raise ValueError("Evidence mismatch")
        if item.kind == "skill" and item.value not in CATEGORIES:
            raise ValueError("Unknown skill")
        unique[item.start, item.end, item.kind, item.value] = item
    return sorted(unique.values(), key=lambda x: (x.start, x.end, x.kind))


MARKERS = re.compile(
    r"\b(preferred|desired|ideally|nice[- ]to[- ]have|a plus|bonus|optional|required|requires?|must(?: have)?|minimum|mandatory|essential)\b",
    re.IGNORECASE,
)


def priority(text: str, start: int, end: int) -> Priority:
    prefix = re.split(r"[.!?;]", text[max(0, start - 300) : start])[-1]
    suffix = text[end : end + 60]
    post = re.match(
        r"\s*(?:(?:is|are|would be)\s+)?(preferred|desired|a plus|optional|required|mandatory)\b",
        suffix,
        re.IGNORECASE,
    )
    markers = MARKERS.findall(prefix)
    marker = post[1] if post else markers[-1] if markers else ""
    if not marker:
        return "unspecified"
    return (
        "required"
        if re.match("requ|must|min|mandatory|essential", marker, re.IGNORECASE)
        else "preferred"
    )


def contextual(text: str, start: int, end: int) -> bool:
    token = text[start:end]
    # The occupation name alone is not evidence of a separate skill requirement.
    if token.casefold() in {"machine learning", "ml"} and re.match(
        r"\s+engineers?\b", text[end:], re.IGNORECASE
    ):
        return False
    before = text[max(0, start - 75) : start]
    after = text[end : end + 75]
    if re.search(
        r"\b(?:no(?: experience (?:in|with))?|without|not using|do not need)\s+$",
        before,
        re.IGNORECASE,
    ) or re.match(
        r"\s+(?:(?:is |experience )?not required|is unnecessary)", after, re.IGNORECASE
    ):
        return False
    if token.lower() not in {"go", "r", "c", "sql"}:
        return True
    if token not in {"Go", "GO", "R", "C", "SQL", "sql"}:
        return False
    if re.search(
        r"(?:vitamin|grade|plan|section|hepatitis|schedule|type|level|series|sales|qualified lead|drive)\s+$",
        before,
        re.IGNORECASE,
    ) or re.match(
        r"(?:&D|\+\+|#|-suite|[- ]to\b|[- ]live\b|\s+(?:to|on|ahead|beyond|home|through|the|further|fast|getter|out)\b)",
        after,
        re.IGNORECASE,
    ):
        return False
    if token.lower() == "sql" and re.search(
        r"sales qualified|qualified leads?", before + after, re.IGNORECASE
    ):
        return False
    if token == "SQL":
        return True
    return bool(
        re.search(
            r"\b(?:code|programming|experience|languages?|skills?|expertise|fluency|proficient|written|develop|using|use|knowledge|required|preferred|Python|Java|SQL|Scala|C\+\+|queries|database|query|Golang)\b",
            before + " " + after,
            re.IGNORECASE,
        )
    )


FIELDS: dict[Kind, str] = {
    "experience": r"\b(?:\d+(?:\.\d+)?(?:\s*(?:-|–|to)\s*\d+)?|one|two|three|four|five|six|seven|eight|nine|ten)\+?\s+(?:years?|yrs?)\b",
    "education": r"\b(?:bachelor(?:['’]s|s)?|master(?:['’]s|s)?|associate['’]s|doctoral|doctorate|ph\.?d|b\.?s|m\.?s|mba)(?:\s+degree)?\b",
    "seniority": r"\b(?:entry[- ]level|junior|mid[- ]level|senior|lead|principal|staff|intern|sr|jr)\b",
    "certification": r"\b(?:AWS Certified [\w ]{2,45}|Certified Kubernetes Administrator|CKA|PMP|CISSP|Azure (?:Data Scientist|AI Engineer) Associate)\b",
    "responsibility": r"(?im)(?:^|(?<=[.>]))[ \t•*-]*(?:(?:responsibilities|duties|you will)\s*:?\s*)?(?:build|develop|deploy|design|maintain|analyze|monitor|implement|evaluate|train|optimize|create|manage|automate|test|write|support|deliver|engineer|perform)s?\b[^.!?\n<]{4,350}",
}


def attributes(text: str) -> list[Evidence]:
    items = []
    for kind, pattern in FIELDS.items():
        for m in re.finditer(pattern, text, re.IGNORECASE):
            if (
                kind == "seniority"
                and m[0].lower() in {"lead", "staff"}
                and not re.search(r"(?:^|\n)(?:[^\n]{0,50})$", text[: m.start()])
            ):
                continue
            if kind == "seniority" and re.search(
                r"(?:sales|qualified|marketing)\s+$", text[: m.start()], re.IGNORECASE
            ):
                continue
            if kind == "responsibility" and not re.search(
                r"\b(?:data|models?|systems?|software|statistics|statistical|analysis|analyses|analytics|algorithms?|pipelines?|applications?|infrastructure|dashboards?|code|queries|reports?|databases?|experiments?|apis?|machine learning)\b",
                m[0],
                re.IGNORECASE,
            ):
                continue
            items.append(
                Evidence(
                    kind=kind,
                    value=m[0],
                    priority=priority(text, m.start(), m.end()),
                    quote=m[0],
                    start=m.start(),
                    end=m.end(),
                )
            )
    return items


def skill(
    text: str, start: int, end: int, name: str, score: float | None = None
) -> Evidence:
    return Evidence(
        kind="skill",
        value=name,
        category=CATEGORIES[name],
        priority=priority(text, start, end),
        start=start,
        end=end,
        quote=text[start:end],
        confidence=score,
    )


class Rules:
    method = "rules"

    def __init__(self) -> None:
        import spacy
        from spacy.matcher import PhraseMatcher

        self.version = f"{VERSION}/spacy-{version('spacy')}"
        self.nlp = spacy.blank("en")
        self.matcher = PhraseMatcher(self.nlp.vocab, attr="LOWER")
        for alias, key in ALIASES.items():
            self.matcher.add(key, [self.nlp.make_doc(alias)])

    def extract(self, text: str) -> list[Evidence]:
        doc = self.nlp.make_doc(text)
        hits = list(regex_matches(text))
        for ident, i, j in self.matcher(doc):
            span = doc[i:j]
            hits.append((span.start_char, span.end_char, self.nlp.vocab.strings[ident]))
        items = attributes(text)
        used = 0
        for start, end, key in sorted(hits, key=lambda x: (x[0], -x[1])):
            if start >= used and contextual(text, start, end):
                items.append(skill(text, start, end, key))
                used = end
        return validate(text, items)
