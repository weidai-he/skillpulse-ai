"""Retrieve, validate, then render answers from bounded evidence only."""

import re

from pydantic import Field
from sqlalchemy import Connection

from skillpulse.ai import tools
from skillpulse.ai.provider import Generator, provider
from skillpulse.ai.resume import Resume, match
from skillpulse.ai.search import Filters, Input, Row, Search, provenance, retrieve
from skillpulse.nlp.taxonomy import canonical


class Question(Input):
    question: str = Field(min_length=2, max_length=400)
    filters: Filters = Field(default_factory=Filters)
    resume: str | None = Field(default=None, max_length=30000, min_length=2)


def abstain() -> Row:
    return {
        "answer": "Insufficient evidence. Use a supported question and explicit filters.",
        "status": "abstained",
    }


def answer(c: Connection, req: Question, generator: Generator | None = None) -> Row:
    text = req.question.casefold().rstrip("?.!").strip()
    f = req.filters
    if req.resume is not None:
        if text not in ("match my resume", "what should i learn", "compare my resume"):
            return abstain()
        return match(c, Resume(text=req.resume, filters=f))
    if text.startswith("adjusted salary association for "):
        skill = canonical(text.removeprefix("adjusted salary association for "))
        if not skill or f != Filters():
            return abstain()
        study = tools.estimate(skill)
        if not study:
            return abstain()
        r = study["estimate"]
        return {
            **study,
            "answer": f"{skill} had a {r['association_pct']:+.2f}% adjusted association with advertised midpoint. It did not meet the multiple-testing threshold. This is not causal.",
        }
    context = provenance(c, f)
    if not context["n"]:
        return {**abstain(), "context": context}
    base = {"context": context, "citation": "career_documents/" + context["snapshot"]}
    if text in (
        "compare occupations",
        "how many postings",
        "job market demand",
        "compare occupation demand",
    ):
        groups = tools.occupations(c, f)
        return {
            **base,
            "counts": groups,
            "answer": "Observed ads by occupation. "
            + ", ".join(f"{r['occupation']} ({r['n']})" for r in groups),
        }
    if text in (
        "advertised salaries",
        "salary distribution",
        "what is the median advertised salary",
        "median salary",
    ):
        pay = tools.salaries(c, f)
        if "median" not in pay:
            return {**base, **abstain(), "salary": pay}
        return {
            **base,
            "salary": pay,
            "answer": f"Median advertised midpoint was USD {pay['median']:,.2f} among {pay['disclosed']} usable ranges.",
        }
    if text in (
        "top skills",
        "which skills are most in demand",
        "what skills are most in demand",
        "skill demand",
    ):
        rows = tools.demand(c, f, None)
        if not rows:
            return {**base, **abstain()}
        return {
            **base,
            "mentions": rows,
            "answer": "Ads mentioning each skill. "
            + ", ".join(f"{r['skill']} ({r['n']})" for r in rows),
        }
    parsed = re.fullmatch(
        r"(?:how many (?:postings|jobs|ads) mention|demand for|skill demand for|requirements for|find jobs with|what jobs require) (.+)",
        text,
    )
    if not parsed or not (skill := canonical(parsed[1])):
        return abstain()
    counts = tools.demand(c, f, skill)
    if not counts:
        return {**base, **abstain()}
    hits = retrieve(
        c,
        Search(
            query=skill if len(skill) > 1 else skill + " programming", filters=f, k=20
        ),
    )
    required = text.startswith("what jobs require")
    relevant = [
        h
        for h in hits
        if skill
        in (
            h["required"]
            if required
            else h["required"] + h["preferred"] + h["unspecified"]
        )
    ][:5]
    if required and not relevant:
        return {**base, **abstain()}
    candidates = [
        {
            "index": i,
            "required": h["required"],
            "preferred": h["preferred"],
            "mentions": h["unspecified"],
        }
        for i, h in enumerate(relevant)
    ]
    try:
        ids, usage = (
            (generator or provider()).choose(skill, candidates)
            if candidates
            else ([], {})
        )
        cited = [relevant[i] for i in ids if 0 <= i < len(relevant)]
    except (OSError, ValueError, LookupError, TypeError):
        return {**base, **abstain()}
    if not cited and not text.startswith(("how many", "demand", "skill demand")):
        return {**base, **abstain()}
    sentence = f"{counts[0]['n']} of {context['n']} ads mention {skill}. A mention alone does not establish a requirement."
    if cited:
        h = cited[0]
        priority = (
            "required"
            if skill in h["required"]
            else "preferred"
            if skill in h["preferred"]
            else "unspecified"
        )
        sentence += f" The extraction for {h['key']} marked {skill} as {priority}."
    return {
        **base,
        "answer": sentence,
        "mentions": counts,
        "evidence": cited,
        "usage": usage,
    }
