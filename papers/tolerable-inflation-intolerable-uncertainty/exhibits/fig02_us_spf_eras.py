#!/usr/bin/env python3
"""Figure 2 of the December 2026 version of *Tolerable Inflation, Intolerable Uncertainty*: US eras.

Paper: Vansteenberghe, E. (2026), *Tolerable Inflation, Intolerable Uncertainty*,
working paper, Banque de France (``vansteenberghe2026tolerable``), Section 1,
Figure 2 (``fig:us``): "US forecasters' uncertainty rose with expected inflation
before 1992, and about a fifth as fast since".

Data: the Philadelphia Fed SPF GDP-deflator densities (sheet ``PRPGDP``), the
current-year block, the only block asked in every era, 1968Q4--2026Q2. The bin
layouts are those of the SPF documentation (Table 6), seven of them (R1--R7).
Each forecaster's histogram gives a mean and a variance at the bin midpoints, with
Sheppard's correction. 1985Q1 and 1986Q1 are dropped (horizon undocumented); the
early surveys that asked for the next year are flagged and controlled for.

The open top bin. From 2014Q1 (R7) the top bin, "4.0 or more", is open and caps
the histogram variance as expected inflation nears 4 per cent: in 2022 it held
78--89 per cent of the mass. On R7 each forecaster's variance is therefore that of
a normal fitted to the histogram at the bin edges
(:func:`nu_measures.io_us_spf.normal_fit`), kept when the histogram fills at least
three bins; a round's variance is the mean over those forecasters, and rounds with
fewer than ten (2022Q3, 2022Q4) are dropped. Expected inflation is the mean
histogram mean over all forecasters with a mean in [-1, 6].

Panel (a): every round, the average individual variance net of the survey-quarter
(fixed-event horizon) and next-year-survey effects. Panel (b): rounds with expected
inflation in [2, 4.5]; the regression of the variance on expected inflation, with a
slope for 1968--91 and one for 1992--2026, bin-layout, survey-quarter and next-year
controls, HAC(4); points are partial residuals, each era centred on its own mean.

Printed in the paper: slopes 0.49 (0.08) for 1968--91 and 0.11 (0.03) for
1992--2026; 0.10 (s.e. 0.04) without the four repaired rounds of 2021Q4--2023Q2
whose open bin held more than a quarter of the mass (hollow markers). Before the
repair, the 1992--2026 slope was 0.02 (0.04).

Inputs:  ``$NU_DATA_DIR/us_spf/SPFmicrodata.xlsx`` (sheet PRPGDP).
Outputs: ``figures/fig02_us_spf_eras.{pdf,png}``, ``results/fig02_us_spf_eras.{json,md}``,
         ``results/fig02_us_spf_eras_rounds.csv`` (the round-level series the figure plots).

Part of https://github.com/skimeur/normalized-uncertainty (MIT). If you use
this code, cite the paper above.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from _common import style

from nu_measures import io_us_spf, paths
from nu_measures.exhibit import Exhibit

#: (first survey yyyyq, last, current-year bin midpoints from column 1 (the highest bin) down, interior width)
REGIMES = [
    ("R1", 19684, 19731, [10.5] + [9.5 - i for i in range(10)] + [-0.5, -1.5, -2.5, -3.5], 1.0),
    ("R2", 19732, 19743, [12.5] + [11.5 - i for i in range(12)] + [-0.5, -1.5], 1.0),
    ("R3", 19744, 19812, [16.5] + [15.5 - i for i in range(13)] + [2.5], 1.0),
    ("R4", 19813, 19851, [13, 11, 9, 7, 5, 3], 2.0),
    ("R5", 19852, 19914, [11, 9, 7, 5, 3, 1], 2.0),
    ("R6", 19921, 20134, [8.5 - i for i in range(9)] + [-0.5], 1.0),
    ("R7", 20141, 20264, [4.25, 3.75, 3.25, 2.75, 2.25, 1.75, 1.25, 0.75, 0.25, -0.25], 0.5),
]
#: Early surveys documented as asking for the next year in the current-year columns
NEXTYR = {19684, 19694, 19704, 19714, 19723, 19724, 19734, 19754, 19764, 19774, 19784, 19792, 19793, 19794}
DROP = {19851, 19861}  # horizon undocumented
R7_EDGES = np.arange(0.0, 4.01, 0.5)  # interior edges of the 2014 grid ('<0', 0.5-point bins, '4.0 or more')
MIN_IDENTIFIED = 10
#: Repaired rounds with more than a quarter of the mean density in the open top bin (hollow markers)
HOLLOW = {20214, 20221, 20222, 20232}
WINDOW = (2.0, 4.5)
PRINTED = {"slope_1968_91": 0.49, "slope_1992_2026": 0.11, "slope_1992_2026_without_hollow": 0.10}

INK, MUTED, GRID = "#1f1f1e", "#6b6a63", "#e4e3dd"
ERA = {"E1": ("1968–79", "#2a78d6", "o"), "E2": ("1979–91", "#eb6834", "s"), "E3": ("1992–2026", "#1baf7a", "^")}
RC = {"font.family": "serif", "font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
      "ytick.color": MUTED, "axes.linewidth": 0.6, "savefig.bbox": "tight", "pdf.fonttype": 42}


def individual(raw: pd.DataFrame) -> pd.DataFrame:
    """Every valid current-year density: histogram mean, Sheppard-corrected variance and, on R7, the normal fit."""
    rows = []
    for name, first, last, mid, width in REGIMES:
        s = raw[(raw.q >= first) & (raw.q <= last) & ~raw.q.isin(DROP)]
        P = s[[f"PRPGDP{i}" for i in range(1, len(mid) + 1)]].apply(pd.to_numeric, errors="coerce").to_numpy(float)
        tot = np.nansum(P, axis=1)
        ok = (tot > 50) & (tot < 150) & (np.isfinite(P).sum(axis=1) >= 2)
        P = np.nan_to_num(P[ok]) / tot[ok, None]
        M = np.asarray(mid, dtype=float)
        mu = P @ M
        var = (P * (M[None, :] - mu[:, None]) ** 2).sum(axis=1)
        out = pd.DataFrame({"q": s.q.to_numpy()[ok], "regime": name, "mu": mu, "var_sh": np.maximum(var - width**2 / 12, 1e-6),
                            "top": P[:, 0], "var_fit": np.nan})
        if name == "R7":
            _, out["var_fit"] = io_us_spf.normal_fit(P[:, ::-1], R7_EDGES)
        rows.append(out)
    return pd.concat(rows, ignore_index=True)


def rounds(ind: pd.DataFrame) -> pd.DataFrame:
    """Round averages; on R7 the variance is the repaired one, over identified forecasters with a mean in [-1, 6]."""
    rd = ind.groupby(["q", "regime"]).agg(W_hist=("var_sh", "mean"), pie_hist=("mu", "mean"), n=("mu", "size"),
                                          top=("top", "mean")).reset_index()
    rd = rd[rd.n >= 5].copy()
    r7 = ind[(ind.regime == "R7") & ind.mu.between(-1, 6)]
    rep = r7.dropna(subset=["var_fit"]).groupby("q").agg(n_identified=("var_fit", "size"), W_fit=("var_fit", "mean"))
    rep = rep.join(r7.groupby("q").mu.mean().rename("pie_fit"))
    rd = rd.merge(rep, on="q", how="left")
    is7 = rd.regime == "R7"
    rd = rd[~is7 | (rd.n_identified >= MIN_IDENTIFIED)].copy()
    is7 = rd.regime == "R7"
    rd["W"] = np.where(is7, rd.W_fit, rd.W_hist)
    rd["pie"] = np.where(is7, rd.pie_fit, rd.pie_hist)
    rd["Q"] = rd.q % 10
    rd["nextyr"] = rd.q.isin(NEXTYR).astype(float)
    rd["era"] = np.select([rd.q <= 19793, rd.q <= 19914], ["E1", "E2"], "E3")
    rd["hollow"] = rd.q.isin(HOLLOW)
    return rd.reset_index(drop=True)


def era_slopes(rd: pd.DataFrame):
    """Panel (b): one slope for 1968--91 and one for 1992--2026, bin-layout, survey-quarter and next-year controls, HAC(4)."""
    z = rd[rd.pie.between(*WINDOW)].copy()
    z["early"] = z.era.isin(["E1", "E2"]).astype(float)
    z["pie_early"] = z.pie * z.early
    z["pie_late"] = z.pie * (1 - z.early)
    X = pd.concat([z[["early", "pie_early", "pie_late"]], pd.get_dummies(z.regime, prefix="reg", drop_first=True, dtype=float),
                   pd.get_dummies(z.Q, prefix="Q", drop_first=True, dtype=float), z[["nextyr"]]], axis=1)
    X = sm.add_constant(X.loc[:, X.std() > 0])
    return z, X, sm.OLS(z.W, X).fit(cov_type="HAC", cov_kwds={"maxlags": 4})


def main() -> None:
    ex = Exhibit(__file__)
    raw = io_us_spf.read_sheet(paths.require(paths.us_spf_workbook(), "the Philadelphia Fed workbook"), "PRPGDP")
    raw["q"] = raw.YEAR * 10 + raw.QUARTER
    rd = rounds(individual(raw))
    rd.to_csv(ex.results / f"{ex.name}_rounds.csv", index=False, float_format="%.6g")
    ex.say(f"rounds {len(rd)} ({rd.q.min()}..{rd.q.max()}); R7 rounds repaired {int((rd.regime == 'R7').sum())}")

    z, X, r = era_slopes(rd)
    z2, X2, r2 = era_slopes(rd[~rd.hollow])
    hist = rd.assign(W=rd.W_hist, pie=rd.pie_hist)
    _, _, r0 = era_slopes(pd.concat([hist[hist.regime != "R7"], rounds_unrepaired_r7(raw)], ignore_index=True))
    res = {"rounds": int(len(rd)), "panel_b_rounds": int(r.nobs),
           "slope_1968_91": float(r.params.pie_early), "se_1968_91": float(r.bse.pie_early),
           "slope_1992_2026": float(r.params.pie_late), "se_1992_2026": float(r.bse.pie_late),
           "slope_1992_2026_without_hollow": float(r2.params.pie_late), "se_1992_2026_without_hollow": float(r2.bse.pie_late),
           "slope_1992_2026_before_repair": float(r0.params.pie_late), "se_1992_2026_before_repair": float(r0.bse.pie_late),
           "dropped_unidentified": sorted(int(q) for q in set(raw.q[(raw.q >= 20141)]) - set(rd.q[rd.regime == "R7"])),
           "printed_in_paper": PRINTED}
    ex.say(f"slopes: 1968-91 {r.params.pie_early:+.3f} ({r.bse.pie_early:.3f}); 1992-2026 {r.params.pie_late:+.3f} "
           f"({r.bse.pie_late:.3f}); without hollow {r2.params.pie_late:+.3f} ({r2.bse.pie_late:.3f}); "
           f"before the repair {r0.params.pie_late:+.3f} ({r0.bse.pie_late:.3f}); n {int(r.nobs)}")
    for k, v in PRINTED.items():
        assert round(res[k], 2) == v, f"{k}: {res[k]:.3f} does not round to the printed {v}"

    style(RC)
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.3), gridspec_kw={"wspace": 0.28})
    # (a) every round, net of the horizon effects
    Qd = pd.get_dummies(rd.Q, prefix="Q", drop_first=True, dtype=float)
    Ed = pd.get_dummies(rd.era, prefix="E", drop_first=True, dtype=float)
    ra = sm.OLS(rd.W, sm.add_constant(pd.concat([rd[["pie", "nextyr"]], Qd, Ed], axis=1))).fit()
    hz = rd[["nextyr"]].mul(ra.params["nextyr"]).sum(axis=1) + Qd.mul(ra.params[Qd.columns]).sum(axis=1)
    rd["Wa"] = rd.W - hz + hz.mean()
    a = ax[0]
    a.axvspan(*WINDOW, color=GRID, alpha=0.6, lw=0, zorder=0)
    a.text(3.25, 1.66, "range of (b)", ha="center", va="top", color=MUTED, fontsize=7.5)
    for e, (lab, col, mk) in ERA.items():
        s = rd[rd.era == e]
        a.scatter(s.pie[~s.hollow], s.Wa[~s.hollow], s=16, marker=mk, facecolor=col, edgecolor="white", linewidth=0.5,
                  alpha=0.9, label=lab, zorder=3)
        if s.hollow.any():
            a.scatter(s.pie[s.hollow], s.Wa[s.hollow], s=18, marker=mk, facecolor="none", edgecolor=col, linewidth=0.9,
                      zorder=3, label="2021–23, open top bin repaired")
    a.set_xlabel("Expected inflation, current year (%)")
    a.set_ylabel("Average individual variance (pp$^2$)")
    a.set_title("(a) All rounds, 1968–2026", loc="left", fontsize=9, color=INK)
    a.set_xlim(0.5, 10.5)
    a.set_ylim(0, 1.7)
    h, lab = a.get_legend_handles_labels()
    fig.legend(h, lab, frameon=False, fontsize=7.5, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.13),
               handletextpad=0.3, columnspacing=1.4)
    # (b) same expected inflation, partial residuals, each era group centred on its own mean
    b = ax[1]
    ctrl = [c for c in X.columns if c.startswith(("reg_", "Q_")) or c == "nextyr"]
    z["Wp"] = z.W - X[ctrl].mul(r.params[ctrl]).sum(axis=1)
    for eras, coef, lab, ls in ((["E1", "E2"], "pie_early", "1968–91: slope {:+.2f}", "-"),
                                (["E3"], "pie_late", "1992–2026: slope {:+.2f}", "--")):
        s = z[z.era.isin(eras)].copy()
        s["y"] = s.Wp - s.Wp.mean() + s.W.mean()
        for e in eras:
            ss = s[s.era == e]
            _, col, mk = ERA[e]
            b.scatter(ss.pie[~ss.hollow], ss.y[~ss.hollow], s=16, marker=mk, facecolor=col, edgecolor="white",
                      linewidth=0.5, alpha=0.9, zorder=3)
            b.scatter(ss.pie[ss.hollow], ss.y[ss.hollow], s=18, marker=mk, facecolor="none", edgecolor=col, linewidth=0.9,
                      zorder=3)
        g = np.linspace(s.pie.min(), s.pie.max(), 50)
        m, sl, se = s.pie.mean(), r.params[coef], r.bse[coef]
        yl = s.W.mean() + sl * (g - m)
        b.fill_between(g, s.W.mean() + (sl - 1.96 * se) * (g - m), s.W.mean() + (sl + 1.96 * se) * (g - m),
                       color=MUTED, alpha=0.15, lw=0)
        b.plot(g, yl, ls, color=INK, lw=1.6, zorder=4)
        b.text(g[-1] + 0.05, yl[-1], lab.format(sl), fontsize=7.5, color=INK, va="center", ha="left")
    b.set_xlim(1.9, 5.9)
    b.set_ylim(0, 1.7)
    b.set_xlabel("Expected inflation, current year (%)")
    b.set_title("(b) Same expected inflation, 2–4.5%", loc="left", fontsize=9, color=INK)
    for x in ax:
        x.grid(axis="y", color=GRID, lw=0.5)
        x.set_axisbelow(True)
        for sp in ("top", "right"):
            x.spines[sp].set_visible(False)
    ex.save_figure(fig)
    ex.write_results(res, "Figure 2 (December 2026 version) — US forecasters' uncertainty by era, open top bin repaired")


def rounds_unrepaired_r7(raw: pd.DataFrame) -> pd.DataFrame:
    """The R7 rounds as histograms (top bin at 4.25), for the before-the-repair slope recorded in the results."""
    rd = individual(raw).groupby(["q", "regime"]).agg(W=("var_sh", "mean"), pie=("mu", "mean"), n=("mu", "size")).reset_index()
    rd = rd[(rd.regime == "R7") & (rd.n >= 5)].copy()
    rd["Q"], rd["nextyr"], rd["era"] = rd.q % 10, 0.0, "E3"
    return rd


if __name__ == "__main__":
    main()
