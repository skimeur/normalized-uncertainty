#!/usr/bin/env python3
"""Numbers the December 2026 version of *Tolerable Inflation, Intolerable Uncertainty* prints in its text.

Paper: Vansteenberghe, E. (2026), *Tolerable Inflation, Intolerable Uncertainty*,
working paper, Banque de France (``vansteenberghe2026tolerable``). This register
writes no exhibit: it recomputes, from public data, numbers the text quotes outside
the tables and figures, and asserts each against the printed value.

A. Section 3.7, the lower arm of the survey law by window: 1999--2016Q3 +0.13
   (t 2.6), 2016Q4--2026 -0.44 (t -3.3), without the rounds since 2024 -0.32
   (t -1.5); the upper arm 0.46 and 0.61; the symmetric restriction rejected in
   each window (p 0.005; p < 1e-4); full sample 0.004. HAC(4) with the
   small-sample correction, the convention of Tables 2 and 3.
B. Section 4.1, "Why the purge matters for inference": the share of the variance
   of the log raw measure (the round mean of individual standard deviations) that
   the distance predicts, 86% over the 31 rounds of 2018--2026 against 1% over the
   85 rounds of 1999--2019; over the loan window, the correlations of the raw
   measure with mean expected inflation (0.95), the deposit facility rate (0.28)
   and Normalized Uncertainty (-0.04).
C. Section 4.4, Barro's panel: raw volatility and mean inflation correlate at
   0.83 over the 408 country-periods and the other regressors explain 73% of it in
   the regression sample; for the purged measure 0.49 and 44%.
D. Section 4.4, the euro-area order of magnitude: the purged measure
   sigma/sqrt(1+|pi_bar|) of annual HICP inflation, 0.54 over 1999--2020 and 1.28
   over 2016--2025; at Table 5's column (5) coefficient the rise is worth 0.11
   point of annual growth (95% interval 0.01 to 0.20; other windows 0.07 to
   0.14); per capita growth averaged 1.1% a year over 1999--2025.
E. Section 2, Remark "What the data measure": US forecasters' uncertainty is not
   convex in expected inflation in 1968Q4--1979Q3, where the lottery is active
   (the quadratic term of Figure 2's specification, not positive).
   No longer printed: the sentence was cut from the Remark on 2 December 2026; kept as a check.
G. Section 3.5, the horizons: stacking the one-, two- and five-year equations on
   the common rounds (Driscoll-Kraay over rounds, 4 lags), the two- and five-year
   upper arms are 0.47 [0.29, 0.65] and 0.23 [0.13, 0.33] times the one-year arm;
   the five-year consensus rose by about a quarter of a point in 2022--2024; the
   five-year average variance rose from 0.65 (rounds before 2021Q4) to 0.98 (all
   twelve rounds of 2022--2024, 2022Q4 included); the five-year mean moves with the
   one-year gap on both sides (-0.29 and +0.14, both t 6.1).
H. Section 3.2, "The kink": the free breakpoint does not depend on how the open
   bins are closed, 1.87 with each histogram fitted as interval-censored normal
   (open bins as genuine censored intervals) and 1.83 on an interquartile measure
   ((IQR / 1.349)^2, quartiles by uniform-within-bin interpolation, densities with
   a quartile in an open bin dropped); round means, consensus in [-1, 5], rounds
   through 2026Q2; profile grid step 0.01 between the 5th and 95th percentiles.
I. Section 4.4, Barro's panel: (i) imposing a 2% reference, the one-sided
   sigma/sqrt(1+(pi_bar-2)_+) returns -0.131 (t -2.3; wild p 0.024) and the
   symmetric sigma/sqrt(1+|pi_bar-2|) the same sign with wild p 0.079 (column 5's
   specification); (ii) the rebuild footnote: in the column with the level and the
   raw volatility (his column 2) eleven of his thirteen controls fall within two of
   his standard errors, the two missed being fertility and the investment ratio; the
   interaction of initial income with human capital is -0.434 (0.146); R^2 0.60; the
   sample 241 country-periods; inflation alone -0.0170 (0.0048). Barro's published
   coefficients and standard errors are named constants (Barro 1995, the column with
   the inflation rate and its standard deviation).
J. Section 3.8: carried to the survey's horizon and units, the quarterly realized
   arm (Table 2, 0.377 per point of lagged gap, one quarter's innovation) is about
   1.5 over the four quarters of the survey's year, against 0.86 for the survey:
   forecasters widen their densities by roughly half to two-thirds of what outcomes
   justify (0.86 / 1.51 = 0.57). Read from Table 2's results file.
K. Section 3.2, the GDP-growth placebo: on the same survey's one-year real-GDP growth densities
   (the quarter two quarters after the round; moments at the bin midpoints, open bins one bin
   wide; round means; rounds through 2026Q2, consensus in [-6, 6]), with the distance measured
   from potential growth (the HP(1600) trend of quarterly real GDP, annualized, at the round's
   quarter), uncertainty rises on both sides of the benchmark: no flat side.
F. Appendix F, the textbook model: at phi_pi = 1.5 and the published slope the
   rule lets 2.4 times the impulse into inflation at lambda = 0; at a persistence
   of one half the fully informed tolerance runs from 0.49 to 1.13.

Inputs:  the ECB-SPF round files; ECB Data Portal ``FM.D.U2.EUR.4F.KR.DFR.LEV``
         (daily deposit facility rate); the Barro--Lee and Global Macro Database
         files of Table 5; ``eurostat/prc_hicp_aind_EA.csv`` and
         ``eurostat/nama_10_pc_EA20.csv`` (annual, see data/README.md); the
         Philadelphia Fed workbook (Figure 2's rounds).
Outputs: ``results/results_text_numbers.{json,md}``.

Part of https://github.com/skimeur/normalized-uncertainty (MIT). If you use
this code, cite the paper above.
"""

