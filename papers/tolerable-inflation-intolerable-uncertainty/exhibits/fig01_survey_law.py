#!/usr/bin/env python3
"""Figure 1 of the December 2026 version of *Tolerable Inflation, Intolerable Uncertainty*: the survey law.

Paper: Vansteenberghe, E. (2026), *Tolerable Inflation, Intolerable Uncertainty*,
working paper, Banque de France (``vansteenberghe2026tolerable``), Section 1,
Figure 1 (``fig:law``): "Forecasters' uncertainty is flat below the 2% target and
rises above it".

Each dot is one quarterly round of the ECB Survey of Professional Forecasters:
the consensus one-year-ahead forecast (the mean of the individual density means)
against the average individual variance W_t. The line is the two-arm law fitted
by OLS on the estimation sample (consensus inside [-1, 5], rounds formed before
2026-04-01, n = 109): W = a + b_-(2 - mu)_+ + b_+(mu - 2)_+. The 2022Q4 round,
whose consensus (5.0%) lies outside the range, is drawn hollow and not fitted;
the line is dashed beyond the fitted range. The script asserts the coefficients
the paper prints (0.383 / 0.004 / 0.855, R^2 0.705, n = 109) before drawing.

Inputs:  the ECB-SPF round files (``$NU_DATA_DIR/ecb_spf/rounds``), through the library's panel.
Outputs: ``figures/fig01_survey_law.{pdf,png}``, ``results/fig01_survey_law.{json,md}``.

Part of https://github.com/skimeur/normalized-uncertainty (MIT). If you use
this code, cite the paper above.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from _common import style

from nu_measures.exhibit import Exhibit, load_ecb_panel

TARGET = 2.0
TRIM = (-1.0, 5.0)
MAX_DATE = pd.Timestamp("2026-04-01")
PRINTED = {"a": 0.383, "b_minus": 0.004, "b_plus": 0.855, "r2": 0.705, "n": 109}
BLUE, DARK, ORANGE, GREY = "#1b6ca8", "#0b3d63", "#c2571a", "0.35"
RC = {"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.7,
      "pdf.fonttype": 42, "savefig.dpi": 300, "savefig.bbox": "tight"}


def rounds(panel: pd.DataFrame) -> pd.DataFrame:
    """Round-level consensus (mu) and average individual variance (W), rounds formed before the cutoff."""
    p = panel.rename(columns={"Mean_spd": "M", "Variance_spd": "V"}).dropna(subset=["M", "V"])
    p = p[p["V"] > 0]
    r = p.groupby("Date").agg(W=("V", "mean"), mu=("M", "mean"))
    return r[r.index < MAX_DATE].sort_index()


def fit_law(s: pd.DataFrame) -> dict:
    gap = s["mu"].to_numpy() - TARGET
    X = np.column_stack([np.ones(len(s)), np.clip(-gap, 0, None), np.clip(gap, 0, None)])
    y = s["W"].to_numpy()
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    u = y - X @ b
    r2 = 1.0 - (u @ u) / ((y - y.mean()) @ (y - y.mean()))
    return {"a": float(b[0]), "b_minus": float(b[1]), "b_plus": float(b[2]), "r2": float(r2), "n": int(len(s))}


def main() -> None:
    ex = Exhibit(__file__)
    r = rounds(load_ecb_panel())
    s = r[r["mu"].between(*TRIM)].copy()
    out = r[~r["mu"].between(*TRIM)]
    f = fit_law(s)
    ex.say(f"{f['n']} rounds, {s.index.min().date()}..{s.index.max().date()}: a {f['a']:.4f}  b- {f['b_minus']:+.4f}  "
           f"b+ {f['b_plus']:.4f}  R2 {f['r2']:.4f}; outside the range: {', '.join(str(d.date()) for d in out.index)}")
    assert f["n"] == PRINTED["n"], f
    for k in ("a", "b_minus", "b_plus", "r2"):
        assert round(f[k], 3) == PRINTED[k], (k, f[k])
    assert len(out) == 1 and out["mu"].iloc[0] > TRIM[1], out  # the 2022Q4 round only

    style(RC)
    fig, ax = plt.subplots(figsize=(6.4, 3.1))
    ax.grid(axis="y", color="0.9", lw=0.6, zorder=0)
    surge = (s.index + pd.DateOffset(months=1)).year.isin([2022, 2023])
    ax.scatter(s.loc[~surge, "mu"], s.loc[~surge, "W"], s=22, color=BLUE, alpha=0.75, edgecolor="white", linewidth=0.4,
               zorder=3, label="One survey round, 1999–2026")
    ax.scatter(s.loc[surge, "mu"], s.loc[surge, "W"], s=30, color=DARK, marker="D", edgecolor="white", linewidth=0.4,
               zorder=3, label="2022–23 rounds")
    ax.scatter(out["mu"], out["W"], s=34, facecolor="white", edgecolor=DARK, linewidth=1.1, zorder=3,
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
    ax.text(1.3, 1.25, "Below the target:\nuncertainty does not\nreact to the distance", ha="center", va="center",
            fontsize=8, color="0.2")
    ax.text(3.0, 2.35, "Above the target:\nuncertainty rises with\nthe expected overshoot", ha="center", va="center",
            fontsize=8, color="0.2")
    ax.set_xlim(0.6, 5.3)
    ax.set_ylim(0.0, 3.1)
    ax.set_xlabel("Expected inflation one year ahead (average across forecasters, %)")
    ax.set_ylabel("Forecasters' uncertainty\n(average variance of their\nprobability forecasts)")
    ax.legend(frameon=False, fontsize=7.5, loc="lower right", bbox_to_anchor=(1.0, 0.0))
    fig.tight_layout()
    ex.save_figure(fig)
    ex.write_results({**f, "rounds_outside_range": [str(d.date()) for d in out.index], "printed_in_paper": PRINTED},
                     "Figure 1 (December 2026 version) — the survey law")


if __name__ == "__main__":
    main()
