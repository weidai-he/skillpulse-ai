"""Consistent filtered chart inputs from one posting snapshot."""

from collections import defaultdict

from skillpulse.analytics import metrics
from skillpulse.analytics.cohort import Job, Row


def charts(rows: list[Job], section: str) -> Row:
    months: dict[str, list[Job]] = defaultdict(list)
    for j in rows:
        months[j.posted.strftime("%Y-%m")].append(j)
    dates = sorted(j.posted for j in rows)
    # Keep zero-ad months on the time axis without inventing salary values.
    if dates:
        first, last = dates[0], dates[-1]
        for i in range(first.year * 12 + first.month - 1, last.year * 12 + last.month):
            year, offset = divmod(i, 12)
            months.setdefault(f"{year:04d}-{offset + 1:02d}", [])
    series = []
    for month, bucket in sorted(months.items()):
        series.append(
            {
                "month": month,
                "count": len(bucket),
                "salary": metrics.salaries(bucket)["median_midpoint"],
                "skills": len(metrics.skills(bucket)),
                "states": len({j.state for j in bucket if len(j.state) == 2}),
            }
        )
    out: Row = {
        "dates": [dates[0], dates[-1]] if dates else [],
        "monthly": series,
        "skills": metrics.skills(rows),
        "salary": metrics.salaries(rows),
        "summary": metrics.overview(rows),
        "employers": len({j.employer for j in rows if j.employer}),
    }
    fields = {
        "geography": ["state", "metro"],
        "salaries": ["state", "experience_band", "seniority"],
        "roles": ["role"],
        "skills": ["role"],
    }
    for field in fields.get(section, []):
        out[field] = metrics.groups(rows, field)
    if section == "skills":
        matrix = metrics.associations(rows)
        out["matrix"] = {
            "labels": matrix["labels"][:8],
            "counts": [r[:8] for r in matrix["counts"][:8]],
        }
        # Exploratory complete-link groups. Every pair must meet both cutoffs.
        pairs = {
            frozenset([e["source"], e["target"]])
            for e in matrix["edges"]
            if e["joint"] >= 5 and e["jaccard"] >= 0.2
        }
        clusters: list[list[str]] = []
        for skill in matrix["labels"]:
            for group in clusters:
                if all(frozenset([skill, other]) in pairs for other in group):
                    group.append(skill)
                    break
            else:
                clusters.append([skill])
        out["clusters"] = [g for g in clusters if len(g) > 1]
    if section == "jobs":
        out["jobs"] = [
            {
                "key": j.key,
                "title": j.title or j.role,
                "employer": j.employer,
                "state": j.state,
                "city": j.city,
                "occupation": j.role,
                "posted": j.posted,
                "low": j.low,
                "high": j.high,
                "arrangement": j.arrangement,
                "skills": sorted(j.skills),
                "url": "https://www.usajobs.gov/job/" + j.key.split("/")[-1]
                if j.source == "usajobs"
                else j.link,
            }
            for j in sorted(rows, key=lambda j: j.posted, reverse=True)
        ]
    return out