from __future__ import annotations

import re

import _nk_model as M
import fig02_us_spf_eras as F2
import numpy as np
import pandas as pd
import statsmodels.api as sm
import tab05_barro as T5
from scipy import stats
from scipy.optimize import minimize
from tab07_tolerance_dsge import r2 as half_up

from nu_measures import econometrics as ec
from nu_measures import io_us_spf, paths, series
from nu_measures.exhibit import _EXTENT, Exhibit, load_ecb_panel, load_ecb_series

TRIM = (-1.0, 5.0)
MAX_DATE = pd.Timestamp("2026-04-01")
LOAN_WINDOW = ("2018-07-01", "2026-03-31")


def survey_rounds() -> tuple[pd.DataFrame, pd.DataFrame]:
    d = load_ecb_panel().rename(columns={"Mean_spd": "M", "Variance_spd": "V"}).dropna(subset=["M", "V"])
    d = d[(d.V > 0) & (d.Date < MAX_DATE)]
    S = d.groupby("Date").agg(W=("V", "mean"), mu=("M", "mean"))
    return d, S


def arms(x: pd.DataFrame) -> dict:
    g = x.mu - 2
    m = sm.OLS(x.W, sm.add_constant(pd.DataFrame({"bm": (-g).clip(lower=0), "bp": g.clip(lower=0)}))).fit(
        cov_type="HAC", cov_kwds={"maxlags": 4, "use_correction": True})
    p = float(np.ravel(m.t_test("bp - bm = 0").pvalue)[0])
    return {"n": int(m.nobs), "b_minus": float(m.params.bm), "t_minus": float(m.tvalues.bm), "b_plus": float(m.params.bp),
            "t_plus": float(m.tvalues.bp), "p_symmetric": p}


def part_a(S: pd.DataFrame) -> dict:
    s = S[S.mu.between(*TRIM)]
    late = s[s.index >= "2016-10-01"]
    out = {"full": arms(s), "1999_2016Q3": arms(s[s.index < "2016-10-01"]), "2016Q4_2026": arms(late),
           "2016Q4_2023": arms(late[late.index < "2024-01-01"])}
    chk = [(out["full"]["b_minus"], 3, 0.004), (out["1999_2016Q3"]["b_minus"], 2, 0.13), (out["1999_2016Q3"]["t_minus"], 1, 2.6),
           (out["2016Q4_2026"]["b_minus"], 2, -0.44), (out["2016Q4_2026"]["t_minus"], 1, -3.3),
           (out["2016Q4_2023"]["b_minus"], 2, -0.32), (out["2016Q4_2023"]["t_minus"], 1, -1.5),
           (out["1999_2016Q3"]["b_plus"], 2, 0.46), (out["2016Q4_2026"]["b_plus"], 2, 0.61),
           (out["1999_2016Q3"]["p_symmetric"], 3, 0.005)]
    for v, k, printed in chk:
        assert round(v, k) == printed, (v, printed)
    assert out["2016Q4_2026"]["p_symmetric"] < 1e-4
    return out


