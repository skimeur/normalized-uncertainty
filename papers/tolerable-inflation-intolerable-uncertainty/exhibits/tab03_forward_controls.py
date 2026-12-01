#!/usr/bin/env python3
"""Table 3 of the December 2026 version of *Tolerable Inflation, Intolerable Uncertainty*: forecasters look ahead.

Paper: Vansteenberghe, E. (2026), *Tolerable Inflation, Intolerable Uncertainty*,
working paper, Banque de France (``vansteenberghe2026tolerable``), Section 3.7,
Table 3 (``tab:forward``): "The survey arm with energy and past-volatility controls".

The average individual variance W_t of the ECB SPF (one year ahead, 109 rounds,
consensus in [-1, 5], rounds before 2026-04-01) on the two arms of the forecast
gap at 2% and on controls measured in, or over the twelve months ending in, the
survey's month:

* energy distance: |energy HICP inflation (y/y) - its 1999--2026 median| / 10;
* oil: the twelve-month mean of the monthly realized variance of daily Brent
  returns (log returns in per cent, squared and summed by month, / 100);
* headline and energy surprises: residuals of monthly autoregressions of the
  month-on-month log change (per cent) with month dummies, lag order 1--12 by
  BIC, squared and summed over twelve months (energy / 100).

OLS with HAC(4) standard errors and the small-sample correction. Column (5)
drops the rounds from June 2021 to December 2023. The notes' numbers (the energy
median, the correlations of the upper arm with the realized-variance controls,
the upper arm with the controls lagged one quarter) are computed here too.

Inputs:  the ECB-SPF round files; ECB Data Portal ``HICP.M.U2.Y.000000.4F0.INX``
         and ``HICP.M.U2.Y.NRGY00.4F0.INX`` (seasonally adjusted indices);
         FRED ``DCOILBRENTEU``.
Outputs: ``tables/tab03_forward_controls.tex``, ``results/tab03_forward_controls.{json,md}``.

Part of https://github.com/skimeur/normalized-uncertainty (MIT). If you use
this code, cite the paper above.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm

from nu_measures.exhibit import Exhibit, load_ecb_panel, load_ecb_series, load_fred

TRIM = (-1.0, 5.0)
MAX_DATE = pd.Timestamp("2026-04-01")
EPISODE = ("2021-06", "2023-12")
CONTROLS = ["energy_dist", "oil_rv_12m", "rv_headline_12m", "rv_energy_12m"]
SPECS = [("Arms only", []), ("Energy", ["energy_dist", "oil_rv_12m", "rv_energy_12m"]),
         ("Past realized variance", ["rv_headline_12m", "rv_energy_12m"]), ("All", CONTROLS),
         ("All, without 2021--23", CONTROLS)]
ROWS = [("up", r"Upper arm $b_+$"), ("dn", r"Lower arm $b_-$"),
        ("energy_dist", r"Energy inflation, distance from its median"), ("oil_rv_12m", r"Oil, realized variance (12 months)"),
        ("rv_headline_12m", r"Headline surprises, realized variance (12 months)"),
        ("rv_energy_12m", r"Energy surprises, realized variance (12 months)")]
#: Printed in the paper: upper arm and t by column, then the notes' numbers
PRINTED = {"up": [0.855, 1.191, 1.070, 1.095, 1.072], "t_up": [12.22, 5.93, 5.89, 5.41, 2.80],
           "n": [109, 108, 108, 108, 98], "median_energy": 2.46, "corr_headline": 0.89, "corr_energy": 0.91,
           "lagged_up": 0.83, "lagged_t": 8.0}


def yoy(p: pd.Series) -> pd.Series:
    return 100 * (p / p.shift(12) - 1)


def surprises(p: pd.Series, pmax: int = 12) -> pd.Series:
    """Residuals of the monthly AR with month dummies whose lag order (1..pmax) minimizes the BIC."""
    pi = 100 * np.log(p).diff().dropna()
    best = None
    for lags in range(1, pmax + 1):
        X = pd.concat([pi.shift(k) for k in range(1, lags + 1)], axis=1)
        X.columns = [f"l{k}" for k in range(1, lags + 1)]
        M = pd.get_dummies(pi.index.month, drop_first=True).astype(float)
        M.index, M.columns = pi.index, [f"m{c}" for c in M.columns]
        Z = pd.concat([pi.rename("y"), X, M], axis=1).dropna().iloc[pmax - lags:]
        m = sm.OLS(Z.y, sm.add_constant(Z.drop(columns="y"))).fit()
        if best is None or m.bic < best[0]:
            best = (m.bic, m.resid)
    return best[1]


def fit(y: pd.Series, X: pd.DataFrame, mask: pd.Series | None = None):
    Z = pd.concat([y.rename("y"), X], axis=1).dropna()
    if mask is not None:
        Z = Z[mask.reindex(Z.index).fillna(False).astype(bool)]
    m = sm.OLS(Z.y, sm.add_constant(Z.drop(columns="y"))).fit(cov_type="HAC", cov_kwds={"maxlags": 4, "use_correction": True})
    return m, len(Z)


def main() -> None:
    ex = Exhibit(__file__)
    d = load_ecb_panel().rename(columns={"Mean_spd": "M", "Variance_spd": "V"}).dropna(subset=["M", "V"])
    d = d[(d.V > 0) & (d.Date < MAX_DATE)]
    S = d.groupby("Date").agg(W=("V", "mean"), mu=("M", "mean"))
    S = S[S.mu.between(*TRIM)]
    S.index = pd.PeriodIndex(S.index, freq="M")
    S["up"], S["dn"] = (S.mu - 2).clip(lower=0), (2 - S.mu).clip(lower=0)

    PH = load_ecb_series("HICP.M.U2.Y.000000.4F0.INX")
    PE = load_ecb_series("HICP.M.U2.Y.NRGY00.4F0.INX")
    PE = PE[PE.index >= pd.Period("1997-01", freq="M")]
    eH, eE = surprises(PH), surprises(PE)
    lag_e = yoy(PE).shift(1)
    med_e = float(lag_e[lag_e.index >= pd.Period("1999-01", freq="M")].median())
    brent = load_fred("DCOILBRENTEU")
    r = 100 * np.log(brent).diff().dropna()
    brv = (r**2).groupby(r.index.to_period("M")).sum() / 100
    ctl = pd.DataFrame({"energy_dist": (yoy(PE) - med_e).abs() / 10, "oil_rv_12m": brv.rolling(12).mean(),
                        "rv_headline_12m": (eH**2).rolling(12).sum(), "rv_energy_12m": (eE**2).rolling(12).sum() / 100})
    SW = S.join(ctl)
    outside = pd.Series(~((SW.index >= pd.Period(EPISODE[0], freq="M")) & (SW.index <= pd.Period(EPISODE[1], freq="M"))),
                        index=SW.index)

    fits, res = [], {}
    for i, (name, cols) in enumerate(SPECS):
        m, n = fit(SW.W, SW[["dn", "up"] + cols], outside if i == 4 else None)
        fits.append((m, n))
        res[name] = {"n": n, "r2": float(m.rsquared), **{k: [float(m.params[k]), float(m.tvalues[k])] for k in ["up", "dn"] + cols}}
        ex.say(f"({i + 1}) {name:<24s} b+ {m.params['up']:.3f} (t {m.tvalues['up']:.2f})  b- {m.params['dn']:+.3f} "
               f"(t {m.tvalues['dn']:.2f})  R2 {m.rsquared:.3f}  n {n}")
    corr = SW[["up"] + CONTROLS].corr().loc["up"]
    lagged = S.join(ctl.shift(3))
    ml, _ = fit(lagged.W, lagged[["dn", "up"] + CONTROLS])
    res.update({"median_energy_yoy": med_e, "corr_up": {k: float(corr[k]) for k in CONTROLS},
                "all_lagged_one_quarter": {"up": float(ml.params["up"]), "t": float(ml.tvalues["up"])}, "printed_in_paper": PRINTED})
    ex.say(f"energy median {med_e:.2f}; corr(up, rv headline) {corr['rv_headline_12m']:.2f}, (up, rv energy) "
           f"{corr['rv_energy_12m']:.2f}; lagged controls: b+ {ml.params['up']:.2f} (t {ml.tvalues['up']:.1f})")
    for j, (m, n) in enumerate(fits):
        assert round(m.params["up"], 3) == PRINTED["up"][j] and round(m.tvalues["up"], 2) == PRINTED["t_up"][j], j
        assert n == PRINTED["n"][j], j
    assert round(med_e, 2) == PRINTED["median_energy"]
    assert (round(corr["rv_headline_12m"], 2), round(corr["rv_energy_12m"], 2)) == (PRINTED["corr_headline"], PRINTED["corr_energy"])
    assert (round(ml.params["up"], 2), round(ml.tvalues["up"], 1)) == (PRINTED["lagged_up"], PRINTED["lagged_t"])

    def cell(m, k):
        return ("", "") if k not in m.params else (f"${m.params[k]:+.3f}$", f"$({m.tvalues[k]:.2f})$")

    L = [r"\begin{table}[!htbp]\centering\small",
         r"\caption{The survey arm with energy and past-volatility controls}\label{tab:forward}",
         r"\resizebox{\linewidth}{!}{%", r"\begin{tabular}{lccccc}", r"\toprule",
         " & " + " & ".join(f"({i})" for i in range(1, 6)) + r"\\", " & " + " & ".join(n for n, _ in SPECS) + r"\\", r"\midrule"]
    for k, lab in ROWS:
        c = [cell(m, k) for m, _ in fits]
        L += [lab + " & " + " & ".join(x[0] for x in c) + r"\\", " & " + " & ".join(x[1] for x in c) + r"\\"]
    L += [r"\addlinespace", r"$R^2$ & " + " & ".join(f"${m.rsquared:.3f}$" for m, _ in fits) + r"\\",
          r"Rounds & " + " & ".join(f"${n}$" for _, n in fits) + r"\\", r"\bottomrule", r"\end{tabular}}", r"\vspace{0.3em}",
          r"\parbox{\linewidth}{\footnotesize \textit{Notes:} the average individual variance $W_t$ of the ECB SPF on the",
          r"two arms of the one-year forecast gap and controls; HAC(4) $t$-statistics in parentheses. Controls are",
          r"measured in, or over the twelve months ending in, the survey's month. Energy distance: the absolute gap of",
          rf"energy HICP inflation from its 1999--2026 median (${med_e:.2f}\%$), divided by ten. Oil: the mean of the monthly",
          r"realized variance of daily Brent returns. Surprises: residuals of monthly autoregressions with month",
          r"dummies, squared and summed over twelve months (energy divided by $100$). The upper arm is correlated with",
          rf"the realized-variance controls (${corr['rv_headline_12m']:.2f}$ headline, ${corr['rv_energy_12m']:.2f}$ energy), which enter with opposite signs when",
          r"together. Column (5) drops the rounds from June 2021 to December 2023. With the controls lagged one quarter,",
          rf"the upper arm is ${ml.params['up']:.2f}$ ($t={ml.tvalues['up']:.1f}$).}}", r"\end{table}"]
    ex.write_table("\n".join(L) + "\n")
    ex.write_results(res, "Table 3 (December 2026 version) — the survey arm with energy and past-volatility controls")


if __name__ == "__main__":
    main()
