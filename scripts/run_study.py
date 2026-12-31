"""Generate candidate aggregates for review without changing the API release."""

import json
from hashlib import sha256
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from skillpulse.db.connection import connect
from skillpulse.statistics.models import Row
from skillpulse.statistics.study import run


def plot(model: Row, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(9, 5), layout="constrained")
    ax.axvline(0, color="#8795a2", ls="--")
    for i, r in enumerate(model["estimates"]):
        ax.plot(r["ci95_pct"], [i, i], color="#127a79", lw=2)
        ax.scatter(r["association_pct"], i, color="#163555", s=45, zorder=3)
    ax.set_yticks(
        range(len(model["estimates"])), [r["skill"] for r in model["estimates"]]
    )
    ax.invert_yaxis()
    ax.set_xlabel(
        f"Adjusted association (%) with pointwise 95% intervals ({model['covariance']})"
    )
    ax.set_title(
        f"Federal data scientist postings • advertised midpoint • n = {model['n']}",
        loc="left",
        pad=18,
    )
    ax.spines[["top", "right", "left"]].set_visible(False)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main() -> None:
    engine = connect()
    try:
        result = run(engine)
    finally:
        engine.dispose()
    out = Path("reports/phase5")
    out.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(result, allow_nan=False, indent=2, sort_keys=True).encode()
    (out / "results.json").write_bytes(payload)
    print(sha256(payload).hexdigest())
    model = result["salary"]
    if model["estimates"]:
        table = pd.json_normalize(model["estimates"])
        table[["lower_pct", "upper_pct"]] = table.pop("ci95_pct").tolist()
        table.to_csv(out / "regression.csv", index=False)
        plot(model, out / "coefficients.png")
    else:
        for filename in ("regression.csv", "coefficients.png"):
            (out / filename).unlink(missing_ok=True)
        print(model["reason"])


if __name__ == "__main__":
    main()
