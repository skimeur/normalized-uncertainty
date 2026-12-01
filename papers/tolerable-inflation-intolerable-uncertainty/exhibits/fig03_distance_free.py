#!/usr/bin/env python3
"""Figure 3, panels (a) and (b), of the December 2026 version of *Tolerable Inflation, Intolerable Uncertainty*.

Paper: Vansteenberghe, E. (2026), *Tolerable Inflation, Intolerable Uncertainty*,
working paper, Banque de France (``vansteenberghe2026tolerable``), Section 4.2,
Figure 3 (``fig:left``): "The distance effect, and what is left once it is removed".

(a) ECB SPF, one year ahead, rounds before 2026-04-01: the average individual
    variance W_t and the part the forecast gap predicts, the fitted envelope
    V(d) = a + b_-(-d)_+ + b_+(d)_+ of Table 2, first row (estimated on the
    rounds with consensus in [-1, 5]; 0.383 / 0.004 / 0.855 asserted).
(b) Normalized Uncertainty, forecaster by forecaster (equation eq:NU, lower arm
    set to zero): NU_it = sigma_it / sqrt(a + b_+ (d_it)_+), averaged over the
    round; 1 = as uncertain as the distance predicts. The paper's averages are
    asserted: 0.63 in 1999--2001, 0.94 in 2009--2019, 1.12 in 2024--2026.

Panel (c) of the paper's figure, the monthly market measure against its global
and euro-area fits, rests on licensed inflation-swap data and is not drawn here
(``restricted/README.md``). The round series of both panels is written to
``results/fig03_distance_free_rounds.csv``; the Normalized Uncertainty column is
the series the vector autoregression of Figure 4 uses.

Inputs:  the ECB-SPF round files, through the library's panel.
Outputs: ``figures/fig03_distance_free.{pdf,png}`` (panels a and b),
         ``results/fig03_distance_free.{json,md}``, ``results/fig03_distance_free_rounds.csv``.

Part of https://github.com/skimeur/normalized-uncertainty (MIT). If you use
this code, cite the paper above.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from _common import style

from nu_measures.exhibit import Exhibit, load_ecb_panel

TRIM = (-1.0, 5.0)
MAX_DATE = pd.Timestamp("2026-04-01")
PRINTED = {"a": 0.383, "b_minus": 0.004, "b_plus": 0.855, "NU_1999_2001": 0.63, "NU_2009_2019": 0.94, "NU_2024_2026": 1.12}
INK, MUTED, GRID, BLUE, ORANGE = "#1f1f1e", "#6b6a63", "#e4e3dd", "#2a78d6", "#eb6834"
RC = {"font.family": "serif", "font.size": 9, "axes.edgecolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
      "axes.linewidth": 0.6, "savefig.bbox": "tight", "savefig.dpi": 200, "pdf.fonttype": 42}


def main() -> None:
    ex = Exhibit(__file__)
    d = load_ecb_panel().rename(columns={"Mean_spd": "M", "Variance_spd": "V"}).dropna(subset=["M", "V"])
    d = d[(d.V > 0) & (d.Date < MAX_DATE)]
    S = d.groupby("Date").agg(W=("V", "mean"), mu=("M", "mean"))
    S["up"], S["dn"] = (S.mu - 2).clip(lower=0), (2 - S.mu).clip(lower=0)
    est = S[S.mu.between(*TRIM)]
    r = sm.OLS(est.W, sm.add_constant(est[["dn", "up"]])).fit()
    a, bm, bp = float(r.params["const"]), float(r.params["dn"]), float(r.params["up"])
    S["env"] = a + bm * S.dn + bp * S.up
    S["NU_round"] = np.sqrt(S.W / S.env)
    d = d[d.Date.isin(S.index)].copy()
    d["NU_i"] = np.sqrt(d.V) / np.sqrt(a + bp * (d.M - 2).clip(lower=0))
    S["NU"] = d.groupby("Date").NU_i.mean()
    yr = S.index.year
    avg = {"NU_1999_2001": float(S.NU[(yr >= 1999) & (yr <= 2001)].mean()),
           "NU_2009_2019": float(S.NU[(yr >= 2009) & (yr <= 2019)].mean()),
           "NU_2024_2026": float(S.NU[(yr >= 2024) & (yr <= 2026)].mean())}
    res = {"a": a, "b_minus": bm, "b_plus": bp, "n_envelope": int(r.nobs), "rounds": int(len(S)), **avg, "printed_in_paper": PRINTED}
    ex.say(f"envelope a {a:.3f} b- {bm:.3f} b+ {bp:.3f} (n {int(r.nobs)}); NU averages "
           + ", ".join(f"{k[3:].replace('_', '-')} {v:.2f}" for k, v in avg.items()))
    for k, v in PRINTED.items():
        assert round(res[k], 3 if k in ("a", "b_minus", "b_plus") else 2) == v, (k, res[k])
    S[["W", "mu", "env", "NU", "NU_round"]].to_csv(ex.results / f"{ex.name}_rounds.csv", float_format="%.10g")

    style(RC)
    fig, ax = plt.subplots(2, 1, figsize=(7.2, 5.1), gridspec_kw={"hspace": 0.45})
    ax[0].plot(S.index, S.W, color=INK, lw=1.4, label="Measured: average individual variance $W_t$")
    ax[0].plot(S.index, S.env, color=ORANGE, lw=1.6, ls="--", label="Distance effect: what the forecast gap predicts")
    ax[0].set_ylabel("pp$^2$")
    ax[0].set_title("(a) ECB SPF, one year ahead: measured uncertainty and the distance effect", loc="left", fontsize=9)
    ax[0].legend(frameon=False, fontsize=7.5, loc="upper left")
    ax[1].axhline(1, color=MUTED, lw=0.8, ls=":")
    ax[1].plot(S.index, S.NU, color=BLUE, lw=1.4)
    ax[1].set_ylabel("ratio")
    ax[1].set_title("(b) Distance-free uncertainty: Normalized Uncertainty (1 = as the distance predicts)", loc="left", fontsize=9)
    for k in ax:
        k.grid(axis="y", color=GRID, lw=0.5)
        k.set_axisbelow(True)
        for sp in ("top", "right"):
            k.spines[sp].set_visible(False)
    ex.save_figure(fig)
    ex.write_results(res, "Figure 3, panels (a) and (b) (December 2026 version) — the distance effect and Normalized Uncertainty")


if __name__ == "__main__":
    main()
