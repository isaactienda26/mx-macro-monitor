"""
P01 · Output gap and an inertial Taylor rule for Mexico.

Steps
  1. Potential GDP from INEGI's seasonally adjusted quarterly GDP (log level x 100, 1993Q1 onward):
       * Hodrick-Prescott filter, lambda = 1,600 (two-sided);
       * Hamilton (2018) regression filter, h = 8, p = 4: y(t) on a constant and y(t-8) ... y(t-11);
         the output gap is the residual.
  2. Inertial Taylor rule, quarterly averages, 2005Q1 to the latest quarter, OLS with Newey-West (HAC)
     standard errors (4 lags):
         i(t) = c + rho * i(t-1) + b_pi * (pi(t) - 3) + b_y * gap(t) + e(t)
     Long-run (steady-state) responses: alpha = c/(1-rho), beta = b_pi/(1-rho), gamma = b_y/(1-rho),
     standard errors by the delta method.
  3. Implied rates
       * fitted (one step ahead, keeps the observed lag): c + rho*i(t-1) + b_pi*pi_gap + b_y*gap
       * rule-prescribed (no smoothing): alpha + beta*pi_gap + gamma*gap
     Observed target rate vs the prescribed rate with a +/-50 bp band.
  4. Robustness: HP vs Hamilton gap; headline vs core inflation vs 12-month expectations (Banxico survey,
     median); excluding the pandemic quarters 2020Q2-2021Q1 (impulse dummies).
  5. Peers: ex post real policy rate (policy rate minus CPI y/y, BIS) for Mexico, Brazil, Chile,
     Colombia and Peru.

Usage:  python src/model.py      (reads ../data, writes ../output/results.json and ../output/tables/)
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.filters.hp_filter import hpfilter

HERE = Path(__file__).resolve().parents[1]
DATA, OUT = HERE / "data", HERE / "output"
TARGET = 3.0                     # Banxico's inflation target (%)
NEUTRAL_REAL = (1.8, 3.6)        # Banxico, Informe Trimestral abr-jun 2024, Recuadro 7
START, BAND_BP, HAC_LAGS = "2005Q1", 50, 4
COVID = ["2020Q2", "2020Q3", "2020Q4", "2021Q1"]
TODAY = pd.Timestamp.today().normalize()


# --- data -------------------------------------------------------------------------------------
def load() -> dict:
    gdp = pd.read_csv(DATA / "inegi_gdp_sa_quarterly.csv")
    gdp.index = pd.PeriodIndex(gdp["quarter"], freq="Q")
    y = 100 * np.log(gdp["gdp_sa_mxn_mn_2018"])

    sie = pd.read_csv(DATA / "banxico_sie.csv", parse_dates=["date"])
    sie = sie[sie["date"] <= TODAY]
    sie["key"] = sie["series"].str.split().str[1]
    monthly = sie[sie["key"] != "target_rate"].pivot_table(index="date", columns="key", values="value")

    bis = pd.read_csv(DATA / "bis_policy_rates_daily.csv", parse_dates=["TIME_PERIOD"])
    bis = bis[bis["TIME_PERIOD"] <= TODAY]
    cpi = pd.read_csv(DATA / "bis_cpi_yoy_monthly.csv")
    mx_rate = bis[bis["REF_AREA"] == "MX"].set_index("TIME_PERIOD")["OBS_VALUE"].sort_index()

    tgt = sie[sie["key"] == "target_rate"].set_index("date")["value"].sort_index()
    # Policy rate: Banxico target rate (SIE SF61745) from 21-Jan-2008; before that, the bank funding rate as
    # compiled by the BIS from Banco de México (WS_CBPOL). Both are daily; quarterly averages are used.
    mx_rate = pd.concat([mx_rate[mx_rate.index < tgt.index[0]], tgt])
    return {"y": y, "monthly": monthly, "mx_rate": mx_rate, "target": tgt, "bis": bis, "cpi": cpi}


def to_q(s: pd.Series, min_months: int = 3) -> pd.Series:
    """Quarterly average; a quarter counts only if it has min_months monthly observations (daily: any day)."""
    s = s.dropna()
    q = s.groupby(s.index.to_period("Q")).mean()
    if s.index.inferred_freq is None and len(s) > 400:      # daily
        return q
    n = s.groupby(s.index.to_period("Q")).size()
    return q[n >= min_months]


# --- filters ----------------------------------------------------------------------------------
def hp_gap(y: pd.Series, lam: float = 1600) -> tuple[pd.Series, pd.Series]:
    cycle, trend = hpfilter(y, lamb=lam)
    return cycle, trend


def hamilton_gap(y: pd.Series, h: int = 8, p: int = 4) -> tuple[pd.Series, pd.Series]:
    X = pd.concat({f"L{h + k}": y.shift(h + k) for k in range(p)}, axis=1)
    df = pd.concat([y.rename("y"), X], axis=1).dropna()
    res = sm.OLS(df["y"], sm.add_constant(df.drop(columns="y"))).fit()
    return res.resid, res.fittedvalues


# --- Taylor rule ------------------------------------------------------------------------------
def taylor(i: pd.Series, pi: pd.Series, gap: pd.Series, covid: bool = False) -> dict:
    df = pd.concat({"i": i, "i_lag": i.shift(1), "pi_gap": pi - TARGET, "gap": gap}, axis=1)
    df = df.loc[START:].dropna()
    X = df[["i_lag", "pi_gap", "gap"]].copy()
    if covid:
        for q in COVID:
            X[f"d{q}"] = (df.index == pd.Period(q, "Q")).astype(float)
    X = sm.add_constant(X)
    res = sm.OLS(df["i"], X).fit(cov_type="HAC", cov_kwds={"maxlags": HAC_LAGS})
    b, V = res.params, res.cov_params()
    c, rho, bp, by = b["const"], b["i_lag"], b["pi_gap"], b["gap"]
    k = 1 - rho

    def lr(num: str) -> tuple[float, float]:
        val = b[num] / k
        g = pd.Series(0.0, index=b.index)
        g[num] = 1 / k
        g["i_lag"] = b[num] / k ** 2
        return float(val), float(np.sqrt(g @ V @ g))

    alpha, beta, gamma = lr("const"), lr("pi_gap"), lr("gap")
    fitted = res.fittedvalues
    if covid:
        fitted = fitted - sum(b[f"d{q}"] * X[f"d{q}"] for q in COVID)
    prescribed = alpha[0] + beta[0] * df["pi_gap"] + gamma[0] * df["gap"]
    dist_bp = (df["i"] - prescribed) * 100
    return {
        "res": res, "df": df, "fitted": fitted, "prescribed": prescribed, "dist_bp": dist_bp,
        "summary": {
            "n_obs": int(res.nobs), "sample": f"{df.index[0]}–{df.index[-1]}",
            "const": round(c, 3), "rho": round(rho, 3), "rho_se": round(float(res.bse["i_lag"]), 3),
            "b_pi": round(bp, 3), "b_pi_se": round(float(res.bse["pi_gap"]), 3),
            "b_y": round(by, 3), "b_y_se": round(float(res.bse["gap"]), 3),
            "alpha_lr": round(alpha[0], 2), "alpha_lr_se": round(alpha[1], 2),
            "beta_lr": round(beta[0], 2), "beta_lr_se": round(beta[1], 2),
            "gamma_lr": round(gamma[0], 2), "gamma_lr_se": round(gamma[1], 2),
            "implied_neutral_real": round(alpha[0] - TARGET, 2),
            "r2": round(float(res.rsquared), 3), "rmse_pp": round(float(np.sqrt(res.mse_resid)), 3),
            "latest_quarter": str(df.index[-1]),
            "latest_observed": round(float(df["i"].iloc[-1]), 2),
            "latest_fitted": round(float(fitted.iloc[-1]), 2),
            "latest_prescribed": round(float(prescribed.iloc[-1]), 2),
            "latest_dist_prescribed_bp": int(round(float(dist_bp.iloc[-1]))),
            "latest_dist_fitted_bp": int(round(float((df["i"].iloc[-1] - fitted.iloc[-1]) * 100))),
            "share_prescribed_within_band": round(float((dist_bp.abs() <= BAND_BP).mean()), 3),
            "share_fitted_within_band": round(float(((df["i"] - fitted).abs() * 100 <= BAND_BP).mean()), 3),
            "latest_pi_gap": round(float(df["pi_gap"].iloc[-1]), 2),
            "latest_gap": round(float(df["gap"].iloc[-1]), 2),
        },
    }


# --- peers ------------------------------------------------------------------------------------
def peers(bis: pd.DataFrame, cpi: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for a in ["MX", "BR", "CL", "CO", "PE"]:
        r = bis[bis["REF_AREA"] == a].sort_values("TIME_PERIOD").iloc[-1]
        c = cpi[cpi["REF_AREA"] == a].sort_values("TIME_PERIOD").iloc[-1]
        rows.append({"area": a, "policy_rate": round(float(r["OBS_VALUE"]), 2), "rate_date": str(r["TIME_PERIOD"].date()),
                     "cpi_yoy": round(float(c["OBS_VALUE"]), 2), "cpi_month": str(c["TIME_PERIOD"]),
                     "real_ex_post": round(float(r["OBS_VALUE"]) - float(c["OBS_VALUE"]), 2)})
    return pd.DataFrame(rows).sort_values("real_ex_post", ascending=False)


def main() -> dict:
    d = load()
    y = d["y"]
    hp_c, hp_t = hp_gap(y)
    ha_c, ha_t = hamilton_gap(y)
    m = d["monthly"]
    i = to_q(d["mx_rate"])
    infl = {"headline": to_q(m["inflation_yoy"]), "core": to_q(m["core_yoy"]),
            "expectations": to_q(m["exp12m_median"], min_months=2)}  # SIE has no December survey since 2020
    gaps = {"hp": hp_c, "hamilton": ha_c}

    runs = {}
    for g in gaps:
        for p in infl:
            runs[f"{g}_{p}"] = taylor(i, infl[p], gaps[g])
    runs["hp_headline_covid"] = taylor(i, infl["headline"], gaps["hp"], covid=True)
    runs["hamilton_headline_covid"] = taylor(i, infl["headline"], gaps["hamilton"], covid=True)
    base = runs["hp_headline"]

    (OUT / "tables").mkdir(parents=True, exist_ok=True)
    gap_tbl = pd.DataFrame({"log_gdp_x100": y, "hp_trend": hp_t, "hp_gap": hp_c, "hamilton_trend": ha_t,
                            "hamilton_gap": ha_c})
    gap_tbl.index = gap_tbl.index.astype(str)
    gap_tbl.round(4).to_csv(OUT / "tables" / "output_gap.csv", index_label="quarter")

    rule = pd.DataFrame({"observed": base["df"]["i"], "fitted": base["fitted"], "prescribed": base["prescribed"],
                         "dist_bp": base["dist_bp"], "pi_gap": base["df"]["pi_gap"], "gap_hp": base["df"]["gap"],
                         "prescribed_hamilton": runs["hamilton_headline"]["prescribed"]})
    rule.index = rule.index.astype(str)
    rule.round(4).to_csv(OUT / "tables" / "taylor_rule_baseline.csv", index_label="quarter")

    rob = pd.DataFrame({k: v["summary"] for k, v in runs.items()}).T
    rob.to_csv(OUT / "tables" / "robustness.csv", index_label="spec")
    with open(OUT / "tables" / "baseline_regression.txt", "w") as f:
        f.write(base["res"].summary().as_text())

    pr = peers(d["bis"], d["cpi"])
    pr.to_csv(OUT / "tables" / "peers_real_rate.csv", index=False)

    tgt = d["target"]
    results = {
        "generated": str(TODAY.date()),
        "gdp_last_quarter": str(y.index[-1]),
        "gap_latest": {"hp": round(float(hp_c.iloc[-1]), 4), "hamilton": round(float(ha_c.iloc[-1]), 4),
                       "quarter": str(y.index[-1])},
        "gap_prev": {"hp": round(float(hp_c.iloc[-2]), 4), "hamilton": round(float(ha_c.iloc[-2]), 4)},
        "gap_2020q2": {"hp": round(float(hp_c.loc["2020Q2"]), 4), "hamilton": round(float(ha_c.loc["2020Q2"]), 4)},
        "gdp_qoq_latest": round(float(y.iloc[-1] - y.iloc[-2]), 2),
        "inflation_q_latest": {k: round(float(v.iloc[-1]), 2) for k, v in infl.items()},
        "inflation_month_latest": {k: [str(m[c].dropna().index[-1].date()), round(float(m[c].dropna().iloc[-1]), 2)]
                                   for k, c in {"headline": "inflation_yoy", "core": "core_yoy",
                                                "expectations_median": "exp12m_median",
                                                "expectations_mean": "exp12m_mean"}.items()},
        "target_rate_today": [str(tgt.index[-1].date()), float(tgt.iloc[-1])],
        "neutral_real_banxico": NEUTRAL_REAL,
        "neutral_nominal_banxico": [NEUTRAL_REAL[0] + TARGET, NEUTRAL_REAL[1] + TARGET],
        "baseline": base["summary"],
        "robustness": {k: v["summary"] for k, v in runs.items()},
        "peers": pr.to_dict(orient="records"),
    }
    with open(OUT / "results.json", "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    return results


if __name__ == "__main__":
    r = main()
    print(json.dumps({k: r[k] for k in ("gap_latest", "inflation_q_latest", "target_rate_today", "baseline")}, indent=2))
    print(pd.DataFrame(r["robustness"]).T[["n_obs", "rho", "beta_lr", "gamma_lr", "alpha_lr", "latest_prescribed",
                                            "latest_dist_prescribed_bp", "latest_dist_fitted_bp", "share_fitted_within_band"]])
    print(pd.DataFrame(r["peers"]))
