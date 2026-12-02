#!/usr/bin/env python3
"""Section 3.8 of the December 2026 version of *Tolerable Inflation, Intolerable Uncertainty*: the realized GARCH.

Paper: Vansteenberghe, E. (2026), *Tolerable Inflation, Intolerable Uncertainty*,
working paper, Banque de France (``vansteenberghe2026tolerable``), Section 3.8. This register
writes no exhibit: it recomputes the realized-inflation GARCH numbers the text quotes and
asserts them.

"On monthly inflation, a GARCH whose variance moves with the predictable part of the gap gives
the same answer: the upper term is about 8.0 (likelihood ratio 13.0, p = 0.0002), the lower one 0.11
(likelihood ratio 0.14)", and "with oil in the GARCH the upper term falls to about 4.7 but stays
significant (likelihood ratio 13.0) and one-sided".

Model: ``_level_garch.py`` (additive level-GARCH-in-mean, Student t, AR(6)). The monthly gap is
annualized month-on-month headline HICP (seasonally adjusted) minus 2.
(1) 1999:02--2026:10: delta+ and delta- with their single-arm likelihood-ratio tests.
(2) Oil, 1999:04--2026:09 (Brent ends 2026-09): the month-on-month change of Brent in euros
    enters the mean (current month) and the trigger (previous month), and the previous month's
    realized variance of daily Brent returns the variance equation.

Inputs:  ECB Data Portal ``HICP.M.U2.Y.000000.4F0.INX``; FRED ``DCOILBRENTEU`` and ``DEXUSEU``.
Outputs: ``results/results_realized_garch.{json,md}``.

Part of https://github.com/skimeur/normalized-uncertainty (MIT). If you use
this code, cite the paper above.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from _level_garch import test_arm

from nu_measures.exhibit import Exhibit, load_ecb_series, load_fred

P = 6
BASELINE = ("1999-02", "2026-10")
OIL = ("1999-04", "2026-09")


def data() -> tuple[pd.Series, pd.DataFrame]:
    s = load_ecb_series("HICP.M.U2.Y.000000.4F0.INX")
    d = (1200 * np.log(s).diff() - 2.0).dropna()
    bru, fx = load_fred("DCOILBRENTEU"), load_fred("DEXUSEU")
    bre = (bru / fx.reindex(bru.index).ffill()).dropna()

    def per(x):
        return x.set_axis(x.index.to_period("M"))

    C = pd.DataFrame({"dlb": per(100 * np.log(bre.resample("ME").mean()).diff()),
                      "rv2": per((100 * np.log(bru).diff()).pow(2).resample("ME").sum()) / 100})
    return d, C


def design(d: pd.Series, C: pd.DataFrame, a: str, b: str, pre=(), cont=(), varx=()):
    i0, i1 = d.index.get_loc(pd.Period(a, "M")), d.index.get_loc(pd.Period(b, "M"))
    idx = d.index[i0 - P:i1 + 1]
    y = d.reindex(idx).to_numpy()

    def lag(v, j):
        return np.r_[np.full(j, np.nan), v[:-j]]

    cols, xn = [np.ones(len(y))] + [lag(y, i) for i in range(1, P + 1)], ["c"] + [f"phi{i}" for i in range(1, P + 1)]
    Cl = C.shift(1)  # predetermined: month t-1
    for v in pre:
        cols.append(Cl[v].reindex(idx).to_numpy())
        xn.append(f"{v}_l1")
    kp = len(cols)
    for v in cont:
        cols.append(C[v].reindex(idx).to_numpy())
        xn.append(f"{v}_t")
    X = np.nan_to_num(np.column_stack(cols))
    W = np.nan_to_num(np.column_stack([Cl[v].reindex(idx).to_numpy() for v in varx])) if varx else None
    assert np.all(np.isfinite(y[P:])) and np.all(np.isfinite(np.column_stack(cols)[P:]))
    return y, X, kp, W, xn, [f"w_{v}_l1" for v in varx]


def main() -> None:
    ex = Exhibit(__file__)
    d, C = data()
    y, X, kp, W, xn, wn = design(d, C, *BASELINE)
    up = test_arm(y, X, kp, W, P, xn, wn, "delta_plus")
    dn = test_arm(y, X, kp, W, P, xn, wn, "delta_minus")
    y, X, kp, W, xn, wn = design(d, C, *OIL, pre=("dlb",), cont=("dlb",), varx=("rv2",))
    oil = test_arm(y, X, kp, W, P, xn, wn, "delta_plus")
    R = {"baseline_1999_02_2026_10": {"delta_plus": up["params"]["delta_plus"], "LR_delta_plus": up["LR"], "p_delta_plus": up["p"],
                                      "delta_minus": dn["params"]["delta_minus"], "LR_delta_minus": dn["LR"], "p_delta_minus": dn["p"],
                                      "n": up["n"], "llf": up["llf_full"], "params": up["params"]},
         "oil_1999_04_2026_09": {"delta_plus": oil["params"]["delta_plus"], "LR": oil["LR"], "p": oil["p"], "n": oil["n"],
                                 "llf": oil["llf_full"], "params": oil["params"]}}
    b, o = R["baseline_1999_02_2026_10"], R["oil_1999_04_2026_09"]
    ex.say(f"baseline (n {b['n']}): delta+ {b['delta_plus']:.3f} (LR {b['LR_delta_plus']:.2f}, p {b['p_delta_plus']:.4f}); "
           f"delta- {b['delta_minus']:.3f} (LR {b['LR_delta_minus']:.2f}, p {b['p_delta_minus']:.3f}); llf {b['llf']:.2f}")
    ex.say(f"with oil (n {o['n']}): delta+ {o['delta_plus']:.3f} (LR {o['LR']:.2f}, p {o['p']:.4f}); llf {o['llf']:.2f}")
    # The likelihood is almost flat along delta+ near its maximum: the original optimizer stopped at 7.967 and this
    # one at about 7.95, at the same log-likelihood (-717.73) and the same test (LR 13.02). The text prints about 8.0.
    assert abs(b["delta_plus"] - 7.967) < 0.02 and abs(b["llf"] + 717.73) < 0.01, b
    assert (round(b["LR_delta_plus"], 1), round(b["p_delta_plus"], 4)) == (13.0, 0.0002), b
    assert (round(b["delta_minus"], 2), round(b["LR_delta_minus"], 2)) == (0.11, 0.14), b
    # Same flat ridge with oil: optimizers stop between 4.61 and 4.76 at the same log-likelihood (-601.12) and the
    # same test (LR 12.98, p 0.0002); the text prints "about 4.7" with the likelihood ratio 13.0.
    assert 4.5 < o["delta_plus"] < 4.9 and abs(o["llf"] + 601.12) < 0.01 and round(o["LR"], 1) == 13.0 and o["p"] < 0.001, o
    ex.write_results(R, "Section 3.8 (December 2026 version) — the realized-inflation level-GARCH")


if __name__ == "__main__":
    main()
