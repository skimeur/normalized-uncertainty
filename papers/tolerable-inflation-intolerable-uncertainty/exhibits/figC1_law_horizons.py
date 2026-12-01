#!/usr/bin/env python3
"""Figure C.1 of the December 2026 version of *Tolerable Inflation, Intolerable Uncertainty*: the law at 2 and 5 years.

Paper: Vansteenberghe, E. (2026), *Tolerable Inflation, Intolerable Uncertainty*,
working paper, Banque de France (``vansteenberghe2026tolerable``), Appendix C,
Figure C.1 (``fig:horizons``): "Two and five years ahead: flat below the target,
rising above it, less steeply than at one year"; the two- and five-year rows of
Table 2 and Section 3.5.

Figure 1's chart for the average individual variance two and five years ahead,
keeping the ONE-YEAR consensus on the horizontal axis (the specification the
paper prints). Sample rules are Figure 1's: one-year consensus in [-1, 5], rounds
formed before 2026-04-01; the 2022Q4 round is drawn hollow and not fitted. The
five-year density is missing in six rounds of 1999--2000 (n = 103). HAC(4) with
the small-sample correction. The printed arms are asserted: 2Y 0.406 (t 4.1)
and -0.057 (t -0.5), n 109; 5Y 0.195 (t 3.6) and -0.036 (t -0.5), n 103.

Inputs:  the ECB-SPF round files (one-year panel and the 2Y / 5Y series of
         ``nu_measures.series``).
Outputs: ``figures/figC1_law_2Y.{pdf,png}``, ``figures/figC1_law_5Y.{pdf,png}``,
         ``results/figC1_law_horizons.{json,md}``.

Part of https://github.com/skimeur/normalized-uncertainty (MIT). If you use
this code, cite the paper above.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from _common import style

from nu_measures import paths, series
from nu_measures.exhibit import _EXTENT, Exhibit, load_ecb_panel

TARGET, TRIM, MAX_DATE = 2.0, (-1.0, 5.0), pd.Timestamp("2026-04-01")
PRINTED = {"2Y": {"n": 109, "b_minus": -0.057, "b_plus": 0.406, "t_plus": 4.1, "t_minus": -0.5},
           "5Y": {"n": 103, "b_minus": -0.036, "b_plus": 0.195, "t_plus": 3.6, "t_minus": -0.5}}
WORDS = {"2Y": "two years", "5Y": "five years"}
BLUE, NAVY, ORANGE, GREY = "#1b6ca8", "#0b3d63", "#c2571a", "0.35"
RC = {"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.7, "pdf.fonttype": 42,
      "savefig.dpi": 300, "savefig.bbox": "tight"}


def rounds() -> pd.DataFrame:
    p = load_ecb_panel().rename(columns={"Mean_spd": "M", "Variance_spd": "V"}).dropna(subset=["M", "V"])
    p = p[p.V > 0]
    r = p.groupby("Date").agg(W_1Yp=("V", "mean"), mu=("M", "mean"))
    r = r[r.index < MAX_DATE].sort_index()
    w = series.to_wide(series.ecb_spf_series(paths.ecb_spf_rounds(), through=_EXTENT["ecb_spf"])).reset_index()
    w["Date"] = pd.to_datetime(w["Date"])
    r = r.join(w.set_index("Date")[["W_1Y", "W_2Y", "W_5Y"]], how="left")
    assert np.nanmax(np.abs(r["W_1Y"] - r["W_1Yp"])) < 1e-12  # the series and the panel agree on the one-year W
    return r


def fit(r: pd.DataFrame, col: str) -> dict:
    gap = r["mu"] - TARGET
    X = sm.add_constant(pd.DataFrame({"dn": (-gap).clip(lower=0), "up": gap.clip(lower=0)}))
    m = sm.OLS(r[col], X)
    ols, hac = m.fit(), m.fit(cov_type="HAC", cov_kwds={"maxlags": 4, "use_correction": True})
    return {"n": int(len(r)), "a": float(ols.params["const"]), "b_minus": float(ols.params["dn"]), "b_plus": float(ols.params["up"]),
            "t_minus": float(hac.tvalues["dn"]), "t_plus": float(hac.tvalues["up"]), "r2": float(ols.rsquared)}


def draw(ex: Exhibit, h: str, r_all: pd.DataFrame) -> dict:
    col = f"W_{h}"
    r_all = r_all[r_all[col].notna()]
    inside = r_all["mu"].between(*TRIM)
    s, out = r_all[inside], r_all[~inside]
    f = fit(s, col)
    P = PRINTED[h]
    assert f["n"] == P["n"], (h, f["n"])
    for k in ("b_minus", "b_plus"):
        assert round(f[k], 3) == P[k], (h, k, f[k])
    assert round(f["t_plus"], 1) == P["t_plus"] and round(f["t_minus"], 1) == P["t_minus"], (h, f)
    assert len(out) == 1 and out["mu"].iloc[0] > TRIM[1], out
    ex.say(f"{h}: n {f['n']} a {f['a']:.3f} b- {f['b_minus']:+.3f} (t {f['t_minus']:.1f}) b+ {f['b_plus']:.3f} "
           f"(t {f['t_plus']:.1f}) R2 {f['r2']:.3f}")

    style(RC)
    fig, ax = plt.subplots(figsize=(6.4, 3.1))
    ax.grid(axis="y", color="0.9", lw=0.6, zorder=0)
    surge = (s.index + pd.DateOffset(months=1)).year.isin([2022, 2023])
    ax.scatter(s.loc[~surge, "mu"], s.loc[~surge, col], s=22, color=BLUE, alpha=0.75, edgecolor="white", linewidth=0.4,
               zorder=3, label="One survey round, 1999–2026")
    ax.scatter(s.loc[surge, "mu"], s.loc[surge, col], s=30, color=NAVY, marker="D", edgecolor="white", linewidth=0.4,
               zorder=3, label="2022–23 rounds")
    ax.scatter(out["mu"], out[col], s=34, facecolor="white", edgecolor=NAVY, linewidth=1.1, zorder=3,
               label="2022Q4 round (not used in the fit)")

    def law(x):
        return f["a"] + f["b_minus"] * np.clip(TARGET - x, 0, None) + f["b_plus"] * np.clip(x - TARGET, 0, None)

    hi = s["mu"].max()
    xs = np.linspace(0.6, hi, 400)
    ax.plot(xs, law(xs), color=ORANGE, lw=2.2, zorder=4, label="Two-segment fit, break at 2%")
    xe = np.linspace(hi, 5.25, 50)
    ax.plot(xe, law(xe), color=ORANGE, lw=1.2, ls="--", zorder=4)
    ax.axvline(TARGET, color=GREY, lw=1.0, ls="--", zorder=2)
    ax.text(TARGET + 0.04, 3.05, "ECB target (2%)", color=GREY, fontsize=8, va="top", ha="left")
    ax.text(1.3, 1.75, "Below the target:\nuncertainty does not\nreact to the distance", ha="center", va="center",
            fontsize=8, color="0.2")
    ax.text(3.0, 1.75, "Above the target:\nuncertainty rises with\nthe expected overshoot", ha="center", va="center",
            fontsize=8, color="0.2")
    ax.set_xlim(0.6, 5.3)
    ax.set_ylim(0.0, 3.1)
    ax.set_xlabel("Expected inflation one year ahead (average across forecasters, %)")
    ax.set_ylabel(f"Forecasters' uncertainty\n{WORDS[h]} ahead (average variance\nof their probability forecasts)")
    ax.legend(frameon=False, fontsize=7.5, loc="upper right", bbox_to_anchor=(1.0, 1.0))
    fig.tight_layout()
    ex.save_figure(fig, f"figC1_law_{h}")
    return f


def main() -> None:
    ex = Exhibit(__file__)
    r = rounds()
    res = {h: draw(ex, h, r) for h in ("2Y", "5Y")}
    res["printed_in_paper"] = PRINTED
    ex.write_results(res, "Figure C.1 (December 2026 version) — the survey law two and five years ahead")


if __name__ == "__main__":
    main()