def part_b(d: pd.DataFrame, S: pd.DataFrame) -> dict:
    est = S[S.mu.between(*TRIM)]
    g = est.mu - 2
    b = sm.OLS(est.W, sm.add_constant(pd.DataFrame({"dn": (-g).clip(lower=0), "up": g.clip(lower=0)}))).fit().params
    x = d[d.Date.isin(S.index)].copy()
    x["sd"] = np.sqrt(x.V)
    x["Vfit"] = b["const"] + b["up"] * (x.M - 2).clip(lower=0)
    x["NU"] = x.sd / np.sqrt(x.Vfit)
    R = x.groupby("Date").agg(raw=("sd", "mean"), NU=("NU", "mean"), mu=("M", "mean"), sdfit=("Vfit", lambda v: np.sqrt(v).mean()))
    dfr = load_ecb_series("FM.D.U2.EUR.4F.KR.DFR.LEV", start="1999-01")
    dfr = pd.DataFrame({"Date": dfr.index.to_timestamp(), "DFR": dfr.to_numpy()})
    R = pd.merge_asof(R.reset_index().sort_values("Date"), dfr.sort_values("Date"), on="Date")

    def share(z):
        return float(np.corrcoef(np.log(z.raw), np.log(z.sdfit))[0, 1] ** 2)

    win = R[(R.Date >= LOAN_WINDOW[0]) & (R.Date <= LOAN_WINDOW[1])]
    pre = R[R.Date < "2020-01-01"]
    out = {"loan_window": {"rounds": int(len(win)), "share_predicted_by_distance": share(win), "corr_raw_mu": float(win.raw.corr(win.mu)),
                           "corr_raw_dfr": float(win.raw.corr(win.DFR)), "corr_raw_nu": float(win.raw.corr(win.NU))},
           "1999_2019": {"rounds": int(len(pre)), "share_predicted_by_distance": share(pre)}}
    w = out["loan_window"]
    assert (w["rounds"], round(100 * w["share_predicted_by_distance"]), round(w["corr_raw_mu"], 2), round(w["corr_raw_dfr"], 2),
            round(w["corr_raw_nu"], 2)) == (31, 86, 0.95, 0.28, -0.04), w
    assert (out["1999_2019"]["rounds"], round(100 * out["1999_2019"]["share_predicted_by_distance"])) == (85, 1), out["1999_2019"]
    return out


def part_c(ex: Exhibit) -> dict:
    d = T5.load_panel(ex)
    out = {"country_periods": int(len(d))}
    for u in ("raw", "purged"):
        _, m = T5.fit(d, u, True)
        reg = m["reg"]
        r = sm.OLS(reg[u], sm.add_constant(reg.drop(columns=["Y", u]))).fit()
        out[u] = {"corr_with_mean_inflation": float(d[u].corr(d["pi_bar"])), "r2_on_other_regressors": float(r.rsquared),
                  "regression_sample": int(len(reg))}
    assert out["country_periods"] == 408
    assert (round(out["raw"]["corr_with_mean_inflation"], 2), round(100 * out["raw"]["r2_on_other_regressors"])) == (0.83, 73), out
    assert (round(out["purged"]["corr_with_mean_inflation"], 2), round(100 * out["purged"]["r2_on_other_regressors"])) == (0.49, 44), out
    return out


def eurostat_annual(name: str) -> pd.Series:
    path = paths.require(paths.eurostat_csv(name), f"the Eurostat file {name}.csv (see data/README.md)")
    x = pd.read_csv(path, usecols=["TIME_PERIOD", "OBS_VALUE"])
    return pd.Series(x.OBS_VALUE.astype(float).to_numpy(), index=x.TIME_PERIOD.astype(int)).sort_index()


