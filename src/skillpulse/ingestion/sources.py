"""Bounded downloads and adapters. Never forward a provider-supplied URL."""

import json
import os
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from itertools import islice
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, unquote, urlencode, urlsplit
from urllib.request import Request, urlopen

import polars as pl

type Row = dict[str, Any]
type Page = tuple[list[Row], str]
type Reader = Callable[[str], Page]
type Fetch = Callable[[str], bytes]


@dataclass
class Client:
    interval: float = 2
    last: float = 0

    def __call__(self, url: str) -> bytes:
        for attempt in range(3):
            time.sleep(max(0, self.last + self.interval - time.monotonic()))
            self.last = time.monotonic()
            delay = 2**attempt
            try:
                with urlopen(
                    Request(url, headers={"User-Agent": "SkillPulse/0.1 research"}),
                    timeout=30,
                ) as response:
                    data: bytes = response.read(32 * 1024**2 + 1)
                    if len(data) > 32 * 1024**2:
                        raise ValueError("Response exceeds 32 MiB")
                    return data
            except HTTPError as exc:
                if exc.code not in {429, 500, 502, 503, 504}:
                    raise RuntimeError(f"Provider HTTP {exc.code}") from None
                retry = exc.headers.get("Retry-After")
                if retry:
                    if not retry.isdigit() or int(retry) > 120:
                        raise RuntimeError("Retry later per provider") from None
                    delay = max(delay, int(retry))
            except (URLError, TimeoutError, ConnectionError):
                pass
            if attempt < 2:
                time.sleep(delay)
        raise RuntimeError("Provider retry limit reached")


def local_file(path: Path, size: int = 500) -> Reader:
    if size < 1:
        raise ValueError("Invalid page size")
    initial = path.stat()
    if path.suffix.lower() == ".csv":
        scan = pl.scan_csv(path, infer_schema=False, glob=False)
    elif path.suffix.lower() == ".parquet":
        scan = pl.scan_parquet(path, glob=False)
    else:
        raise ValueError("Expected CSV or Parquet")
    required = {"external_id", "company", "title", "posted_on"}
    if not required.issubset(scan.collect_schema().names()):
        raise ValueError("Missing required columns")

    def stream(offset: int) -> Iterator[Row]:
        for frame in scan.slice(offset).collect_batches(
            chunk_size=size, engine="streaming"
        ):
            yield from frame.iter_rows(named=True)

    iterator = stream(0)
    position = 0
    pending: list[Row] = []

    def read(cursor: str) -> Page:
        nonlocal iterator, position, pending
        start = int(cursor or 0)
        current = path.stat()
        if (initial.st_size, initial.st_mtime_ns) != (
            current.st_size,
            current.st_mtime_ns,
        ):
            raise ValueError("Input changed during extraction")
        if start != position:
            iterator = stream(start)
            pending = []
        rows = pending + list(islice(iterator, size + 1 - len(pending)))
        pending = rows[size:]
        position = start + min(len(rows), size)
        return [
            {k: v for k, v in r.items() if v is not None and v != ""}
            for r in rows[:size]
        ], str(start + size) if len(rows) > size else ""

    return read


def federal(row: Row) -> Row:
    places = row.get("positionLocations") or row.get("positionlocations") or []
    loc = places[0] if len(places) == 1 else {}
    return {
        "external_id": str(row.get("usajobsControlNumber") or ""),
        "title": row.get("positionTitle"),
        "company": row.get("hiringAgencyName"),
        "posted_on": row.get("positionOpenDate"),
        "country": loc.get("positionLocationCountry") or "",
        "state": loc.get("positionLocationState") or "",
        "city": loc.get("positionLocationCity") or "",
        "requisition": row.get("announcementNumber") or "",
        "salary_min": row.get("minimumSalary") or None,
        "salary_max": row.get("maximumSalary") or None,
        "currency": "USD",
        "period": row.get("salaryType") or "",
        "salary_source": "employer",
        "basis": "unknown",
        "mode": "unknown",
    }


def historic(fetch: Fetch, start: str, end: str, series: str) -> Reader:
    def read(cursor: str) -> Page:
        query = {
            "StartPositionOpenDate": start,
            "EndPositionOpenDate": end,
            "PositionSeries": series,
        }
        if cursor:
            query["continuationtoken"] = cursor
        result = json.loads(
            fetch("https://data.usajobs.gov/api/historicjoa?" + urlencode(query))
        )
        paging = result.get("paging") or {}
        token = parse_qs(urlsplit(paging.get("next") or "").query)
        next_page = next(
            (v[0] for k, v in token.items() if k.lower() == "continuationtoken"), ""
        )
        if not next_page:
            next_page = unquote(
                (paging.get("metadata") or {}).get("continuationToken") or ""
            )
        if paging.get("next") and not next_page:
            raise ValueError("Missing continuation token")
        if not isinstance(result["data"], list):
            raise TypeError("Malformed USAJOBS page")
        return [federal(r) for r in result["data"]], next_page

    return read


def adzuna(fetch: Fetch, query: str) -> Reader:
    app_id = os.environ.get("ADZUNA_APP_ID")
    key = os.environ.get("ADZUNA_APP_KEY")
    if not app_id or not key or os.getenv("ADZUNA_RETENTION_APPROVED") != "yes":
        raise ValueError("Adzuna credentials and retention approval required")

    def read(cursor: str) -> Page:
        page = int(cursor or 1)
        params = urlencode(
            {
                "app_id": app_id,
                "app_key": key,
                "what": query,
                "results_per_page": 50,
                "sort_by": "date",
            }
        )
        result = json.loads(
            fetch(f"https://api.adzuna.com/v1/api/jobs/us/search/{page}?" + params)
        )
        rows = []
        for item in result["results"]:
            areas = (item.get("location") or {}).get("area") or []
            rows.append(
                {
                    "external_id": str(item.get("id") or ""),
                    "title": item.get("title"),
                    "company": (item.get("company") or {}).get("display_name"),
                    "posted_on": (item.get("created") or "")[:10],
                    "country": areas[0] if areas else "",
                    "state": areas[1] if len(areas) > 1 else "",
                    "city": areas[-1] if len(areas) >= 4 else "",
                    "salary_min": item.get("salary_min"),
                    "salary_max": item.get("salary_max"),
                    "salary_source": {"1": "estimate", "0": "employer"}.get(
                        str(item.get("salary_is_predicted")), "unknown"
                    ),
                    "currency": "USD",
                    "period": item.get("salary_period") or "",
                    "url": item.get("redirect_url") or "",
                }
            )
        if not rows and int(result["count"]) > 50 * (page - 1):
            raise ValueError("Incomplete search page")
        return rows, str(page + 1) if page * 50 < int(result["count"]) else ""

    return read
