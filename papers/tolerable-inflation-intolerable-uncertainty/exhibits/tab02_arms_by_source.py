#!/usr/bin/env python3
"""Table 2 of the December 2026 version of *Tolerable Inflation, Intolerable Uncertainty*: the arms, source by source.

Paper: Vansteenberghe, E. (2026), *Tolerable Inflation, Intolerable Uncertainty*,
working paper, Banque de France (``vansteenberghe2026tolerable``), Section 3,
Table 2 (``tab:arms``).

The two-arm law V = a + b_-(-d)_+ + b_+(d)_+ fitted on each source's own distance
measure. Estimated here: the ECB SPF rows (average individual variance at one,
two and five years on the one-year gap, core from 2016Q4, disagreement, total
variance; HAC(4) on the rounds through 2026Q2), the realized-inflation rows (the
squared innovation of an AR(1) on the quarterly headline and core HICP gaps on
the arms of the lagged gap, HAC(4)) and the US SPF rows (individual core-CPI
densities before and from January 2012, clustered by round). Carried as printed,
not computed: the inflation-swap and option rows and the swap block-bootstrap
interval, which rest on licensed daily data (``../restricted/README.md``); they
are named constants flagged ``computed: false`` in the results file.

Inputs:  the ECB-SPF round files; the ECB macro block (headline HICP, y/y);
         ECB Data Portal ``HICP.M.U2.N.XEF000.4D0.ANR`` (core HICP, y/y);
         ``SPFmicrodata.xlsx`` (sheet PRCCPI).
Outputs: ``tables/tab02_arms_by_source.tex``, ``results/tab02_arms_by_source.{json,md}``.

Part of https://github.com/skimeur/normalized-uncertainty (MIT). If you use
this code, cite the paper above.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

from nu_measures import conventions as cv
from nu_measures import econometrics as ec
from nu_measures import io_ecb_spf, io_us_spf, law, paths, series
from nu_measures.exhibit import (
    _EXTENT,
    Exhibit,
    load_ecb_panel,
    load_ecb_series,
    load_macro_block,
    load_us_densities,
)

ANNOUNCE = pd.Timestamp("2012-01-01")
US_MEAN_TRIM = (-1.0, 6.0)
#: The longer horizons whose average individual variance is fitted on the one-year gap.
LONG_HORIZONS = ("2Y", "5Y")
#: Core HICP (excluding energy, food, alcohol and tobacco), annual rate of change, monthly, for the realized core row
#: (added 2026-11-19; the HICP dataflow, as the macro block's headline rate; the legacy ICP key stops in 2025-12).
CORE_YOY_KEY = "HICP.M.U2.N.XEF000.4D0.ANR"
STAMPED_CUTOFF = pd.Timestamp("2026-07-01")  # realized data: months before it

#: The market rows, as printed in the paper (Table 1); they rest on licensed data and are not computed here.
CARRIED = {
    "swaps": {"computed": False, "n": "5{,}318", "a": "1.395", "b_minus": "-0.707", "b_plus": "+1.191", "r2": "0.181"},
    "swaps_nonoverlapping": {"computed": False, "n": "85", "a": "1.449", "b_minus": "-0.805", "b_plus": "+1.210", "r2": "0.214",
                             "t_minus": "(-1.6)", "t_plus": "(4.1)", "bootstrap_95_daily_b_plus": "[0.64,3.54]"},
    "options": {"computed": False, "n": "3{,}941", "a": "0.279", "b_minus": "-0.086", "b_plus": "+0.393", "r2": "0.252",
                "t_minus": "(-1.15)", "t_plus": "(7.11)"},
}

TEMPLATE = r"""\begin{table}[!htbp]\centering\small
\caption{The arms specification, source by source}\label{tab:arms}
\begin{tabular}{lrrrrr}
\toprule
 & $n$ & $a$ & $b_-$ & $b_+$ & $R^2$\\
