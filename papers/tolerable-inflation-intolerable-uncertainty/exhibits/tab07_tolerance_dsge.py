#!/usr/bin/env python3
"""Table 7 of the December 2026 version of *Tolerable Inflation, Intolerable Uncertainty*: no divine coincidence.

Paper: Vansteenberghe, E. (2026), *Tolerable Inflation, Intolerable Uncertainty*,
working paper, Banque de France (``vansteenberghe2026tolerable``), Section 5.1,
Table 7 (``tab:ignorance``): "Optimal tolerance with the slope and the shocks
unobserved: no divine coincidence"; the text's ranges 0.54--0.78, 0.58--0.87,
4--29% and 16--116%.

The textbook New Keynesian model of ``_nk_model.py`` (Gali 2015 calibration,
the high-gain limit of the paper's rule), the Phillips slope uniform on
[0.009, 0.029] and the supply share on [0.50, 0.75] (11 x 11 grid), tolerance on
a grid of 601 points over [-1, 2]. For each quarterly persistence of both
disturbances (0, 0.25, 0.5, 0.8): the average tolerance of a bank that sees each
impulse's composition, the average of the full-information optima ("share and
slope known"), the tolerance that minimizes the expected loss over the ranges
("nothing observed"), the minimax-regret tolerance, and the excess expected loss
of tolerating half of the nothing-observed optimum, or nothing. Theory only: no data.

Inputs:  none.
Outputs: ``tables/tab07_tolerance_dsge.tex``, ``results/tab07_tolerance_dsge.{json,md}``.

Part of https://github.com/skimeur/normalized-uncertainty (MIT). If you use
this code, cite the paper above.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

import _nk_model as M
import numpy as np

from nu_measures.exhibit import Exhibit

BETA, EPS, HG = 0.99, 9.0, 1e4
RHOS = (0.0, 0.25, 0.5, 0.8)
#: Printed in the paper, by persistence: seen, known, nothing observed, minimax regret, price of half, of none (%)
PRINTED = {0.0: (0.54, 0.53, 0.54, 0.58, 29, 116), 0.25: (0.64, 0.64, 0.66, 0.71, 24, 96),
           0.5: (0.75, 0.75, 0.78, 0.87, 16, 64), 0.8: (0.66, 0.65, 0.67, 0.83, 4, 16)}


def r2(v: float) -> float:
    """Two decimals, half up from the value at four decimals, as the paper's table was formatted.

    The tolerance grid has a step of 0.005, so values such as 0.575 sit exactly on the half."""
    return float(Decimal(f"{v:.4f}").quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def main() -> None:
    ex = Exhibit(__file__)
    K = np.linspace(*M.K_RANGE, 11)
    S = np.linspace(*M.S_RANGE, 11)
    LAM = np.linspace(-1, 2, 601)
    res, rows = {}, []
    for rho in RHOS:
        Lc = np.array([[[M.L_at(k, s, lm, rho, HG) for lm in LAM] for s in S] for k in K])
        EL = Lc.mean(axis=(0, 1))
        lb = LAM[EL.argmin()]
        regret = (Lc - Lc.min(axis=2)[..., None]).max(axis=(0, 1))
        c = 1 - BETA * rho
        seen = S[None, :] * (c / (EPS * K[:, None] + c**2))

        def expected(lm: float, rho: float = rho) -> float:
            return float(np.mean([[M.L_at(k, s, lm, rho, HG) for s in S] for k in K]))

        e_b = expected(lb)
        r = {"composition_seen": float(seen.mean()), "share_and_slope_known": float(LAM[Lc.argmin(axis=2)].mean()),
             "nothing_observed": float(lb), "minimax_regret": float(LAM[regret.argmin()]),
             "price_half_pct": 100 * (expected(0.5 * lb) / e_b - 1), "price_none_pct": 100 * (expected(0.0) / e_b - 1)}
        res[str(rho)] = r
        ex.say(f"rho {rho}: seen {r['composition_seen']:.4f} known {r['share_and_slope_known']:.4f} "
               f"nothing {r['nothing_observed']:.3f} minimax {r['minimax_regret']:.3f} "
               f"half {r['price_half_pct']:.0f}% none {r['price_none_pct']:.0f}%")
        got = (r2(r["composition_seen"]), r2(r["share_and_slope_known"]), r2(r["nothing_observed"]),
               r2(r["minimax_regret"]), round(r["price_half_pct"]), round(r["price_none_pct"]))
        assert got == PRINTED[rho], (rho, got, PRINTED[rho])
        rows.append(f"${rho:g}$ & ${got[0]:.2f}$ & ${got[1]:.2f}$ & "
                    f"${got[2]:.2f}$ & ${got[3]:.2f}$ & ${r['price_half_pct']:.0f}$ & "
                    f"${r['price_none_pct']:.0f}$" + r"\\")
    L = [r"\begin{table}[!htbp]\centering\small",
         r"\caption{Optimal tolerance with the slope and the shocks unobserved: no divine coincidence}\label{tab:ignorance}",
         r"\resizebox{\linewidth}{!}{%", r"\begin{tabular}{lcccccc}", r"\toprule",
         r" & \multicolumn{4}{c}{Optimal tolerance} & \multicolumn{2}{c}{Price of tolerating less (\%)}\\",
         r"\cmidrule(lr){2-5}\cmidrule(lr){6-7}",
         r"Persistence & composition seen & share and slope known & nothing observed & minimax regret & half & none\\",
         r"\midrule", *rows, r"\bottomrule", r"\end{tabular}}", r"\vspace{0.3em}",
         r"\parbox{\linewidth}{\footnotesize \textit{Notes:} textbook New Keynesian model (Appendix~\ref{app:dsge}), calibration of",
         r"\citet{Gali2015}; quarterly persistence of both disturbances; the slope uniform on $[0.009,0.029]$ and the",
         r"supply share on $[0.50,0.75]$. Tolerance is the share of the impulse that reaches inflation. ``Composition",
         r"seen'': the average tolerance of a bank that observes each impulse's composition. ``Share and slope known'':",
         r"the average of the optima over the two ranges. ``Nothing observed'': the tolerance that minimizes the expected",
         r"loss over the ranges; ``minimax regret'': the robust alternative. Price of tolerating less: the excess expected",
         r"loss, relative to the nothing-observed optimum, of tolerating half of it or nothing.}", r"\end{table}"]
    ex.write_table("\n".join(L) + "\n")
    ex.write_results({**res, "printed_in_paper": {str(k): v for k, v in PRINTED.items()}},
                     "Table 7 (December 2026 version) — optimal tolerance with the slope and the shocks unobserved")


if __name__ == "__main__":
    main()
