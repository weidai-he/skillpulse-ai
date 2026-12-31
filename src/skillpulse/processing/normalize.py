"""Conservative rules for structured posting records."""

import re
from datetime import date
from decimal import Decimal
from typing import Any, Literal

import pycountry
from pydantic import BaseModel, ConfigDict, Field, model_validator

from skillpulse.db.schema import STATES

NAMES = [
    "Alabama",
    "Alaska",
    "Arizona",
    "Arkansas",
    "California",
    "Colorado",
    "Connecticut",
    "Delaware",
    "District of Columbia",
    "Florida",
    "Georgia",
    "Hawaii",
    "Idaho",
    "Illinois",
    "Indiana",
    "Iowa",
    "Kansas",
    "Kentucky",
    "Louisiana",
    "Maine",
    "Maryland",
    "Massachusetts",
    "Michigan",
    "Minnesota",
    "Mississippi",
    "Missouri",
    "Montana",
    "Nebraska",
    "Nevada",
    "New Hampshire",
    "New Jersey",
    "New Mexico",
    "New York",
    "North Carolina",
    "North Dakota",
    "Ohio",
    "Oklahoma",
    "Oregon",
    "Pennsylvania",
    "Rhode Island",
    "South Carolina",
    "South Dakota",
    "Tennessee",
    "Texas",
    "Utah",
    "Vermont",
    "Virginia",
    "Washington",
    "West Virginia",
    "Wisconsin",
    "Wyoming",
]
FIPS = [
    "01",
    "02",
    "04",
    "05",
    "06",
    "08",
    "09",
    "10",
    "11",
    "12",
    "13",
    "15",
    "16",
    "17",
    "18",
    "19",
    "20",
    "21",
    "22",
    "23",
    "24",
    "25",
    "26",
    "27",
    "28",
    "29",
    "30",
    "31",
    "32",
    "33",
    "34",
    "35",
    "36",
    "37",
    "38",
    "39",
    "40",
    "41",
    "42",
    "44",
    "45",
    "46",
    "47",
    "48",
    "49",
    "50",
    "51",
    "53",
    "54",
    "55",
    "56",
]
STATE = dict(zip((s.upper() for s in NAMES), STATES, strict=True))
STATE.update({"WASHINGTON DC": "DC", "WASHINGTON, DC": "DC"})
CODES = dict(zip(STATES, FIPS, strict=True))
US = {"US", "USA", "UNITED STATES", "UNITED STATES OF AMERICA"}
TERRITORIES = {
    "PR",
    "VI",
    "GU",
    "AS",
    "MP",
    "PUERTO RICO",
    "GUAM",
    "US VIRGIN ISLANDS",
    "AMERICAN SAMOA",
    "NORTHERN MARIANA ISLANDS",
}
RULES = {
    r"(?:business intelligence|bi) analyst": "Business Intelligence Analyst",
    r"(?:machine learning|ml) engineer": "Machine Learning Engineer",
    r"(?:ai|artificial intelligence|genai|generative ai) engineer": "AI Engineer",
    r"applied scientist": "Applied Scientist",
    r"research scientist": "Research Scientist",
    r"data scientist": "Data Scientist",
    r"data engineer": "Data Engineer",
    r"data analyst": "Data Analyst",
}
ONET = {"Data Scientist": "15-2051.00", "Business Intelligence Analyst": "15-2051.01"}


def words(value: str) -> str:
    return " ".join(re.findall(r"\w+", value.casefold().replace("_", " ")))


def classify(title: str) -> str | None:
    clean = words(title)
    roles = {role for rule, role in RULES.items() if re.search(rf"\b{rule}\b", clean)}
    return next(iter(roles)) if len(roles) == 1 else None


