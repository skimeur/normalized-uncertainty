#!/usr/bin/env python3
"""Figure 4 and Table E.1 of the December 2026 version of *Tolerable Inflation, Intolerable Uncertainty*.

Paper: Vansteenberghe, E. (2026), *Tolerable Inflation, Intolerable Uncertainty*,
working paper, Banque de France (``vansteenberghe2026tolerable``), Section 4.4,
Figure 4 (``fig:var``): "Industrial production after an uncertainty shock, with and
without the distance ordered first"; Appendix E.1, Table E.1 (``tab:var``).

A quarterly euro-area vector autoregression in the tradition of Baker, Bloom and
Davis (2016): policy uncertainty (EPU), the shock measure, HICP inflation (quarterly
mean of the year-on-year rate), the deposit facility rate (end of quarter),
unemployment and log industrial production (quarterly means), complete quarters
only, 2000Q1--2019Q4 (eighty quarters). Uncertainty measures are standardized on
the joined sample. Recursive identification in the order listed; the distance
control replaces inflation by (pi_t - 2)_+ ordered second. Lag order by the Akaike
criterion over one to three lags unless stated; ninety-percent asymptotic bands;
responses of log industrial production (per cent) cumulated over quarters one to
eight. Shock measures: raw survey uncertainty (the round mean of individual
one-year standard deviations), NU forecaster by forecaster (the library's
NU_fitted at r = 0.855/0.383, the paper's eq:NU up to a constant that the
standardization removes) and the round-level ratio sqrt(W_t / V(d_t)).

Inputs:  the ECB-SPF round files; the ECB macro block (``ecb/macro_block.csv``);
         EPU (``epu/All_Country_Data.xlsx``).
Outputs: ``figures/fig04_var_ip.{pdf,png}``, ``tables/tabE1_var.tex``,
         ``results/fig04_var_ip.{json,md}``.

Part of https://github.com/skimeur/normalized-uncertainty (MIT). If you use
this code, cite the paper above.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from _common import style
from statsmodels.tsa.api import VAR

from nu_measures import measures
from nu_measures.exhibit import Exhibit, load_ecb_panel, load_epu, load_macro_block

H, Z = 8, 1.645
R_FITTED = 0.855 / 0.383
TRIM = (-1.0, 5.0)
MAX_DATE = pd.Timestamp("2026-04-01")
#: Printed in the paper (Figure 4 and the text): cumulated responses, pre-2020
PRINTED = {"RAW|baseline": -6.1, "RAW|distance_first": -0.3, "RAW|level_first": -6.0,
           "NUi|baseline": -4.5, "NUi|distance_first": -2.8}
INK, MUTED, GRID, BLUE, ORANGE = "#1f1f1e", "#6b6a63", "#e4e3dd", "#2a78d6", "#eb6834"
RC = {"font.family": "serif", "font.size": 9, "axes.edgecolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
      "axes.linewidth": 0.6, "savefig.bbox": "tight", "savefig.dpi": 200, "pdf.fonttype": 42}


def round_nu(panel: pd.DataFrame) -> pd.Series:
    """The round-level ratio sqrt(W_t / V(d_t)), indexed by the round's quarter (as Figure 3)."""
    d = panel.rename(columns={"Mean_spd": "M", "Variance_spd": "V"}).dropna(subset=["M", "V"])
    d = d[(d.V > 0) & (d.Date < MAX_DATE)]
    S = d.groupby("Date").agg(W=("V", "mean"), mu=("M", "mean"))
    S["up"], S["dn"] = (S.mu - 2).clip(lower=0), (2 - S.mu).clip(lower=0)
    est = S[S.mu.between(*TRIM)]
    b = sm.OLS(est.W, sm.add_constant(est[["dn", "up"]])).fit().params
    nur = np.sqrt(S.W / (b["const"] + b["dn"] * S.dn + b["up"] * S.up))
    nur.index = (nur.index + pd.DateOffset(months=1)).to_period("Q")
    return nur.rename("NUr")