def part_d(ex: Exhibit) -> dict:
    d = T5.load_panel(ex)
    c5, _ = T5.fit(d, "purged", True)
    b, se = c5["purged"]["b"], c5["purged"]["se"]
    p = eurostat_annual("prc_hicp_aind_EA")
    pi = (100 * np.log(p / p.shift(1))).dropna()

    def purged(a: int, z: int) -> float:
        x = pi.loc[a:z]
        return float(x.std(ddof=1) / np.sqrt(1 + abs(x.mean())))

    w = {f"{a}-{z}": purged(a, z) for a, z in ((1999, 2008), (1999, 2020), (2011, 2020), (2016, 2025), (2021, 2025))}
    rise = w["2016-2025"] - w["1999-2020"]
    # the purged measure is in percentage points and the coefficient multiplies it as such (Table 5's units)
    effect = -b * rise
    lo, hi = -(b + 1.96 * se) * rise, -(b - 1.96 * se) * rise
    others = [-b * (w[r] - w[f]) for r, f in (("2016-2025", "2011-2020"), ("2021-2025", "1999-2020"),
                                                     ("2016-2025", "1999-2008"), ("2021-2025", "2011-2020"))]
    g = eurostat_annual("nama_10_pc_EA20").loc[1999:2025]
    out = {"purged_by_window": w, "effect_pp": effect, "interval_95_pp": [lo, hi], "other_windows_pp": others,
           "per_capita_growth_1999_2025": float(g.mean()), "coefficient_col5": {"b": b, "se": se}}
    assert (round(w["1999-2020"], 2), round(w["2016-2025"], 2), round(effect, 2)) == (0.54, 1.28, 0.11), out
    assert (round(lo, 2), round(hi, 2)) == (0.01, 0.20), out
    assert (round(min(others), 2), round(max(others), 2)) == (0.07, 0.14), out
    assert round(out["per_capita_growth_1999_2025"], 1) == 1.1, out
    return out


def part_e() -> dict:
    raw = io_us_spf.read_sheet(paths.require(paths.us_spf_workbook(), "the Philadelphia Fed workbook"), "PRPGDP")
    raw["q"] = raw.YEAR * 10 + raw.QUARTER
    rd = F2.rounds(F2.individual(raw))
    z = rd[rd.era == "E1"].copy()
    z["pie2"] = z.pie**2
    X = pd.concat([z[["pie", "pie2"]], pd.get_dummies(z.regime, prefix="reg", drop_first=True, dtype=float),
                   pd.get_dummies(z.Q, prefix="Q", drop_first=True, dtype=float), z[["nextyr"]]], axis=1)
    X = sm.add_constant(X.loc[:, X.std() > 0])
    r = sm.OLS(z.W, X).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    b2, se2 = float(r.params.pie2), float(r.bse.pie2)
    out = {"rounds": int(r.nobs), "b_quadratic": b2, "se_quadratic": se2, "p_one_sided_convex": float(1 - stats.norm.cdf(b2 / se2))}
    assert out["rounds"] == 44 and b2 <= 0, out  # not convex
    return out


