"""Prespecified linear models for observed advertised ranges."""

import warnings
from typing import Any

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.diagnostic import het_breuschpagan
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.stattools import jarque_bera

type Row = dict[str, Any]
MIN_N = 150
MIN_ARM = 20
MIN_CLUSTERS = 30


def design(
    df: pd.DataFrame, skills: list[str]
) -> tuple[pd.DataFrame, dict[str, str], list[str]]:
    x = pd.DataFrame({"intercept": np.ones(len(df))}, index=df.index)
    dropped = []
    for name in [
        "half",
        "role",
        "source",
        "region",
        "seniority",
        "mode",
        "degree",
        "duration",
    ]:
        v = df[name].astype(str)
        if v.nunique() < 2 or v.value_counts().min() < 10:
            dropped.append(name)
            continue
        for level in sorted(v.unique())[1:]:
            x[name + "=" + level] = (v == level).astype(float)
    for name in ["log_words", "structured_years"]:
        if df[name].notna().all() and df[name].nunique() > 1:
            x[name] = df[name]
        else:
            dropped.append(name)
    rejected = {}
    for name in skills:
        v = df[name].astype(float)
        if min(v.sum(), len(v) - v.sum()) < MIN_ARM:
            rejected[name] = "fewer than 20 per arm"
        elif any(df.loc[v == a, "employer"].nunique() < 5 for a in (0, 1)):
            rejected[name] = "fewer than five employer labels in one arm"
        else:
            x[name] = v
    return x, rejected, dropped


def fit(df: pd.DataFrame, skills: list[str]) -> Row:
    x, rejected, dropped = design(df, skills)
    n, p = x.shape
    included = [s for s in skills if s not in rejected]
    g = df.employer.nunique()
    out: Row = {
        "n": n,
        "employers": g,
        "parameters": p,
        "controls_omitted": dropped,
        "excluded": rejected,
        "status": "suppressed",
        "estimates": [],
    }
    if n < max(MIN_N, 10 * p) or not included:
        out["reason"] = "Insufficient rows per parameter or eligible skills"
        return out
    if np.linalg.matrix_rank(x.values) < p:
        out["reason"] = "Rank deficient"
        return out
    vif = {
        k: float(variance_inflation_factor(x.values, i))
        for i, k in enumerate(x.columns)
        if i
    }
    out["vif"] = vif
    if max(vif.values()) > 10:
        out["reason"] = "VIF exceeds 10"
        return out
    y = np.log(df.mid.to_numpy(dtype=float))
    base = sm.OLS(y, x).fit()
    influence = base.get_influence()
    hat = influence.hat_matrix_diag
    if max(hat) > 0.5 or np.std(base.resid) < 1e-10:
        out["reason"] = "Excessive leverage or degenerate residuals"
        return out
    hc = base.get_robustcov_results(cov_type="HC3", use_t=True)
    clustered = g >= MIN_CLUSTERS and df.employer.value_counts().max() <= n / 4
    main = (
        base.get_robustcov_results(
            cov_type="cluster",
            groups=pd.factorize(df.employer)[0],
            use_correction=True,
            df_correction=True,
            use_t=True,
        )
        if clustered
        else hc
    )
    idx = [x.columns.get_loc(k) for k in included]
    if not np.all(np.isfinite(main.pvalues[idx])) or np.any(main.bse[idx] <= 0):
        out["reason"] = "Unstable covariance"
        return out
    adjusted = multipletests(main.pvalues[idx], method="fdr_bh")[1]
    out.update(
        status="exploratory",
        covariance="employer cluster" if clustered else "HC3",
        controls=[v for v in x.columns if v not in included],
        diagnostics={
            "breusch_pagan_p": float(het_breuschpagan(base.resid, x.values)[1]),
            "jarque_bera_p": float(jarque_bera(base.resid)[1]),
            "max_leverage": float(max(hat)),
            "cook_above_4_over_n": int((influence.cooks_distance[0] > 4 / n).sum()),
            "adjusted_r_squared": float(base.rsquared_adj),
        },
    )
    sensitivity = {
        k: sm.OLS(np.log(df[k].to_numpy(dtype=float)), x).fit().params
        for k in ("low", "high")
    }
    if n >= max(300, 20 * p) and all(
        min(df[k].sum(), n - df[k].sum()) >= 40 for k in included
    ):
        with warnings.catch_warnings(record=True) as issues:
            median = sm.QuantReg(y, x).fit(q=0.5, max_iter=5000)
        if not issues and np.isfinite(median.params).all():
            sensitivity["median"] = median.params
    for k, i, q in zip(included, idx, adjusted, strict=True):
        low, high = main.conf_int()[i]
        out["estimates"].append(
            {
                "skill": k,
                "with": int(df[k].sum()),
                "without": int(n - df[k].sum()),
                "beta": float(main.params[i]),
                "se": float(main.bse[i]),
                "hc3_se": float(hc.bse[i]),
                "association_pct": float(100 * np.expm1(main.params[i])),
                "ci95_pct": [float(100 * np.expm1(v)) for v in (low, high)],
                "p": float(main.pvalues[i]),
                "bh_q": float(q),
                "sensitivity_pct": {
                    label: float(100 * np.expm1(values[k]))
                    for label, values in sensitivity.items()
                },
            }
        )
    return out