\midrule
\multicolumn{6}{l}{\emph{ECB SPF, forecast gap}}\\
\quad Average individual variance $W_t$, one year & @W_n@ & @W_a@ & @W_bm@ & @W_bp@ & @W_r2@\\
 & & & @W_tm@ & @W_tp@ & \\
\quad $W_t$, two years ahead & @W2Y_n@ & @W2Y_a@ & @W2Y_bm@ & @W2Y_bp@ & @W2Y_r2@\\
 & & & @W2Y_tm@ & @W2Y_tp@ & \\
\quad $W_t$, five years ahead & @W5Y_n@ & @W5Y_a@ & @W5Y_bm@ & @W5Y_bp@ & @W5Y_r2@\\
 & & & @W5Y_tm@ & @W5Y_tp@ & \\
\quad $W_t$, core inflation, from 2017 & @WC_n@ & @WC_a@ & @WC_bm@ & @WC_bp@ & @WC_r2@\\
 & & & @WC_tm@ & @WC_tp@ & \\
\quad Disagreement $D_t$ & @D_n@ & @D_a@ & @D_bm@ & @D_bp@ & @D_r2@\\
 & & & @D_tm@ & @D_tp@ & \\
\quad Total variance $T_t=W_t+D_t$ & @T_n@ & @T_a@ & @T_bm@ & @T_bp@ & @T_r2@\\
 & & & @T_tm@ & @T_tp@ & \\
\multicolumn{6}{l}{\emph{Markets, own gap}}\\
\quad One-year swap, 63-day realized variance & $5{,}318$ & $1.395$ & $-0.707$ & $+1.191$ & $0.181$\\
\quad \quad non-overlapping windows & $85$ & $1.449$ & $-0.805$ & $+1.210$ & $0.214$\\
 & & & $(-1.6)$ & $(4.1)$ & \\
\quad Inflation options, premium-adjusted & $3{,}941$ & $0.279$ & $-0.086$ & $+0.393$ & $0.252$\\
 & & & $(-1.15)$ & $(7.11)$ & \\
\multicolumn{6}{l}{\emph{Realized inflation, lagged quarterly gap}}\\
\quad Headline, squared innovation & @R_n@ & @R_a@ & @R_bm@ & @R_bp@ & @R_r2@\\
 & & & @R_tm@ & @R_tp@ & \\
\quad Core, squared innovation & @RC_n@ & @RC_a@ & @RC_bm@ & @RC_bp@ & @RC_r2@\\
 & & & @RC_tm@ & @RC_tp@ & \\
\multicolumn{6}{l}{\emph{US SPF, core CPI, individual densities}}\\
\quad Before 2012 & @USP_n@ & @USP_a@ & @USP_bm@ & @USP_bp@ & @USP_r2@\\
 & & & @USP_tm@ & @USP_tp@ & \\
\quad From 2012 (announced objective) & @US_n@ & @US_a@ & @US_bm@ & @US_bp@ & @US_r2@\\
 & & & @US_tm@ & @US_tp@ & \\
