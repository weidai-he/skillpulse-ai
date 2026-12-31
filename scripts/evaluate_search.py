"""End-to-end top-five retrieval against tags or complete reviewed judgments."""

import argparse
import json
import math
from pathlib import Path
from statistics import mean, median
from time import perf_counter

from sqlalchemy import select

from skillpulse.ai.search import Filters, Row, Search, provenance, retrieve
from skillpulse.ai.store import docs, tags
from skillpulse.db.connection import connect


def metrics(keys: list[str], truth: set[str], k: int = 5) -> Row:
    positions = [i for i, key in enumerate(keys[:k], 1) if key in truth]

    def discount(i: int) -> float:
        return 1 / math.log2(i + 1)

    return {
        "precision": len(positions) / k,
        "recall": len(positions) / len(truth),
        "rr": 1 / positions[0] if positions else 0.0,
        "ndcg": sum(map(discount, positions))
        / sum(map(discount, range(1, min(k, len(truth)) + 1))),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reviewed", type=Path)
    parser.add_argument("--prepare-review", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    reviewed = json.loads(args.reviewed.read_text()) if args.reviewed else {}
    queries = json.loads(Path("tests/fixtures/retrieval.json").read_text())
    engine = connect()
    results: Row = {}
    with engine.connect() as c:
        context = provenance(c, Filters())
        corpus = set(c.scalars(select(docs.c.key).where(Filters().where())))
        if args.prepare_review:
            with args.out.open("x", encoding="utf8") as output:
                json.dump(
                    {
                        "snapshot": context["snapshot"],
                        "labels": {
                            q: dict.fromkeys(sorted(corpus)) for q, _ in queries
                        },
                    },
                    output,
                    indent=2,
                )
            return
        if args.reviewed and reviewed["snapshot"] != context["snapshot"]:
            raise ValueError("Stale review")
        for query, skill in queries:
            if args.reviewed:
                labels = reviewed["labels"][query]
                if set(labels) != corpus or any(
                    type(x) is not bool for x in labels.values()
                ):
                    raise ValueError("Review every document")
                truth = {k for k, v in labels.items() if v}
            else:
                truth = (
                    set(c.scalars(select(tags.c.doc).where(tags.c.skill == skill)))
                    & corpus
                )
            if not truth:
                raise ValueError(f"No positive for {query}")
            for method in ("lexical", "vector", "hybrid"):
                q = Search(query=query, method=method)
                start = perf_counter()
                hits = retrieve(c, q)
                elapsed = (perf_counter() - start) * 1000
                keys = [h["key"] for h in hits]
                results.setdefault(method, []).append(
                    {
                        "query": query,
                        "keys": keys,
                        "relevant": len(truth),
                        "ms": elapsed,
                        **metrics(keys, truth),
                    }
                )
    summary = {
        k: {
            metric: mean(r[metric] for r in rows)
            for metric in ("precision", "recall", "rr", "ndcg")
        }
        | {
            "median_ms": median(r["ms"] for r in rows),
            "mean_ms": mean(r["ms"] for r in rows),
        }
        for k, rows in results.items()
    }
    print(summary)
    args.out.write_text(
        json.dumps(
            {
                "context": context,
                "backend": engine.dialect.name,
                "judgments": "human" if args.reviewed else "automated NLP tag proxy",
                "k": 5,
                "summary": summary,
                "details": results,
            },
            indent=2,
        ),
        encoding="utf8",
    )


if __name__ == "__main__":
    main()