def part_g(d: pd.DataFrame) -> dict:
    w = series.to_wide(series.ecb_spf_series(paths.ecb_spf_rounds(), through=_EXTENT["ecb_spf"])).reset_index()
    w["Date"] = pd.to_datetime(w["Date"])
    w = w[w.Date < MAX_DATE].set_index("Date")
    w["yr"] = (w.index + pd.DateOffset(months=1)).year
    r = d.groupby("Date").agg(mu=("M", "mean")).join(w[["W_1Y", "W_2Y", "W_5Y", "level_5Y"]])
    r = r[r.mu.between(*TRIM)].copy()
    r["up"], r["dn"] = (r.mu - 2).clip(lower=0), (2 - r.mu).clip(lower=0)
    c = r.dropna(subset=["W_5Y"])
    rows = []
    for h in ("1Y", "2Y", "5Y"):
        s = pd.DataFrame({"y": c[f"W_{h}"].to_numpy(), "t": np.arange(len(c))})
        for k in ("1Y", "2Y", "5Y"):
            s[f"c_{k}"], s[f"dn_{k}"], s[f"up_{k}"] = float(h == k), c.dn.to_numpy() * (h == k), c.up.to_numpy() * (h == k)
        rows.append(s)
    st = pd.concat(rows, ignore_index=True).sort_values("t")
    m = sm.OLS(st.y, st[[k for k in st.columns if k[:2] in ("c_", "dn", "up")]]).fit(
        cov_type="hac-groupsum", cov_kwds={"time": st.t.to_numpy(), "maxlags": 4})
    b, V, names = m.params, m.cov_params().to_numpy(), list(m.params.index)
    ratios = {}
    for h in ("2Y", "5Y"):
        rr = b[f"up_{h}"] / b["up_1Y"]
        grad = np.zeros(len(b))
        grad[names.index(f"up_{h}")], grad[names.index("up_1Y")] = 1 / b["up_1Y"], -b[f"up_{h}"] / b["up_1Y"] ** 2
        se = float(np.sqrt(grad @ V @ grad))
        ratios[h] = {"ratio": float(rr), "interval_95": [float(rr - 1.96 * se), float(rr + 1.96 * se)], "common_rounds": int(len(c))}
    pre, epi = w.index < "2021-09-01", w.yr.between(2022, 2024)
    lv = sm.OLS(r.level_5Y, sm.add_constant(r[["dn", "up"]]), missing="drop").fit(
        cov_type="HAC", cov_kwds={"maxlags": 4, "use_correction": True})
    out = {"ratios": ratios, "W_5Y_before_2021Q4": float(w.loc[pre, "W_5Y"].mean()), "W_5Y_2022_2024": float(w.loc[epi, "W_5Y"].mean()),
           "level_5Y_rise_2022_2024": float(r.loc[r.index.isin(w.index[epi]), "level_5Y"].mean() - r.loc[r.index < "2021-09-01", "level_5Y"].mean()),
           "level_5Y_arms": {"b_minus": float(lv.params.dn), "t_minus": float(lv.tvalues.dn), "b_plus": float(lv.params.up),
                             "t_plus": float(lv.tvalues.up)}}
    for h, (rr, lo, hi) in {"2Y": (0.47, 0.29, 0.65), "5Y": (0.23, 0.13, 0.33)}.items():
        x = ratios[h]
        assert (round(x["ratio"], 2), round(x["interval_95"][0], 2), round(x["interval_95"][1], 2)) == (rr, lo, hi), x
    assert (round(out["W_5Y_before_2021Q4"], 2), round(out["W_5Y_2022_2024"], 2)) == (0.65, 0.98), out
    assert round(out["level_5Y_rise_2022_2024"], 2) == 0.25, out
    a = out["level_5Y_arms"]
    assert (round(a["b_minus"], 2), round(a["b_plus"], 2), round(abs(a["t_minus"]), 1), round(a["t_plus"], 1)) == (-0.29, 0.14, 6.1, 6.1), a
    return out


def _bins(cols: list[str]) -> list[tuple[str, float, float]]:
    """Bin edges from the ECB round files' column names (F<lo>T<hi>, T<hi>, F<lo>; N = negative; one decimal)."""
    out = []
    for c in cols:
        cc = c.strip()
        m1 = re.match(r"^F(N?)(\d+)_(\d+)T(N?)(\d+)_(\d+)$", cc)
        m2 = re.match(r"^T(N?)(\d+)_(\d+)$", cc)
        m3 = re.match(r"^F(N?)(\d+)_(\d+)$", cc)

        def val(neg, a, b):
            return (-1 if neg else 1) * (int(a) + int(b) / 10.0)

        if m1:
            out.append((c, val(m1.group(1) == "N", m1.group(2), m1.group(3)), val(m1.group(4) == "N", m1.group(5), m1.group(6)) + 0.1))
        elif m2:
            out.append((c, -np.inf, val(m2.group(1) == "N", m2.group(2), m2.group(3)) + 0.1))
        elif m3:
            out.append((c, val(m3.group(1) == "N", m3.group(2), m3.group(3)), np.inf))
    return out