def data() -> pd.DataFrame:
    panel = load_ecb_panel()
    nu = measures.quarterly(measures.nu_series(panel, r_fitted=R_FITTED)).rename(columns={"raw_sd": "RAW", "NU_fitted": "NUi"})
    unc = nu[["RAW", "NUi"]].join(round_nu(panel), how="inner").join(load_epu(), how="inner")
    unc.index = unc.index.astype(str)
    m = load_macro_block(balanced=True)
    full = m.groupby(m.index.to_period("Q")).size()
    keep = full[full == 3].index
    q = pd.DataFrame({"DFR": m["DFR"].resample("QE").last(), "UNEMP": m["UNRATE"].resample("QE").mean(),
                      "logIP": m["logIP"].resample("QE").mean(), "INFL": m["HICP_YOY"].resample("QE").mean()}).dropna()
    q = q[q.index.to_period("Q").isin(keep)]
    q["Q"] = q.index.to_period("Q").astype(str)
    df = q.reset_index().merge(unc, left_on="Q", right_index=True, how="inner").set_index(q.index.name or "index").sort_index()
    for c in ("EPU", "RAW", "NUi", "NUr"):
        df[c] = (df[c] - df[c].mean()) / df[c].std()
    df["DPLUS"] = np.maximum(df.INFL - 2.0, 0)
    return df.dropna(subset=["DFR", "UNEMP", "logIP", "INFL", "EPU", "RAW", "NUi", "NUr"])


def run(d: pd.DataFrame, order: list[str], shock: str, p: int | None = None) -> dict:
    X = d[list(order)].dropna()
    if p is None:
        p = int(max(1, VAR(X).select_order(maxlags=3).selected_orders.get("aic", 3) or 3))
    r = VAR(X).fit(p)
    irf = r.irf(H)
    se = irf.stderr(orth=True)
    si, ri = order.index(shock), order.index("logIP")
    path, s = irf.orth_irfs[:, ri, si] * 100, se[:, ri, si] * 100
    return {"p": p, "n": int(r.nobs), "cum": float(path[1:].sum()), "away": [k for k in range(1, H + 1) if abs(path[k]) > Z * s[k]],
            "path": path.tolist(), "se": s.tolist()}


def away_text(a: list[int]) -> str:
    if not a:
        return "--"
    if a == list(range(a[0], a[-1] + 1)):
        return str(a[0]) if len(a) == 1 else f"{a[0]}--{a[-1]}"
    return ", ".join(map(str, a))


