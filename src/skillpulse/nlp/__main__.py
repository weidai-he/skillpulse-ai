import argparse
import json
import os
from pathlib import Path

from skillpulse.db.connection import connect
from skillpulse.nlp.batch import prepare, process
from skillpulse.nlp.engine import Extractor, Rules
from skillpulse.nlp.evaluation import annotate, evaluate, fixtures
from skillpulse.nlp.providers import LLM, OpenAI, Transformer


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument(
        "action", choices=["fixtures", "prepare", "extract", "annotate", "evaluate"]
    )
    p.add_argument("--dataset", required=True)
    p.add_argument("--origin", choices=["real", "synthetic"], required=True)
    p.add_argument("--method", choices=["rules", "transformer", "llm"], default="rules")
    p.add_argument("--model")
    p.add_argument("--annotations", type=Path)
    p.add_argument("--fetch-federal", action="store_true")
    p.add_argument("--retry-failed", action="store_true")
    p.add_argument("--limit", type=int, default=100)
    p.add_argument("--rates", type=float, nargs=2)
    a = p.parse_args()
    demo = a.origin == "synthetic"
    if a.limit < 1 or a.rates and min(a.rates) < 0:
        p.error("Invalid limit or prices")
    engine = connect()
    try:
        if a.action in {"fixtures", "prepare"}:
            if a.action == "fixtures":
                if not demo:
                    p.error("Synthetic origin required")
                fixtures(engine, a.dataset)
            print(json.dumps(prepare(engine, a.dataset, demo, a.fetch_federal)))
        elif a.action == "annotate":
            if not a.annotations:
                p.error("Provide a new --annotations path")
            annotate(engine, a.dataset, demo, a.annotations)
        elif a.action == "evaluate":
            print(
                json.dumps(evaluate(engine, a.dataset, demo, a.annotations), indent=2)
            )
        else:
            method: Extractor
            if a.method == "rules":
                method = Rules()
            elif a.method == "transformer" and a.model:
                method = Transformer(Path(a.model))
            elif a.method == "llm" and a.model:
                if not demo and os.getenv("SKILLPULSE_ALLOW_EXTERNAL_TEXT") != "yes":
                    p.error("Real text transmission requires separate permission")
                method = LLM(OpenAI(a.model), tuple(a.rates) if a.rates else None)
            else:
                p.error("Supply --model")
            stats = process(engine, a.dataset, demo, method, a.limit, a.retry_failed)
            print(json.dumps({"version": method.version, **stats}))
            return int(bool(stats.get("failed")))
    finally:
        engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
