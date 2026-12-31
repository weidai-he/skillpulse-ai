"""SHAP in USD for the validation-selected estimator."""

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap

from skillpulse.ml.data import FEATURES, Row


def explain(bundle: Row, x: pd.DataFrame) -> Any:
    pipe = bundle["models"][bundle["selected"]]
    encoder = pipe["encode"]
    matrix = encoder.transform(x[FEATURES])
    model = pipe["model"]
    names = encoder.get_feature_names_out().tolist()
    if bundle["selected"] in ("forest", "xgb"):
        explainer = shap.TreeExplainer(model, feature_names=names)
    else:
        explainer = shap.LinearExplainer(
            model, bundle["background"], feature_names=names
        )
    values = explainer(matrix)
    np.testing.assert_allclose(
        values.base_values + values.values.sum(axis=1),
        pipe.predict(x[FEATURES]),
        atol=0.1,
        rtol=1e-5,
    )
    return values


def plots(bundle: Row, test: pd.DataFrame, out: Path) -> Row:
    values = explain(bundle, test)
    importance = np.abs(values.values).mean(axis=0)
    idx = int(importance.argmax())
    for name in ("global", "local", "dependence"):
        fig, ax = plt.subplots(figsize=(9, 5.5), layout="constrained")
        labels = [
            s.replace("infrequent_sklearn", "other").replace("_", " ")
            if "_" in s
            else s
            for s in values.feature_names
        ]
        title = f"Mean absolute contribution across {len(test)} held-out ads"
        if name in ("global", "local"):
            vec = importance if name == "global" else values.values[0]
            order = np.argsort(-np.abs(vec))[:10]
            keys = [labels[i] for i in order]
            amounts = list(vec[order])
            if name == "local":
                keys.append("Remaining features")
                amounts.append(vec.sum() - sum(amounts))
                ref = values.base_values[0]
                title = f"First held-out ad    /    Reference ${ref:,.0f}    /    Prediction ${ref + vec.sum():,.0f}"
            bars = ax.barh(
                keys,
                amounts,
                color=["#16776f" if v >= 0 else "#b3482d" for v in amounts],
            )
            ax.bar_label(bars, labels=[f"{v:,.0f}" for v in amounts], padding=5)
            ax.invert_yaxis()
            ax.axvline(0, c="#555", lw=0.8)
            ax.margins(x=0.18)
            ax.set_xlabel("SHAP contribution (USD)")
        else:
            title = "Dependence of the leading feature"
            label = values.feature_names[idx]
            x = test[label].to_numpy() if label in FEATURES else values.data[:, idx]
            ax.scatter(x, values.values[:, idx], color="#16776f", alpha=0.65)
            ax.set_xticks(sorted(set(x)))
            ax.set_xlabel(labels[idx] + " indicator")
            ax.set_ylabel("SHAP contribution (USD)")
        ax.spines[["top", "left", "right"]].set_visible(False)
        ax.set_title(title, loc="left", pad=12, parse_math=False)
        fig.suptitle(
            f"{bundle['selected'].upper()}   /   Advertised salary midpoint   /   {bundle['target']}",
            fontweight="bold",
        )
        plt.savefig(out / f"{name}.png", bbox_inches="tight", dpi=140)
        plt.close("all")
    return dict(zip(values.feature_names, importance.tolist(), strict=True))
