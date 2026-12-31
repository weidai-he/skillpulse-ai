"""Factual ATS metadata only. Unknowns never inherit a date or pay period."""

import json
import re
from datetime import date, datetime
from urllib.parse import urlsplit

from pydantic import ValidationError

from skillpulse.db.schema import STATES
from skillpulse.ingestion.ats import Board
from skillpulse.ingestion.pipeline import digest, normalize
from skillpulse.ingestion.sources import Row
from skillpulse.processing.normalize import (
    STATE,
    Posting,
    classify,
    compensation,
    words,
)

US = r"(?:united states(?: of america)?|u\.?s\.?a?\.?)"
BLOCK = r"\b(?:marketing|recruit(?:ing|er)|sales|administrative|administrator|director|manager|head of|account executive|vice president)\b"
PAY = re.compile(
    r"\b(base salary|total compensation|salary|bonus|equity)\s*(?:range)?[:\s]*(USD|US\$)\s*\$?([\d,]+(?:\.\d+)?)\s*(?:-|–|to)\s*(?:USD|US\$)?\s*\$?([\d,]+(?:\.\d+)?)\s*(?:/|per\s+)?(year|hour|month|week|annually)\b",
    re.IGNORECASE,
)


def tiers(r: Row) -> list[Row]:
    parts = r.get("components") or json.loads(r.get("compensation_components") or "[]")
    if not parts and (r.get("salary_min") or r.get("salary_max")):
        parts = [
            {
                "kind": "salary",
                "minimum": r.get("salary_min"),
                "maximum": r.get("salary_max"),
                "currency": r.get("salary_currency"),
                "period": r.get("salary_period"),
            }
        ]
    if not parts:
        parts = [
            {
                "kind": words(m[1]).replace(" ", "_"),
                "minimum": m[3].replace(",", ""),
                "maximum": m[4].replace(",", ""),
                "period": m[5],
                "currency": "USD",
                "evidence": m[0],
            }
            for m in PAY.finditer(r.get("description", ""))
        ]
    out = []
    for part in parts:
        kind = part.get("kind", "unknown")
        period = part.get("period") or (
            r.get("salary_period") if len(parts) == 1 else None
        )
        evidence = part.get("evidence") or part.get("source_label") or "structured"
        basis = (
            "base"
            if kind == "base_salary" and re.search(r"\bbase\b", evidence, re.IGNORECASE)
            else "total"
            if kind in ("total", "total_compensation")
            else "unknown"
        )
        item = {
            "kind": kind,
            "tier": part.get("tier"),
            "minimum": part.get("minimum"),
            "maximum": part.get("maximum"),
            "period": period,
            "currency": part.get("currency"),
            "evidence": evidence,
            "unit": part.get("unit", "money"),
        }
        if (
            kind in ("salary", "base_salary", "total_compensation", "total")
            and item["unit"] == "money"
        ):
            try:
                estimate = "estimat" in evidence.lower()
                p = Posting.model_validate(
                    {
                        "external_id": "tier",
                        "company": "pay",
                        "title": "tier",
                        "posted_on": date.min,
                        "salary_min": item["minimum"],
                        "salary_max": item["maximum"],
                        "currency": item["currency"] or "",
                        "period": period or "",
                        "basis": basis,
                        "salary_source": "estimate" if estimate else "employer",
                    }
                )
                item.update(compensation(p))
                if part.get("evidence"):
                    item["confidence"] = "low"
            except ValidationError:
                item["confidence"] = "invalid"
        out.append(item)
    return out