def main() -> None:
    ex = Exhibit(__file__)
    df = data()
    pre = df[df.index < "2020-01-01"]
    base = lambda x: ["EPU", x, "INFL", "DFR", "UNEMP", "logIP"]  # noqa: E731
    dist = lambda x: ["EPU", "DPLUS", x, "DFR", "UNEMP", "logIP"]  # noqa: E731
    lev = lambda x: ["EPU", "INFL", x, "DFR", "UNEMP", "logIP"]  # noqa: E731
    R = {}
    for x in ("RAW", "NUi", "NUr"):
        specs = [("baseline", base(x), None), ("distance_first", dist(x), None), ("level_first", lev(x), None),
                 ("ordered_last", ["EPU", "INFL", "DFR", "UNEMP", "logIP", x], None),
                 ("no_epu", [x, "INFL", "DFR", "UNEMP", "logIP"], None)]
        specs += [(f"p{p}", base(x), p) for p in (1, 3)] + [(f"dist_p{p}", dist(x), p) for p in (1, 3)]
        for tag, order, p in specs:
            R[f"pre|{x}|{tag}"] = run(pre, order, x, p)
        for tag, order in (("baseline", base(x)), ("distance_first", dist(x))):
            R[f"full|{x}|{tag}"] = run(df, order, x)
    for k, v in R.items():
        ex.say(f"{k:<28} p={v['p']} n={v['n']:3d} cum {v['cum']:+.2f}%  away {away_text(v['away'])}")
    assert len(pre) == 80, len(pre)
    for k, v in PRINTED.items():
        assert round(R[f"pre|{k}"]["cum"], 1) == v, (k, R[f"pre|{k}"]["cum"])

    rows = [("Baseline ordering", "pre", "baseline"), (r"Distance $(\pi_t-2)_+$ first", "pre", "distance_first"),
            ("Linear inflation first", "pre", "level_first"), ("Measure ordered last", "pre", "ordered_last"),
            ("Without policy uncertainty", "pre", "no_epu"), ("Baseline, one lag", "pre", "p1"),
            ("Baseline, three lags", "pre", "p3"), ("Distance first, one lag", "pre", "dist_p1"),
            ("Distance first, three lags", "pre", "dist_p3")]

    def cells(key: str) -> str:
        v = R[key]
        return f"${v['cum']:+.1f}$ & {v['p']} & {away_text(v['away'])}".replace("$+-", "$-")

    L = [r"\begin{table}[!htbp]\centering\small",
         r"\caption{Industrial production after an uncertainty shock: cumulated responses, 2000--2019}\label{tab:var}",
         r"\begin{tabular}{lcccccc}", r"\toprule",
         r" & \multicolumn{3}{c}{Raw survey uncertainty} & \multicolumn{3}{c}{Distance-free uncertainty (NU)}\\",
         r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}", r"Specification & Cum.\ (\%) & Lags & Away & Cum.\ (\%) & Lags & Away\\", r"\midrule"]
    L += [f"{lab} & {cells(f'{s}|RAW|{t}')} & {cells(f'{s}|NUi|{t}')}" + r"\\" for lab, s, t in rows]
    L += [r"\midrule", f"Round-level NU, baseline & & & & {cells('pre|NUr|baseline')}" + r"\\",
          f"Round-level NU, distance first & & & & {cells('pre|NUr|distance_first')}" + r"\\",
          f"Full sample to 2026, baseline & {cells('full|RAW|baseline')} & {cells('full|NUi|baseline')}" + r"\\",
          f"Full sample to 2026, distance first & {cells('full|RAW|distance_first')} & {cells('full|NUi|distance_first')}" + r"\\",
          r"\bottomrule", r"\end{tabular}", r"\vspace{0.3em}",
          r"\parbox{\linewidth}{\footnotesize \textit{Notes:} responses of log industrial production (percent) to a",
          r"one-standard-deviation shock, cumulated over quarters one to eight; ``Away'': quarters in which the response",
          r"is outside the ninety-percent band. Eighty quarters, 2000Q1--2019Q4, except the full-sample rows (to 2026Q1).",
          r"Raw survey uncertainty: the round mean of individual one-year standard deviations. NU: as defined in",
          r"Section~\ref{sec:purge}. Round-level NU: $\sqrt{W_t/V(\de)}$.}", r"\end{table}"]
    ex.write_table("\n".join(L) + "\n", "tabE1_var")

    style(RC)
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.8), sharey=True)
    h = np.arange(H + 1)
    for a, x, title in ((ax[0], "RAW", "(a) Shock to raw survey uncertainty"),
                        (ax[1], "NUi", "(b) Shock to distance-free uncertainty (NU)")):
        b, d = R[f"pre|{x}|baseline"], R[f"pre|{x}|distance_first"]
        pd_, sd = np.array(d["path"]), np.array(d["se"])
        a.axhline(0, color=MUTED, lw=0.6)
        a.fill_between(h, pd_ - Z * sd, pd_ + Z * sd, color=BLUE, alpha=0.15, lw=0)
        a.plot(h, b["path"], color=ORANGE, lw=1.4, ls="--", label="baseline ordering")
        a.plot(h, pd_, color=BLUE, lw=1.8, marker="o", ms=3, label="distance ordered first")
        a.set_title(title, loc="left", fontsize=9)
        a.set_xlabel("quarters after the shock")
        a.set_xticks(range(0, H + 1, 2))
        a.grid(axis="y", color=GRID, lw=0.5)
        a.set_axisbelow(True)
        for s in ("top", "right"):
            a.spines[s].set_visible(False)
    ax[0].set_ylabel("log industrial production (%)")
    ax[0].legend(frameon=False, fontsize=7.5, loc="lower right")
    fig.tight_layout()
    ex.save_figure(fig)
    R["sample"] = {"pre_quarters": int(len(pre)), "first": str(df.index.min().date()), "last": str(df.index.max().date()),
                   "full_quarters": int(len(df))}
    R["printed_in_paper"] = PRINTED
    ex.write_results(R, "Figure 4 and Table E.1 (December 2026 version) — the vector autoregression")


if __name__ == "__main__":
    main()
