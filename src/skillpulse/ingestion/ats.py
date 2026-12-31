"""Public board protocols. Direct reads require an independent written grant."""

import email.utils
import json
import logging
import threading
import time
from datetime import datetime
from typing import Any

import httpx
from pydantic import BaseModel, ConfigDict, Field

from skillpulse.ingestion.sources import Page, Reader

HOSTS = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{}/jobs?content=true",
    "lever": "https://api.lever.co/v0/postings/{}?mode=json",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{}?includeCompensation=true",
}
log = logging.getLogger("skillpulse.ats")


class Board(BaseModel):
    model_config = ConfigDict(extra="forbid")
    company: str = Field(min_length=1)
    sector: str
    industry: str
    careers_url: str
    provider: str
    board: str = Field(pattern=r"^[a-zA-Z0-9_-]+$")
    verification: str
    checked_at: datetime | None
    enabled: bool
    restrictions: str
    collection: str


class Network:
    def __init__(self, client: httpx.Client, interval: float = 3, concurrency: int = 1):
        self.client = client
        self.guard = threading.Lock()
        self.pool = threading.BoundedSemaphore(max(1, min(4, concurrency)))
        self.interval = max(2.0, interval)
        self.next = 0.0

    def get(self, url: str) -> Any:
        with self.pool:
            for attempt in range(4):
                with self.guard:
                    time.sleep(max(0.0, self.next - time.monotonic()))
                    self.next = time.monotonic() + self.interval
                delay = float(2**attempt)
                try:
                    r = self.client.get(url, timeout=30, follow_redirects=False)
                    if r.status_code not in {429, 500, 502, 503, 504}:
                        r.raise_for_status()
                        return r.json()
                    retry = r.headers.get("Retry-After", "0")
                    delay = max(
                        delay,
                        float(retry)
                        if retry.isdigit()
                        else email.utils.parsedate_to_datetime(retry).timestamp()
                        - time.time(),
                    )
                    with self.guard:
                        self.next = max(self.next, time.monotonic() + delay)
                    if delay > 120:
                        raise RuntimeError("Provider cooldown exceeds run budget")
                except httpx.TransportError:
                    pass
                log.warning(
                    json.dumps({"event": "board_retry", "attempt": attempt + 1})
                )
                if attempt < 3:
                    time.sleep(delay)
        raise RuntimeError("Board unavailable")


def reader(net: Network, board: Board, *, grant: str = "", limit: int = 100) -> Reader:
    if not (
        grant
        and board.enabled
        and board.verification == "official"
        and board.collection == "direct"
        and board.restrictions == grant
        and grant.startswith("written-grant:")
        and len(grant) > 14
    ):
        raise PermissionError("Direct research access disabled")
    provider = board.provider
    url = HOSTS[provider].format(board.board)

    def read(cursor: str) -> Page:
        offset = int(cursor or 0)
        raw = net.get(
            url + (f"&skip={offset}&limit={limit}" if provider == "lever" else "")
        )
        items = raw if provider == "lever" else raw["jobs"]
        if not isinstance(items, list):
            raise TypeError("Invalid job list")
        rows = []
        for j in items:
            if not isinstance(j, dict) or not j.get("id"):
                raise ValueError("Invalid job")
            if provider == "ashby" and j.get("isListed") is not True:
                continue
            parts = []
            if provider == "lever":
                where = j["categories"]["location"]
                locs = j["categories"].get("allLocations") or [where]
                country = j.get("country")
                sal = j.get("salaryRange") or {}
                if sal:
                    parts.append(
                        {
                            "minimum": sal.get("min"),
                            "maximum": sal.get("max"),
                            "period": sal.get("interval"),
                            "currency": sal.get("currency"),
                            "kind": "salary",
                        }
                    )
                posted = None
                link = j["hostedUrl"]
            elif provider == "greenhouse":
                locs = [j["location"]["name"]]
                country = None
                for item in j.get("pay_input_ranges") or []:
                    parts.append(
                        {
                            "minimum": item["min_cents"] / 100,
                            "maximum": item["max_cents"] / 100,
                            "currency": item["currency_type"],
                            "tier": item.get("title"),
                            "kind": "salary",
                        }
                    )
                posted = j.get("first_published")
                link = j["absolute_url"]
            else:
                locs = [
                    j["location"],
                    *[s["location"] for s in j.get("secondaryLocations", [])],
                ]
                country = (
                    j.get("address", {}).get("postalAddress", {}).get("addressCountry")
                )
                for tier in (j.get("compensation") or {}).get("compensationTiers", []):
                    for x in tier.get("components", []):
                        parts.append(
                            {
                                "minimum": x.get("minValue"),
                                "maximum": x.get("maxValue"),
                                "currency": x.get("currencyCode"),
                                "period": str(x.get("interval", "")).removeprefix("1 "),
                                "tier": tier.get("title"),
                                "kind": x["compensationType"].lower(),
                            }
                        )
                posted = j.get("publishedAt")
                link = j["jobUrl"]
            if not isinstance(locs, list) or not all(isinstance(x, str) for x in locs):
                raise ValueError("Invalid locations")
            title = j["text" if provider == "lever" else "title"]
            if not isinstance(title, str) or not title.strip():
                raise ValueError("Missing title")
            rows.append(
                {
                    "ats_id": str(j["id"]),
                    "title": title,
                    "location": "; ".join(locs),
                    "country_iso": country,
                    "url": link,
                    "posted_at": posted,
                    "workplace_type": j.get("workplaceType"),
                    "is_remote": j.get("isRemote"),
                    "components": parts,
                    "description": j.get("descriptionPlain")
                    or j.get("descriptionHtml")
                    or j.get("content")
                    or "",
                }
            )
        return rows, str(offset + len(items)) if provider == "lever" and len(
            items
        ) == limit else ""

    return read