def place(r: Row) -> tuple[str, Row]:
    raw = r["location"]
    details = json.loads(r.get("locations") or "[]")
    countries = {str(x.get("country_iso") or "").upper() for x in details}
    country = (r.get("country_iso") or "").upper()
    if countries - {"US", ""} or country not in ("", "US", "USA", "UNITED STATES"):
        return "international", {}
    parts = re.split(r"[;|•]", raw) + [x.get("label", "") for x in details]
    mode = (r.get("workplace_type") or "").lower()
    remote = (
        r.get("is_remote")
        or mode == "remote"
        or re.search(r"\bremote\b", raw + " " + r["title"], re.IGNORECASE)
    )
    places: list[tuple[str | None, str | None]] = []
    for part in parts:
        t = part.strip().replace("D.C.", "DC").removesuffix(" (HQ)").strip(". ")
        explicit = bool(re.search(rf"\b{US}\b", t, re.IGNORECASE))
        if (not country or remote) and not explicit:
            return "ambiguous", {}
        t = re.sub(rf"\b{US}\b", "", t, flags=re.IGNORECASE).strip(" ,-.()")
        if remote and t.lower() in ("remote", ""):
            places.append((None, None))
            continue
        if t.lower() == "washington dc":
            t = "Washington, DC"
        tokens = [x.strip() for x in t.split(",")]
        if len(tokens) != 2 or not re.fullmatch(r"[A-Za-z .'-]{2,60}", tokens[0]):
            return "ambiguous", {}
        city, s = tokens
        if re.search(
            r"\b(remote|canada|london uk|global|anywhere|worldwide|europe|or)\b",
            city,
            re.IGNORECASE,
        ):
            return "ambiguous", {}
        state = STATE.get(s.upper(), s.upper())
        if state not in STATES:
            return "ambiguous", {}
        places.append((state, city))
    if len(set(places)) != 1:
        return "multi_location", {}
    selected_state, selected_city = places[0]
    return "verified", {
        "country": "US",
        "city": selected_city or "",
        "state": selected_state or "",
        "mode": "remote" if remote else mode or "unknown",
        "remote_us": bool(remote),
    }


def prepare(r: Row, board: Board, day: date) -> Row:
    title = r["title"]
    key = str(r["ats_id"])
    pay = tiers(r)
    geo, loc = place(r)
    url = urlsplit(r["url"])
    if url.scheme != "https" or not url.hostname or url.username:
        raise ValueError("Invalid posting URL")
    canonical = url._replace(
        fragment="",
        query="&".join(
            k
            for k in url.query.split("&")
            if k.split("=")[0] in {"gh_jid", "jobId", "id"}
        ),
    ).geturl()
    raw = dict(
        company=board.company,
        title=title,
        external_id=key,
        url=canonical,
        requisition=r.get("requisition_id") or "",
        posted_on=None,
        is_synthetic=False,
        **loc,
    )
    reason = geo
    try:
        posted = datetime.fromisoformat(r.get("posted_at") or "").date()
        if posted > day:
            raise ValueError
        raw["posted_on"] = posted.isoformat()
    except ValueError:
        posted = None
    role = classify(title)
    confidence = "title-match" if role else "unconfirmed"
    if (
        not role
        and words(title) in {"analytics engineer", "senior analytics engineer"}
        and re.search(
            r"\b(?:build|maintain|design) (?:etl |data )?pipelines\b",
            words(r.get("description", "")),
        )
    ):
        role = "Data Engineer"
        confidence = "responsibility-match"
    if re.search(BLOCK, words(title)):
        role = None
        reason = "excluded_title"
    elif not role:
        reason = "review_title"
    elif r.get("is_stale"):
        reason = "stale"
    elif geo == "verified":
        reason = "accepted" if posted else "unknown_date"
    if reason == "accepted":
        result = normalize(raw, {}, False)
    else:
        result = {
            "status": reason,
            "verified": geo == "verified",
            "external_id": key,
            "posted_on": posted,
            "role": role,
            "payload": {"input": raw},
        }
    h = digest(
        [
            words(title),
            words(board.company),
            words(r["location"]),
            words(r.get("description", "")),
        ]
    )
    result["payload"].update(
        industry=board.industry,
        board=board.board,
        geo=geo,
        evidence=r["location"],
        countries=r.get("locations"),
        occupation_confidence=confidence if role else "unconfirmed",
        tiers=pay,
        content_hash=h,
        version=digest([h, pay, canonical, raw]),
        upstream_fetch=r.get("fetched_at"),
    )
    return result
