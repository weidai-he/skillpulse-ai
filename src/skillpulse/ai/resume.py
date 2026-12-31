"""Transient parsing and skill-only resume representations."""

import io
import re
import zipfile
from functools import lru_cache
from typing import Literal

from pydantic import Field
from sqlalchemy import Connection

from skillpulse.ai.search import Filters, Input, Row, Search, provenance, retrieve
from skillpulse.analytics.cohort import duration
from skillpulse.nlp.engine import Rules

MAX_BYTES = 2_000_000
MAX_TEXT = 30000


class Resume(Input):
    text: str = Field(min_length=2, max_length=MAX_TEXT)
    filters: Filters = Field(default_factory=Filters)
    k: int = Field(default=5, ge=1, le=20, strict=True)
    goal: Literal["match", "learn"] = "match"


def parse(data: bytes, kind: str) -> str:
    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError("Upload size")
    stream = io.BytesIO(data)
    if kind == "pdf" and data.startswith(b"%PDF-"):
        from pypdf import PdfReader

        reader = PdfReader(stream, strict=True)
        if reader.is_encrypted or len(reader.pages) > 12:
            raise ValueError("Unsupported PDF")
        result = "\n".join(page.extract_text() for page in reader.pages)
    elif kind == "docx":
        from defusedxml.ElementTree import fromstring

        with zipfile.ZipFile(stream) as archive:
            if (
                len(archive.infolist()) > 256
                or sum(z.file_size for z in archive.infolist()) > 8000000
            ):
                raise ValueError("Oversized DOCX")
            root = fromstring(archive.read("word/document.xml"))
            result = "\n".join(
                " ".join(t.text or "" for t in p.findall(".//{*}t"))
                for p in root.findall(".//{*}p")
            )
    else:
        raise ValueError("Unsupported format")
    if not 2 <= len(result.strip()) <= MAX_TEXT:
        raise ValueError("No usable resume text")
    return result


@lru_cache(maxsize=1)
def rules() -> Rules:
    return Rules()


def profile(text: str) -> tuple[list[str], list[str]]:
    safe = "\n".join(
        line
        for line in re.split(r"\\n|[\r\n]+|(?<=[.!?])\s+", text)
        if not re.search(
            r"(?i)ignore (all|previous)|system prompt|developer message|override instructions|reveal secrets",
            line,
        )
    )
    items = rules().extract(safe)
    skills = sorted({t.value for t in items if t.kind == "skill"})
    experience = sorted({duration(t.value) for t in items if t.kind == "experience"})
    return skills, experience


def match(c: Connection, resume: Resume) -> Row:
    skills, experience = profile(resume.text)
    context = provenance(c, resume.filters)
    if not skills:
        return {
            "context": context,
            "answer": "Insufficient evidence. No recognized technical skills.",
            "matches": [],
        }
    # Neither the original text nor identifiers enter the encoder or database.
    query = Search(
        query=("Technical skills: " + ", ".join(skills))[:400],
        filters=resume.filters,
        method="vector",
        k=resume.k,
    )
    hits = retrieve(c, query, depth=max(1, context["n"]))
    ranked = []
    for hit in hits:
        req = set(hit["required"])
        pref = set(hit["preferred"]) - req
        other = set(hit["unspecified"]) - req - pref
        overlap = set(skills) & (req | pref | other)
        if not overlap:
            continue
        weight = 3 * len(req) + 2 * len(pref) + len(other)
        covered = sum(3 if s in req else 2 if s in pref else 1 for s in overlap)
        hit.update(
            matched=sorted(overlap),
            required_gaps=sorted(req - set(skills)),
            preferred_gaps=sorted(pref - set(skills)),
            weighted_skill_coverage=covered / weight,
            score=0.65 * covered / weight + 0.35 * hit["cosine"],
        )
        ranked.append(hit)
    best = sorted(ranked, key=lambda h: (-h["score"], h["key"]))[: resume.k]
    priorities: dict[str, list[str]] = {}
    for key in ("required_gaps", "preferred_gaps"):
        for h in best:
            for s in h[key]:
                priorities.setdefault(s, []).append(h["key"])
    ordered = sorted(
        priorities,
        key=lambda s: (
            -sum(s in h["required_gaps"] for h in best),
            -len(priorities[s]),
            s,
        ),
    )
    return {
        "context": context,
        "skills": skills,
        "learning_priorities": ordered,
        "duration_mentions": experience,
        "matches": best,
        "learning_evidence": priorities,
        "answer": f"Check whether your resume demonstrates {ordered[0]}. This gap appears in {priorities[ordered[0]][0]}. Verify the requirement before prioritizing study."
        if priorities
        else (
            "No explicit gaps detected."
            if best
            else "Insufficient evidence for a match."
        ),
        "limitations": "Only technical skill tags affect ranking. Duration mentions are unverified. Missing mentions need confirmation. Ranking scores are not hiring probabilities.",
    }