class Posting(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, allow_inf_nan=False)
    external_id: str = Field(min_length=1, max_length=300, coerce_numbers_to_str=True)
    title: str = Field(min_length=1, max_length=500)
    company: str = Field(min_length=1, max_length=500)
    description: str = Field(default="", max_length=100000)
    posted_on: date
    country: str = ""
    state: str = ""
    city: str = ""
    county_fips: str = Field(default="", pattern=r"^(?:\d{5})?$")
    mode: str = ""
    remote_us: bool | None = None
    is_synthetic: bool | None = None
    salary_min: Decimal | None = Field(None, gt=0, max_digits=14, decimal_places=2)
    salary_max: Decimal | None = Field(None, gt=0, max_digits=14, decimal_places=2)
    currency: str = ""
    period: str = ""
    basis: Literal["base", "total", "unknown"] = "unknown"
    salary_source: Literal["employer", "estimate", "unknown"] = "unknown"
    experience_years: float | None = Field(None, ge=0, le=100)
    requisition: str = ""
    url: str = ""

    @model_validator(mode="after")
    def ordered(self) -> "Posting":
        if self.salary_min and self.salary_max and self.salary_min > self.salary_max:
            raise ValueError("Reversed salary interval")
        return self


def geography(
    p: Posting, metros: dict[str, tuple[str, str]]
) -> tuple[str, dict[str, Any]]:
    country = p.country.upper().replace(".", "")
    raw = p.state.upper().replace(".", "")
    state = STATE.get(raw, raw)
    if country in TERRITORIES or raw in TERRITORIES:
        return "territory", {}
    if country not in US and country not in {
        "",
        "UNKNOWN",
        "N/A",
        "UNSPECIFIED",
        "MULTIPLE",
    }:
        try:
            code = pycountry.countries.lookup(
                "GB" if country == "UK" else country
            ).alpha_2
        except LookupError:
            return "ambiguous", {}
        if code == "US":
            return "ambiguous", {}
        return ("territory" if code in TERRITORIES else "international"), {}
    mode = words(p.mode)
    mode = {
        "on site": "onsite",
        "in office": "onsite",
        "work from home": "remote",
        "fully remote": "remote",
    }.get(mode, mode)
    remote_hint = re.search(
        r"\b(remote|work from home|wfh)\b", words(p.title + " " + p.city)
    )
    if mode in {"", "unknown"} and remote_hint:
        mode = "remote"
    if mode == "remote":
        if p.remote_us is not True or country not in US | {""}:
            return "ambiguous", {}
    elif (
        mode not in {"onsite", "hybrid", "", "unknown"}
        or country not in US
        or not state
        or remote_hint
    ):
        return "ambiguous", {}
    if (
        state
        and state not in STATES
        or p.county_fips
        and not p.county_fips.startswith(CODES.get(state, "!"))
    ):
        return "ambiguous", {}
    city = " ".join(p.city.title().split())
    msa, name = metros.get(p.county_fips, (None, None))
    return "verified", {
        "country": "US",
        "state": state or None,
        "state_fips": CODES.get(state),
        "city": city or None,
        "mode": mode or "unknown",
        "msa": msa,
        "msa_name": name,
    }


def compensation(p: Posting) -> dict[str, Any]:
    period = words(p.period).removeprefix("per ")
    unit = {
        "annually": "year",
        "yearly": "year",
        "annual": "year",
        "hourly": "hour",
        "monthly": "month",
        "weekly": "week",
        "bi weekly": "biweekly",
    }.get(period, period)
    factor = (
        {"year": 1, "month": 12, "week": 52, "biweekly": 26, "hour": 2080}.get(unit)
        if p.currency.upper() == "USD"
        else None
    )

    def annual(v: Decimal | None) -> str | None:
        return str(v * factor) if v and factor else None

    known = bool(factor and (p.salary_min or p.salary_max))
    return {
        "annual_min_usd": annual(p.salary_min),
        "annual_max_usd": annual(p.salary_max),
        "basis": p.basis,
        "source": p.salary_source,
        "currency": p.currency.upper() or None,
        "factor": factor,
        "unit": unit,
        "confidence": "high"
        if known and p.salary_source == "employer" and unit == "year"
        else "medium"
        if known and p.salary_source == "employer"
        else "low"
        if known
        else "unavailable",
    }
