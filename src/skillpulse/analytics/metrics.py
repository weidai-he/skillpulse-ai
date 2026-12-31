"""Posting-level denominators, descriptive distributions and association rules."""

from collections import Counter, defaultdict
from itertools import combinations
from statistics import median

from skillpulse.analytics.cohort import UNKNOWN, Job, Row, clean

MIN_CELL = 5


def share(count: int, n: int) -> Row:
    return {
        "count": count,
        "denominator": n,
        "percent": round(100 * count / n, 2) if n else None,
    }


def distribution(values: list[str], n: int) -> list[Row]:
    return [
        {"label": k, **share(v, n)}
        for k, v in sorted(Counter(values).items(), key=lambda x: (-x[1], x[0]))
    ]


def overview(rows: list[Job]) -> Row:
    n = len(rows)
    extracted = [r for r in rows if r.extracted]
    missing = {
        "closed_salary": sum(r.midpoint is None for r in rows),
        "metro": sum(r.metro == UNKNOWN for r in rows),
        "seniority": sum(r.seniority == UNKNOWN for r in rows),
        "arrangement": sum(r.arrangement == UNKNOWN for r in rows),
        "structured_years": sum(r.years is None for r in rows),
        "extraction": n - len(extracted),
    }
    return {
        "postings": n,
        "analyzed": len(extracted),
        "missing": {k: share(v, n) for k, v in missing.items()},
        "without_skill_mentions": share(
            sum(not r.skills for r in extracted), len(extracted)
        ),
        "posted_by_month": distribution([r.posted.strftime("%Y-%m") for r in rows], n),
        **{
            field: distribution([getattr(r, field) for r in rows], n)
            for field in [
                "role",
                "source",
                "state",
                "metro",
                "arrangement",
                "seniority",
            ]
        },
    }


def skills(rows: list[Job]) -> list[Row]:
    docs = [j for j in rows if j.extracted]
    totals: Counter[str] = Counter()
    priorities: dict[str, Counter[str]] = defaultdict(Counter)
    for j in docs:
        totals.update(j.skills.keys())
        for name, values in j.skills.items():
            priorities[name].update(values)
    return [
        {
            "skill": key,
            **share(value, len(docs)),
            **{
                p: share(priorities[key][p], len(docs))
                for p in ["required", "preferred", "unspecified"]
            },
        }
        for key, value in sorted(totals.items(), key=lambda x: (-x[1], x[0]))
    ]


def requirements(rows: list[Job]) -> Row:
    # Demo skills are assigned independently and provide no qualification evidence.
    docs = [j for j in rows if j.extracted and j.text.strip()]
    return {
        "analyzed": len(docs),
        "structured_experience_years": distribution(
            [str(j.years) if j.years is not None else UNKNOWN for j in rows], len(rows)
        ),
        **{
            key: distribution(
                [v for j in docs for v in sorted(getattr(j, key) or {"No mention"})],
                len(docs),
            )
            for key in ["education", "experience"]
        },
    }


def salaries(rows: list[Job]) -> Row:
    mid = [r.midpoint for r in rows if r.midpoint is not None]
    closed = [r for r in rows if r.midpoint is not None]
    out: Row = {
        "coverage": share(len(mid), len(rows)),
        "suppressed": len(mid) < MIN_CELL,
        "unit": "annual USD",
        "median_midpoint": None,
        "bands": [],
    }
    if len(mid) >= MIN_CELL:
        bands = Counter(int(v // 25000) * 25000 for v in mid)
        out.update(
            median_midpoint=median(mid),
            median_lower=median([j.low for j in closed if j.low is not None]),
            median_upper=median([j.high for j in closed if j.high is not None]),
            bands=[
                {"lower": k, "upper_exclusive": k + 25000, **share(v, len(mid))}
                for k, v in sorted(bands.items())
            ],
        )
    return out


def groups(rows: list[Job], field: str) -> list[Row]:
    parts: dict[str, list[Job]] = defaultdict(list)
    for r in rows:
        parts[getattr(r, field)].append(r)
    result = []
    for key, group in sorted(parts.items(), key=lambda item: (-len(item[1]), item[0])):
        analyzed = sum(j.extracted for j in group)
        show = key != UNKNOWN and len(group) >= MIN_CELL
        result.append(
            {
                "label": key,
                **share(len(group), len(rows)),
                "analyzed": analyzed,
                "salary": salaries(group) if show else None,
                "skills": skills(group) if show and analyzed >= MIN_CELL else None,
                "requirements": requirements(group)
                if show and analyzed >= MIN_CELL
                else None,
            }
        )
    return result


def associations(rows: list[Job], min_count: int = 2) -> Row:
    """Mine both directions of every frequent two-item set."""
    sets = [set(r.skills) for r in rows if r.extracted]
    n = len(sets)
    counts = Counter(v for values in sets for v in values)
    names = sorted(counts, key=lambda a: (-counts[a], a))
    pairs = Counter(pair for values in sets for pair in combinations(sorted(values), 2))
    matrix = [
        [counts[a] if a == b else pairs[min(a, b), max(a, b)] for b in names]
        for a in names
    ]
    edges = []
    rules = []
    for (a, b), ab in sorted(pairs.items(), key=lambda pair: (-pair[1], pair[0])):
        if ab < min_count:
            continue
        union = counts[a] + counts[b] - ab
        edges.append(
            {
                "source": a,
                "target": b,
                "joint": ab,
                "union": union,
                "jaccard": ab / union,
            }
        )
        for lhs, rhs in [(a, b), (b, a)]:
            rules.append(
                {
                    "if": lhs,
                    "then": rhs,
                    "support": share(ab, n),
                    "confidence": share(ab, counts[lhs]),
                    "lift": ab * n / (counts[a] * counts[b]),
                }
            )
    return {
        "analyzed": n,
        "minimum_joint_count": min_count,
        "labels": names,
        "counts": matrix,
        "jaccard": [
            [v / (counts[a] + counts[b] - v) for b, v in zip(names, line, strict=True)]
            for a, line in zip(names, matrix, strict=True)
        ],
        "edges": edges,
        "rules": rules,
    }


def sensitivity(rows: list[Job]) -> Row:
    """Check repeated degree language and dependence on any one employer label."""
    texts = [clean(j.text).casefold() for j in rows if j.text.strip()]
    phrase = "mathematics, statistics, computer science"
    employers = {j.employer for j in rows if j.employer}
    medians = []
    for employer in sorted(employers):
        remaining = [
            j.midpoint
            for j in rows
            if j.employer != employer and j.midpoint is not None
        ]
        if len(remaining) >= MIN_CELL:
            medians.append(median(remaining))
    return {
        "degree_list": share(sum(phrase in t for t in texts), len(texts)),
        "statistics_outside_list": share(
            sum("statistics" in t.replace(phrase, "") for t in texts), len(texts)
        ),
        "employer_labels": len(employers),
        "eligible_omissions": len(medians),
        "leave_employer_out_median_range": [min(medians), max(medians)]
        if medians
        else None,
    }


def summary(rows: list[Job]) -> Row:
    return {
        "overview": overview(rows),
        "skills": skills(rows),
        "requirements": requirements(rows),
        "salary": salaries(rows),
        "associations": associations(rows),
        **{
            field: groups(rows, field)
            for field in (
                "state",
                "metro",
                "source",
                "role",
                "seniority",
                "experience_band",
                "arrangement",
            )
        },
    }
