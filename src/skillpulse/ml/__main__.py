"""Train a local frozen comparison, then separately score its temporal holdout."""

import argparse
import json
import os
from hashlib import sha256
from pathlib import Path

import joblib
import pandas as pd

from skillpulse.db.connection import connect
from skillpulse.ml.data import DATASET, FEATURES, Row, load, split, supported
from skillpulse.ml.models import CUTS, SEED, evaluate, train


def fingerprint(df: pd.DataFrame, meta: Row) -> str:
    return sha256((meta["snapshot"] + df.to_json(orient="split")).encode()).hexdigest()


def track(out: Path, bundle: Row, report: Row) -> None:
    os.environ["MLFLOW_DISABLE_AGENT_HINT"] = "1"
    import mlflow

    mlflow.set_tracking_uri("sqlite:///models/experiments.db")
    client = mlflow.MlflowClient()
    name = "salary-" + bundle["target"]
    existing = client.get_experiment_by_name(name)
    exp = (
        existing.experiment_id
        if existing
        else client.create_experiment(
            name, artifact_location=Path("mlruns").resolve().as_uri()
        )
    )
    for key, pipe in bundle["models"].items():
        with mlflow.start_run(experiment_id=exp, run_name=key):
            mlflow.log_params(
                {
                    "dataset_version": bundle["version"],
                    "seed": SEED,
                    "cuts": str(CUTS),
                    "selected": key == bundle["selected"],
                    "model": key,
                    **pipe["model"].get_params(),
                }
            )
            stats = bundle["scores"][key]
            for prefix, values in [
                ("validation", stats["validation"]),
                ("test", report["test"][key]),
            ]:
                mlflow.log_metrics(
                    {
                        f"{prefix}_{k}": v
                        for k, v in values.items()
                        if isinstance(v, (float, int))
                    }
                )
            mlflow.log_metrics(
                {f"fold_{i}_mae": v for i, v in enumerate(stats["cv_mae"])}
            )
            mlflow.log_dict(
                {"features": FEATURES, "cohort": bundle["meta"]}, "features.json"
            )
            path = out / f"{key}.joblib"
            joblib.dump(pipe, path)
            mlflow.log_artifact(str(path))
            mlflow.log_artifact(str(out / "evaluation.json"))
            if key == bundle["selected"]:
                for plot in out.glob("*.png"):
                    mlflow.log_artifact(str(plot))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["train", "evaluate"])
    parser.add_argument("--target", choices=["base", "proxy"], default="base")
    parser.add_argument("--dataset", default=DATASET)
    args = parser.parse_args()
    engine = connect()
    try:
        df, meta = load(engine, args.dataset, args.target)
    except (ValueError, LookupError) as exc:
        parser.error(str(exc))
    finally:
        engine.dispose()
    version = fingerprint(df, meta)
    out = Path("models") / args.target / version
    out.mkdir(parents=True, exist_ok=True)
    frozen = out / "frozen.joblib"
    if args.action == "train":
        bundle = train(df)
        bundle.update(target=args.target, version=version, meta=meta)
        a, b, _, _ = split(df, CUTS)
        pipe = bundle["models"][bundle["selected"]]
        bundle["background"] = pipe["encode"].transform(pd.concat([a, b])[FEATURES])
        joblib.dump(bundle, frozen)
        print(out, bundle["counts"], bundle["selected"])
        return
    if not frozen.exists():
        raise ValueError("Train this dataset version before evaluation")
    bundle = joblib.load(frozen)
    from skillpulse.ml.explain import plots

    report = evaluate(bundle, df)
    report.update(
        {
            k: bundle[k]
            for k in ("target", "version", "meta", "scores", "counts", "selected")
        }
    )
    test = split(df, CUTS)[-1]
    report["supported_test_rows"] = sum(
        supported(bundle, row) for row in test[FEATURES].to_dict("records")
    )
    report["importance"] = plots(bundle, test, out)
    report["beats_baselines"] = (
        min(report["test"][bundle["selected"]]["mae_savings"].values()) > 0
    )
    (out / "evaluation.json").write_text(
        json.dumps(report, indent=2, allow_nan=False), encoding="utf8"
    )
    bundle["validated_interval"] = bool(
        report["interval"] and report["interval"]["validated"]
    )
    bundle["beats_baselines"] = report["beats_baselines"]
    release = out / "review.joblib"
    joblib.dump(bundle, release)
    print(release, sha256(release.read_bytes()).hexdigest(), flush=True)
    track(out, bundle, report)


if __name__ == "__main__":
    main()