\bottomrule
\end{tabular}
\vspace{0.3em}
\parbox{\linewidth}{\footnotesize \textit{Notes:} each row fits $V=a+b_-(-d)_++b_+(d)_+$ on its own
uncertainty measure and distance; $t$-statistics in parentheses. Survey rows: HAC(4); the two- and five-year
rows use the one-year gap and the same rounds (the five-year density is missing in six rounds of
1999--2000); the core row uses the core forecast gap, from 2016Q4. Swap rows: the daily windows overlap, so
daily HAC inference overstates precision and is not reported; the $85$ non-overlapping windows carry the
inference (block-bootstrap $95\%$ interval for the daily upper arm $[0.64,3.54]$); roll days and TARGET
holidays excluded. Options: implied variance net of a rolling variance risk premium. Realized rows: squared
innovation of an AR(1) on the quarterly gap ($\hat\rho=@R_rho@$), HAC(4); one quarter's innovation, not the
variance a year ahead. US rows: individual fits before and from January 2012 ($@USP_rounds@$ and $@US_rounds@$ rounds),
clustered by round. Slopes are not comparable across rows: the variances are in different units.}
\end{table}
"""


def realized_shadow(pi: pd.Series | None = None, exclude: tuple[str, str] | None = None) -> dict:
    """The realized row of Table 1: squared AR(1) innovation of the quarterly y/y gap on the arms of the lagged gap.

    ``pi`` is a monthly y/y inflation series indexed by month start; the default is headline HICP from the macro block
    (Table 1's core row passes core HICP, from 1999 as headline). ``exclude`` drops the quarters of a ``(start, end)``
    window from the arms regression only; the AR(1) is fitted on every quarter.
    """
    if pi is None:
        pi = load_macro_block(balanced=False)["HICP_YOY"]
    pi = pi.dropna()
    pi = pi[pi.index < STAMPED_CUTOFF]
    q = pi.resample("QE").mean()
    d = (q - cv.TARGET).dropna()
    y, x = d.iloc[1:].to_numpy(), d.iloc[:-1].to_numpy()
    rho = np.polyfit(x, y, 1)
    eps = y - (rho[0] * x + rho[1])
    sym = ec.hac_ols(eps**2, np.abs(x), lags=4)
    if exclude is not None:
        q_end = d.index[1:]
        keep = ~((q_end >= pd.Timestamp(exclude[0])) & (q_end < pd.Timestamp(exclude[1])))
        return {"quarters": int(keep.sum()), "excluded": list(exclude),
                "arms_on_squared_innovation": law.arms_fit((eps**2)[keep], x[keep], hac_lags=4).summary_row()}
    arms = law.arms_fit(eps**2, x, hac_lags=4)
    absolute = ec.hac_ols(np.abs(eps), np.abs(x), lags=4)
    return {"quarters": int(len(y)), "last_quarter": str(d.index[-1].to_period("Q")), "ar1_rho": float(rho[0]),
            "arms_on_squared_innovation": arms.summary_row(),
            "symmetric_on_squared_innovation": {"g": float(sym.params[1]), "se": float(sym.se[1]), "t": float(sym.t[1]), "r2": float(sym.r2)},
            "symmetric_on_absolute_innovation": {"g": float(absolute.params[1]), "se": float(absolute.se[1]), "t": float(absolute.t[1]), "r2": float(absolute.r2)}}


def us_individual(after: bool = True) -> pd.DataFrame:
    """The individual core-CPI densities from (or before) the announcement, mean inside [-1, 6], positive variance."""
    d = load_us_densities("PRCCPI")
    lo, hi = US_MEAN_TRIM
    era = d["Date"] >= ANNOUNCE if after else d["Date"] < ANNOUNCE
    return d[era & (d["Mean"] >= lo) & (d["Mean"] <= hi) & (d["Variance"] > 0)].copy()


def us_individual_post2012() -> pd.DataFrame:
    """The individual core-CPI densities after the announcement (the post-2012 row)."""
    return us_individual(after=True)


def cells(key: str, fit: law.ArmsFit) -> dict[str, str]:
    n = f"{fit.n:,}".replace(",", "{,}")
    return {f"{key}_n": f"${n}$", f"{key}_a": f"${fit.a:.3f}$", f"{key}_bm": f"${fit.b_minus:+.3f}$",
            f"{key}_bp": f"${fit.b_plus:+.3f}$", f"{key}_r2": f"${fit.r2:.3f}$",
            f"{key}_tm": f"$({fit.t_b_minus:.2f})$", f"{key}_tp": f"$({fit.t_b_plus:.2f})$"}


def main() -> None:
    ex = Exhibit(__file__)
    S = law.estimation_sample(law.round_aggregates(load_ecb_panel()))
    fits = law.law_by_object(S)
    values: dict[str, str] = {}
    results: dict = {"sample_ecb": {"rounds": int(len(S)), "first": str(S.index.min().date()), "last": str(S.index.max().date())}}
    for k in ("W", "D", "T"):
        f = fits[k]
        values.update(cells(k, f))
        results[f"ECB_{k}"] = f.summary_row()
        ex.say(f"ECB {k}: n {f.n} a {f.a:.3f} b- {f.b_minus:+.3f} ({f.t_b_minus:.2f}) b+ {f.b_plus:+.3f} ({f.t_b_plus:.2f}) R2 {f.r2:.3f}")
    panels = series.horizon_panels(paths.ecb_spf_rounds(), LONG_HORIZONS, through=_EXTENT["ecb_spf"])
    for h in LONG_HORIZONS:
        ph = panels[h][1].copy()
        ph["Date"] = pd.to_datetime(ph["Date"])
        A = law.round_aggregates(ph)
        Wh = A["W"].reindex(S.index)
        keep = Wh.notna().to_numpy()
        f = law.arms_fit(Wh.to_numpy()[keep], S["gap"].to_numpy()[keep], hac_lags=law.HAC_LAGS)
        values.update(cells(f"W{h}", f))
        results[f"ECB_W_{h}_on_1Y_gap"] = {**f.summary_row(), "ratio_b_plus_to_1Y": f.b_plus / fits["W"].b_plus}
        ex.say(f"ECB W {h} on the 1Y gap: n {f.n} a {f.a:.3f} b- {f.b_minus:+.3f} ({f.t_b_minus:.2f}) "
               f"b+ {f.b_plus:+.3f} ({f.t_b_plus:.2f}) R2 {f.r2:.3f}")
    rs = realized_shadow()
    ra = rs["arms_on_squared_innovation"]
    values.update({"R_n": f"${ra['n']}$", "R_a": f"${ra['a']:.3f}$", "R_bm": f"${ra['b_minus']:+.3f}$",
                   "R_bp": f"${ra['b_plus']:+.3f}$", "R_r2": f"${ra['r2']:.3f}$",
                   "R_tm": f"$({ra['t_b_minus']:.2f})$", "R_tp": f"$({ra['t_b_plus']:.2f})$", "R_rho": f"{rs['ar1_rho']:.2f}"})
    results["realized_inflation_squared_ar1_innovation"] = {**ra, "ar1_rho": rs["ar1_rho"], "quarters": rs["quarters"],
                                                            "last_quarter": rs["last_quarter"]}
    ex.say(f"Realized: n {ra['n']} a {ra['a']:.3f} b- {ra['b_minus']:+.3f} ({ra['t_b_minus']:.2f}) "
           f"b+ {ra['b_plus']:+.3f} ({ra['t_b_plus']:.2f}) R2 {ra['r2']:.3f}; rho {rs['ar1_rho']:.3f}")
    # Core inflation (added 2026-11-19): the survey's core densities through the same pipeline, and the realized row on core HICP.
    _, pc = io_ecb_spf.build_panels(paths.ecb_spf_rounds(), paths.derived_dir(), through=_EXTENT["ecb_spf"],
                                    block=io_ecb_spf.CORE_BLOCK, block_tag="core")
    pc["Date"] = pd.to_datetime(pc["Date"])
    SC = law.estimation_sample(law.round_aggregates(pc))
    wc = law.arms_fit(SC["W"].to_numpy(), SC["gap"].to_numpy(), hac_lags=law.HAC_LAGS)
    values.update(cells("WC", wc))
    values["WC_n_plain"] = f"{wc.n}"
    values["WC_ratio"] = f"{wc.b_plus / wc.a:.2f}"
    SH = S[S.index.isin(SC.index)]
    wh = law.arms_fit(SH["W"].to_numpy(), SH["gap"].to_numpy(), hac_lags=law.HAC_LAGS)
    values["WH_bm"], values["WH_bp"], values["WH_ratio"] = f"{wh.b_minus:+.3f}", f"{wh.b_plus:+.3f}", f"{wh.b_plus / wh.a:.2f}"
    results["ECB_W_core"] = {**wc.summary_row(), "rounds": int(len(SC)), "first": str(SC.index.min().date()),
                             "rounds_core_gap_positive": int((SC["gap"] > 0).sum()), "b_plus_over_a": wc.b_plus / wc.a}
    results["ECB_W_headline_on_core_rounds"] = {**wh.summary_row(), "b_plus_over_a": wh.b_plus / wh.a}
    ex.say(f"ECB W core: n {wc.n} a {wc.a:.3f} b- {wc.b_minus:+.3f} ({wc.t_b_minus:.2f}) b+ {wc.b_plus:+.3f} ({wc.t_b_plus:.2f}) "
           f"R2 {wc.r2:.3f}; headline same rounds b- {wh.b_minus:+.3f} b+ {wh.b_plus:+.3f}; b+/a {wc.b_plus / wc.a:.2f} vs {wh.b_plus / wh.a:.2f}")
    core_yoy = load_ecb_series(CORE_YOY_KEY)
    core_yoy.index = core_yoy.index.to_timestamp()
    core_yoy = core_yoy.loc["1999-01-01":]
    rc = realized_shadow(core_yoy)
    rca = rc["arms_on_squared_innovation"]
    values.update({"RC_n": f"${rca['n']}$", "RC_a": f"${rca['a']:.3f}$", "RC_bm": f"${rca['b_minus']:+.3f}$",
                   "RC_bp": f"${rca['b_plus']:+.3f}$", "RC_r2": f"${rca['r2']:.3f}$",
                   "RC_tm": f"$({rca['t_b_minus']:.2f})$", "RC_tp": f"$({rca['t_b_plus']:.2f})$", "RC_n_plain": f"{rca['n']}"})
    EPISODE = ("2021-01-01", "2024-01-01")
    rce = realized_shadow(core_yoy, exclude=EPISODE)["arms_on_squared_innovation"]
    values["RCX_bp"], values["RCX_tp"] = f"{rce['b_plus']:.3f}", f"{rce['t_b_plus']:.2f}"
    results["realized_core_without_2021_23"] = rce
    out_ep = ~((SC.index >= pd.Timestamp(EPISODE[0])) & (SC.index < pd.Timestamp(EPISODE[1])))
    wcx = law.arms_fit(SC["W"].to_numpy()[out_ep], SC["gap"].to_numpy()[out_ep], hac_lags=law.HAC_LAGS)
    n_pos = int(((SC["gap"] > 0).to_numpy() & out_ep).sum())
    values["WCX_bp"], values["WCX_tp"], values["WCX_npos"] = f"{wcx.b_plus:.2f}", f"{wcx.t_b_plus:.2f}", f"{n_pos}"
    results["ECB_W_core_without_2021_23"] = {**wcx.summary_row(), "rounds_core_gap_positive": n_pos}
    ex.say(f"core without 2021-23: survey b+ {wcx.b_plus:+.3f} ({wcx.t_b_plus:.2f}), {n_pos} positive-gap rounds; "
           f"realized b+ {rce['b_plus']:+.3f} ({rce['t_b_plus']:.2f})")
    results["realized_core_inflation_squared_ar1_innovation"] = {**rca, "ar1_rho": rc["ar1_rho"], "quarters": rc["quarters"],
                                                                 "last_quarter": rc["last_quarter"], "series_key": CORE_YOY_KEY}
    ex.say(f"Realized core: n {rca['n']} b- {rca['b_minus']:+.3f} ({rca['t_b_minus']:.2f}) b+ {rca['b_plus']:+.3f} ({rca['t_b_plus']:.2f}); "
           f"rho {rc['ar1_rho']:.3f}; last {rc['last_quarter']}")
    u = us_individual_post2012()
    us = law.arms_fit(u["Variance"].to_numpy(), u["Mean"].to_numpy() - cv.TARGET, hac_lags=4)
    values.update(cells("US", us))
    results["US_core_cpi_individual_post2012"] = us.summary_row()
    ex.say(f"US SPF: n {us.n} a {us.a:.3f} b- {us.b_minus:+.3f} ({us.t_b_minus:.2f}) b+ {us.b_plus:+.3f} ({us.t_b_plus:.2f}) R2 {us.r2:.3f}")
    clus = ec.cluster_ols(u["Variance"].to_numpy(), law.arms_design(u["Mean"].to_numpy() - cv.TARGET),
                          u["Date"].to_numpy(), names=("a", "b_minus", "b_plus"))
    values["US_tm"], values["US_tp"] = f"$({clus.t[1]:.2f})$", f"$({clus.t[2]:.2f})$"
    results["us_row_clustered_by_round"] = {**clus.as_dict(), "rounds": int(u["Date"].nunique())}
    results["us_row_hac4_stacked"] = {"t_b_minus": us.t_b_minus, "t_b_plus": us.t_b_plus}
    ex.say(f"US SPF, clustered by round ({u['Date'].nunique()} rounds): t(b-) {clus.t[1]:.2f}, t(b+) {clus.t[2]:.2f} (the table's inference)")
    values["US_rounds"] = f"{u['Date'].nunique()}"
    up = us_individual(after=False)
    usp = law.arms_fit(up["Variance"].to_numpy(), up["Mean"].to_numpy() - cv.TARGET, hac_lags=4)
    values.update(cells("USP", usp))
    clp = ec.cluster_ols(up["Variance"].to_numpy(), law.arms_design(up["Mean"].to_numpy() - cv.TARGET),
                         up["Date"].to_numpy(), names=("a", "b_minus", "b_plus"))
    values["USP_tm"], values["USP_tp"] = f"$({clp.t[1]:.2f})$", f"$({clp.t[2]:.2f})$"
    values["USP_rounds"] = f"{up['Date'].nunique()}"
    results["US_core_cpi_individual_pre2012"] = {**usp.summary_row(), "clustered_by_round": clp.as_dict(),
                                                 "rounds": int(up["Date"].nunique())}
    ex.say(f"US SPF before 2012: n {usp.n} ({up['Date'].nunique()} rounds) b- {usp.b_minus:+.3f} ({clp.t[1]:.2f}) "
           f"b+ {usp.b_plus:+.3f} ({clp.t[2]:.2f}) R2 {usp.r2:.3f} (clustered by round)")
    A_us = io_us_spf.round_aggregates(load_us_densities("PRCCPI"))
    A_us = A_us[A_us.index >= ANNOUNCE]
    usd = law.arms_fit(A_us["D"].to_numpy(), (A_us["mu"] - cv.TARGET).to_numpy(), hac_lags=4)
    values["USD_bm"], values["USD_bp"] = f"{usd.b_minus:.2f}", f"{usd.b_plus:.2f}"
    results["US_core_cpi_disagreement_post2012"] = usd.summary_row()
    ex.say(f"US SPF disagreement from 2012: b- {usd.b_minus:+.3f} ({usd.t_b_minus:.2f}) b+ {usd.b_plus:+.3f} ({usd.t_b_plus:.2f})")
    ratio = fits["W"].r_plus
    values["W_ratio_text"] = f"{fits['W'].b_plus:.3f}/{fits['W'].a:.3f}"
    values["W_ratio"] = f"{ratio:.2f}"
    results["ratio_b_plus_over_a_W"] = ratio
    results["carried_as_printed"] = CARRIED

    text = TEMPLATE
    for k, v in values.items():
        text = text.replace(f"@{k}@", v)
    if re.search(r"@[A-Za-z_0-9]+@", text):
        raise SystemExit("unfilled placeholder in the table")
    ex.write_table(text)
    ex.write_results(results, "Table 2 (December 2026 version) — the arms specification, source by source")


if __name__ == "__main__":
    main()