def _censored_normal(p: np.ndarray, edges: list[tuple[float, float]]) -> tuple[float, float]:
    from scipy.stats import norm

    mid = np.array([(lo if np.isfinite(lo) else hi - 0.5) + ((hi - lo) / 2 if np.isfinite(lo) and np.isfinite(hi) else 0.25)
                    for lo, hi in edges])
    m0 = float((p * mid).sum())
    s0 = max(float(np.sqrt((p * (mid - m0) ** 2).sum())), 0.15)

    def nll(th):
        mu, s = th[0], np.exp(th[1])
        ll = 0.0
        for pi, (lo, hi) in zip(p, edges, strict=True):
            if pi <= 0:
                continue
            if not np.isfinite(lo):
                P = norm.cdf((hi - mu) / s)
            elif not np.isfinite(hi):
                P = 1 - norm.cdf((lo - mu) / s)
            else:
                P = norm.cdf((hi - mu) / s) - norm.cdf((lo - mu) / s)
            ll += pi * np.log(max(P, 1e-12))
        return -ll

    r = minimize(nll, [m0, np.log(s0)], method="Nelder-Mead", options={"xatol": 1e-4, "fatol": 1e-8, "maxiter": 400})
    return float(r.x[0]), float(np.exp(r.x[1]))


def _iqr(p: np.ndarray, edges: list[tuple[float, float]]) -> float | None:
    cum = np.cumsum(p)

    def q(alpha):
        i = int(np.searchsorted(cum, alpha))
        if i >= len(p):
            return None
        lo, hi = edges[i]
        if not np.isfinite(lo) or not np.isfinite(hi):
            return None
        prev = cum[i - 1] if i > 0 else 0.0
        return lo + (alpha - prev) / max(p[i], 1e-12) * (hi - lo)

    q1, q3 = q(0.25), q(0.75)
    return None if q1 is None or q3 is None else q3 - q1


def part_h() -> dict:
    MON = {1: "Dec", 2: "Mar", 3: "Jun", 4: "Sep"}
    rows = []
    for fp in sorted(paths.ecb_spf_rounds().glob("*Q*.csv")):
        m = re.match(r"(\d{4})Q(\d)\.csv$", fp.name)
        if not m:
            continue
        yr, qq = int(m.group(1)), int(m.group(2))
        if pd.Period(f"{yr}Q{qq}") > pd.Period("2026Q2"):
            continue
        target = f"{yr if qq == 1 else yr + 1}{MON[qq]}"
        raw = pd.read_csv(fp, skiprows=1, dtype=str)
        raw.columns = [c.strip() for c in raw.columns]
        bins = _bins(list(raw.columns))
        edges = [(lo, hi) for _, lo, hi in bins]
        for _, r in raw[raw.TARGET_PERIOD.astype(str).str.strip() == target].iterrows():
            p = np.array([pd.to_numeric(r[c], errors="coerce") for c, _, _ in bins], float)
            tot = np.nansum(p)
            if tot < 90 or tot > 110:
                continue
            p = np.nan_to_num(p) / tot
            k = int(np.argmax(p))
            if (p > 0).sum() == 1 and (not np.isfinite(edges[k][0]) or not np.isfinite(edges[k][1])):
                continue
            mu, s = _censored_normal(p, edges)
            rows.append({"round": f"{yr}Q{qq}", "mu": mu, "v_cn": s * s, "iqr": _iqr(p, edges)})
    df = pd.DataFrame(rows)
    g = df.groupby("round").agg(v_cn=("v_cn", "mean"), mu=("mu", "mean"))
    iq = df.dropna(subset=["iqr"]).assign(v_iqr=lambda x: (x.iqr.astype(float) / 1.349) ** 2)
    g = g.join(iq.groupby("round").v_iqr.mean())
    g = g[g.mu.between(*TRIM)]
    out = {}
    for name, col in (("censored_normal", "v_cn"), ("interquartile", "v_iqr")):
        z = g.dropna(subset=[col])
        mu, y = z.mu.to_numpy(), z[col].to_numpy()
        grid = np.arange(np.quantile(mu, 0.05), np.quantile(mu, 0.95), 0.01)
        ssr = []
        for c in grid:
            X = np.column_stack([np.ones(len(mu)), np.maximum(c - mu, 0), np.maximum(mu - c, 0)])
            u = y - X @ np.linalg.lstsq(X, y, rcond=None)[0]
            ssr.append(u @ u)
        ssr = np.array(ssr)
        inset = grid[(ssr - ssr.min()) / (ssr.min() / (len(mu) - 3)) <= 3.84]
        out[name] = {"rounds": int(len(z)), "kink": float(grid[np.argmin(ssr)]), "set_95": [float(inset.min()), float(inset.max())]}
    assert (round(out["censored_normal"]["kink"], 2), round(out["interquartile"]["kink"], 2)) == (1.87, 1.83), out
    return out


