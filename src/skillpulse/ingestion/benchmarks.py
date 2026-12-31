"""Taxonomy, CPI and wage series are never treated as advertisements."""

import io
import json
import re
import zipfile
from decimal import Decimal

import polars as pl

from skillpulse.ingestion.sources import Fetch, Row

ONET = (
    "https://www.onetcenter.org/dl_files/database/db_31_1_excel/Occupation%20Data.xlsx"
)
CPI = "CUUR0000SA0"


def cpi(fetch: Fetch) -> list[Row]:
    r = json.loads(fetch("https://api.bls.gov/publicAPI/v1/timeseries/data/" + CPI))
    if r.get("status") != "REQUEST_SUCCEEDED" or not r["Results"]["series"]:
        raise ValueError("CPI retrieval failed")
    series = r["Results"]["series"][0]
    if series["seriesID"] != CPI:
        raise ValueError("Unexpected series")
    rows = []
    for item in series["data"]:
        if re.fullmatch("M(0[1-9]|1[0-2])", item["period"]):
            value = None if item["value"] == "-" else Decimal(item["value"])
            if value is not None and (not value.is_finite() or value <= 0):
                raise ValueError("Invalid CPI")
            rows.append(
                {
                    "series": CPI,
                    "period": item["year"] + "-" + item["period"][1:],
                    "payload": {**item, "index": str(value) if value else None},
                }
            )
    return rows


def workbook(data: bytes) -> pl.DataFrame:
    if data.startswith(b"PK"):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            files = [i for i in z.infolist() if i.filename.lower().endswith(".xlsx")]
            if files:
                if len(files) != 1 or files[0].file_size > 64 * 1024**2:
                    raise ValueError("Expected a single national workbook")
                data = z.read(files[0])
        return pl.read_excel(io.BytesIO(data), sheet_id=1, infer_schema_length=None)
    return pl.read_csv(
        data,
        infer_schema=False,
        separator="\t" if b"\t" in data.splitlines()[0] else ",",
    )


def onet(data: bytes, release: str) -> list[Row]:
    rows = []
    for r in workbook(data).to_dicts():
        code = r["O*NET-SOC Code"]
        if not re.fullmatch(r"\d\d-\d{4}\.\d\d", code) or not r["Title"]:
            raise ValueError("Invalid O*NET occupation")
        rows.append(
            {
                "series": code,
                "period": release,
                "payload": {"soc": code[:7], "title": r["Title"]},
            }
        )
    return rows


def oews(data: bytes, release: str) -> list[Row]:
    rows = []
    for row in workbook(data).to_dicts():
        r = {k.upper(): v for k, v in row.items()}
        if (
            str(r["AREA"]) not in {"99", "0000000", "0"}
            or r.get("AREA_TITLE") != "U.S."
            and r.get("AREA_TITLE") != "United States"
        ):
            raise ValueError("Expected national OEWS data")
        if r.get("O_GROUP") != "detailed":
            continue
        raw = r["A_MEDIAN"]
        wage = (
            None
            if raw in (None, "*", "#", "**", "~", "-", "")
            else Decimal(str(raw).replace(",", ""))
        )
        if wage is not None and (not wage.is_finite() or wage <= 0):
            raise ValueError("Invalid wage")
        rows.append(
            {
                "series": r["OCC_CODE"],
                "period": release,
                "payload": {
                    "title": r["OCC_TITLE"],
                    "median_annual_usd": str(wage) if wage else None,
                    "original": raw,
                },
            }
        )
    return rows
