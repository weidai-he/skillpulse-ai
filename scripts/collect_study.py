"""Retrieve the same public federal series in eight non-overlapping quarters."""

from calendar import monthrange
from datetime import date

from skillpulse.db.connection import connect
from skillpulse.ingestion.pipeline import ingest, report
from skillpulse.ingestion.sources import Client, historic
from skillpulse.nlp.batch import prepare, process
from skillpulse.nlp.engine import Rules

DATASET = "federal-1560-2024-25"


def main() -> None:
    engine = connect()
    client = Client()
    for year in (2024, 2025):
        for month in (1, 4, 7, 10):
            start = date(year, month, 1).isoformat()
            end = date(year, month + 2, monthrange(year, month + 2)[1]).isoformat()
            params = {"series": "1560", "start": start, "end": end}
            ingest(
                engine,
                historic(client, **params),
                source="usajobs",
                dataset=DATASET,
                synthetic=False,
                snapshot=start,
                parameters=params,
            )
            print(start, report(engine, DATASET, False)["statuses"], flush=True)
    print(prepare(engine, DATASET, False, True), flush=True)
    print(process(engine, DATASET, False, Rules(), limit=10000, retry_failed=True))
    engine.dispose()


if __name__ == "__main__":
    main()