#: Barro (1995), the column with the inflation rate and its standard deviation: coefficient and standard error
BARRO_PUBLISHED = {"lgdp": (-0.0242, 0.0030), "sm": (0.0145, 0.0036), "sf": (-0.0100, 0.0049), "llife": (0.0354, 0.0121),
                   "xint": (-0.44, 0.17), "lfert": (-0.0175, 0.0053), "gcons": (-0.116, 0.027), "geduc": (0.112, 0.089),
                   "bmp": (-0.0125, 0.0051), "tot": (0.127, 0.028), "inv": (0.020, 0.022), "dem": (0.063, 0.025),
                   "dem2": (-0.063, 0.022)}


def part_i(ex: Exhibit) -> dict:
    d = T5.load_panel(ex)
    pp = 100 * d["pi_bar"]
    d["purged_one_sided_2"] = d["sig"] / np.sqrt(1 + (pp - 2).clip(lower=0))
    d["purged_symmetric_2"] = d["sig"] / np.sqrt(1 + (pp - 2).abs())
    out = {}
    for u in ("purged_one_sided_2", "purged_symmetric_2"):
        c, m = T5.fit(d, u, True)
        j = m["names"].index(u)
        p = ec.wild_cluster_p(m["reg"]["Y"].to_numpy(), m["reg"][m["names"]].to_numpy(), m["grp"], j,
                              draws=T5.BOOTSTRAP["draws"], seed=T5.BOOTSTRAP["seed"], add_one=False)
        out[u] = {"b": c[u]["b"], "t": c[u]["t"], "wild_p": float(p)}
    c4, m4 = T5.fit(d, "raw", True)
    within = sorted(k for k, (b, s) in BARRO_PUBLISHED.items() if abs(c4[k]["b"] - b) <= 2 * s)
    c1, m1 = T5.fit(d, None, True)
    out["rebuild"] = {"within_two_se": len(within), "missed": sorted(set(BARRO_PUBLISHED) - set(within)),
                      "interaction": [c4["xint"]["b"], c4["xint"]["se"]], "r2": m4["r2"], "n": m4["n"],
                      "inflation_alone": [c1["pi_bar"]["b"], c1["pi_bar"]["se"]]}
    o, s = out["purged_one_sided_2"], out["purged_symmetric_2"]
    assert (round(o["b"], 3), round(o["t"], 1), round(o["wild_p"], 3)) == (-0.131, -2.3, 0.024), o
    assert s["b"] < 0 and round(s["wild_p"], 3) == 0.079, s
    r = out["rebuild"]
    assert r["within_two_se"] == 11 and r["missed"] == ["inv", "lfert"] and r["n"] == 241, r
    assert (round(r["interaction"][0], 3), round(r["interaction"][1], 3), round(r["r2"], 2)) == (-0.434, 0.146, 0.60), r
    assert (round(r["inflation_alone"][0], 4), round(r["inflation_alone"][1], 4)) == (-0.0170, 0.0048), r
    return out


def part_j(ex: Exhibit) -> dict:
    import json

    tab2 = json.loads((ex.results / "tab02_arms_by_source.json").read_text())
    realized = tab2["realized_inflation_squared_ar1_innovation"]["b_plus"]
    survey = tab2["ECB_W"]["b_plus"]
    out = {"realized_quarterly_b_plus": realized, "realized_at_survey_horizon": 4 * realized, "survey_b_plus": survey,
           "survey_over_realized": survey / (4 * realized)}
    assert round(out["realized_at_survey_horizon"], 1) == 1.5 and 0.5 <= out["survey_over_realized"] <= 2 / 3, out
    return out


def part_k() -> dict:
    from statsmodels.tsa.filters.hp_filter import hpfilter

    from nu_measures.exhibit import load_real_gdp

    rows = []
    for fp in sorted(paths.ecb_spf_rounds().glob("*Q*.csv")):
        m = re.match(r"(\d{4})Q(\d)\.csv$", fp.name)
        if not m:
            continue
        rq = pd.Period(f"{m.group(1)}Q{m.group(2)}")
        if rq > pd.Period("2026Q2"):
            continue
        lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
        start = [i for i, line in enumerate(lines) if line.upper().startswith("GROWTH EXPECTATIONS")]
        if not start:
            continue
        import io

        df = pd.read_csv(io.StringIO("\n".join(lines[start[0] + 1:])), dtype=str)
        df.columns = [c.strip() for c in df.columns]
        tq = rq + 2
        sub = df[df.TARGET_PERIOD.astype(str).str.strip() == f"{tq.year}Q{tq.quarter}"]
        bins = _bins(list(df.columns))
        width = float(np.median([hi - lo for _, lo, hi in bins if np.isfinite(lo) and np.isfinite(hi)]))
        mid = np.array([(lo + hi) / 2 if np.isfinite(lo) and np.isfinite(hi) else (hi - width / 2 if not np.isfinite(lo) else lo + width / 2)
                        for _, lo, hi in bins])
        for _, r in sub.iterrows():
            p = np.array([pd.to_numeric(r[c], errors="coerce") for c, _, _ in bins], float)
            tot = np.nansum(p)
            if not 95 < tot < 105:
                continue
            p = np.nan_to_num(p) / tot
            mu = float(p @ mid)
            rows.append((rq, mu, float(p @ (mid - mu) ** 2)))
    G = pd.DataFrame(rows, columns=["Q", "mu", "V"]).groupby("Q").agg(W=("V", "mean"), mu=("mu", "mean"))
    gdp = load_real_gdp()
    y = np.log(gdp.set_axis(gdp.index.to_period("Q")))
    _, trend = hpfilter(y, lamb=1600)
    G["pot"] = (400 * trend.diff()).reindex(G.index).to_numpy()
    G = G.dropna()
    G = G[G.mu.between(-6, 6)]
    gap = G.mu - G.pot
    X = sm.add_constant(pd.DataFrame({"bm": (-gap).clip(lower=0), "bp": gap.clip(lower=0)}))
    fit = sm.OLS(G.W, X).fit(cov_type="HAC", cov_kwds={"maxlags": 4, "use_correction": True})
    out = {"rounds": int(fit.nobs), "b_minus": float(fit.params.bm), "t_minus": float(fit.tvalues.bm), "b_plus": float(fit.params.bp),
           "t_plus": float(fit.tvalues.bp), "p_symmetric": float(np.ravel(fit.t_test("bp - bm = 0").pvalue)[0])}
    assert (round(out["b_minus"], 2), round(out["t_minus"], 1), round(out["b_plus"], 2), round(out["t_plus"], 1)) == (0.90, 3.1, 0.58, 3.4), out
    return out


def part_f() -> dict:
    lam0 = float(M.pass_through(np.mean(M.K_RANGE), np.mean(M.S_RANGE), 0.0, 0.5, 1.5))
    K, S = np.linspace(*M.K_RANGE, 11), np.linspace(*M.S_RANGE, 11)
    LAM = np.linspace(-1, 2, 601)
    Lc = np.array([[[M.L_at(k, s, lm, 0.5, 1e4) for lm in LAM] for s in S] for k in K])
    opt = LAM[Lc.argmin(axis=2)]
    out = {"pass_through_at_lambda0_phi1.5": lam0, "full_information_band_rho0.5": [float(opt.min()), float(opt.max())]}
    # the band ends sit on the 0.005 grid (0.485, 1.125): the text rounds half up, as Table 7 does
    assert round(lam0, 1) == 2.4 and (half_up(opt.min()), half_up(opt.max())) == (0.49, 1.13), out
    return out


def main() -> None:
    ex = Exhibit(__file__)
    d, S = survey_rounds()
    R = {"A_lower_arm_by_window": part_a(S), "B_purge_inference": part_b(d, S), "C_barro_collinearity": part_c(ex),
         "D_euro_area_magnitude": part_d(ex), "E_us_not_convex_1968_79": part_e(), "F_model": part_f(),
         "G_horizons": part_g(d), "H_kink_without_closing_the_bins": part_h(),
         "I_barro_reference_and_rebuild": part_i(ex),
         "J_realized_at_survey_horizon": part_j(ex),
         "K_gdp_growth_placebo": part_k()}
    for k, v in R.items():
        ex.say(f"{k}: {v}")
    ex.write_results(R, "Numbers printed in the text of the December 2026 version")


if __name__ == "__main__":
    main()
