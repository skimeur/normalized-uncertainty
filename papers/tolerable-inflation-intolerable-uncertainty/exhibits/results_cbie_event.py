#!/usr/bin/env python3
"""Appendix G of the December 2026 version of *Tolerable Inflation, Intolerable Uncertainty*:
inflation variability around major increases in central-bank independence.

Paper: Vansteenberghe, E. (2026), *Tolerable Inflation, Intolerable Uncertainty*,
working paper, Banque de France (``vansteenberghe2026tolerable``), Introduction
("a delay of about five years") and Appendix G. This register writes no exhibit:
it recomputes the event study and asserts the numbers the appendix prints.

Design. A reform is a country's first annual rise of at least 0.10 in the
central-bank independence index of Romelli (2022, 2025 update); reforms dated
1965 or later, the country covered by the index from five years before. Annual
CPI inflation (Global Macro Database, 1960--2025, trimmed to [-20, 200]) is cut
into non-overlapping five-year blocks aligned on the reform year g. In each
block, the log standard deviation of inflation (total) is split exactly into a
level part 0.5 log(1 + |pi_bar|), the deflator of Table 5, and a distance-free
part (total minus level). Each window is compared with the block [g-5, g-1]
before the reform, against countries not yet reformed at the window's end
(Callaway and Sant'Anna 2021), with an outcome regression on the pre-reform level
and distance-free parts. Standard errors and p-values from a pairs bootstrap over
countries (999 draws). Seven variants: no conditioning; thresholds 0.05 and 0.20;
AR(1) innovations in place of inflation; the deflator sqrt(1 + |pi_bar - 2|);
reformers with pre-reform inflation at or below 10%; windows ending by 2019.
Holm's correction runs across the four windows (-10..-6, 0..4, 5..9, 10..14).

This is a faithful port of the script that produced the paper's numbers
(``s3_event.py``, mode ``abs``); the bootstrap seed and draw order are kept.

Inputs:  ``$NU_DATA_DIR/crosscountry/gmd*.parquet`` (Global Macro Database, columns
         ISO3, year, infl) and ``$NU_DATA_DIR/crosscountry/CBIData_Romelli_2025.csv``
         (https://cbidata.org; columns iso_a3, year, cbie_index); see data/README.md.
Outputs: ``results/results_cbie_event.{json,md}``.

Part of https://github.com/skimeur/normalized-uncertainty (MIT). If you use
this code, cite the paper above.
"""

from __future__ import annotations

import os

import numpy as np
import pandas as pd

from nu_measures import paths
from nu_measures.exhibit import Exhibit

BOOT = int(os.environ.get("CBIE_BOOT", 999))
SEED = 20261118
Y0, Y1 = 1960, 2025
INFL_LOWER, INFL_UPPER = -20.0, 200.0
MIN_CTRL = 10
K = ["y_tot", "y_lev", "y_nu", "y_tot_ar", "y_nu_ar", "y_lev_abs", "y_nu_abs", "pibar", "y_nu_ar_abs"]
VERSIONS = {  # name: (total, level, distance-free)
    "abs": ("y_tot", "y_lev_abs", "y_nu_abs"),            # the paper's deflator sqrt(1+|pi|)
    "ar1_abs": ("y_tot_ar", "y_lev_abs", "y_nu_ar_abs"),  # AR(1) innovations
    "minus2": ("y_tot", "y_lev", "y_nu"),                 # deflator sqrt(1+|pi-2|)
}
SPECS = [  # name, threshold, options
    ("main", 0.10, dict(ver="abs", cov=True)),
    ("unconditional", 0.10, dict(ver="abs", cov=False)),
    ("threshold 0.05", 0.05, dict(ver="abs", cov=True)),
    ("threshold 0.20", 0.20, dict(ver="abs", cov=True)),
    ("AR(1) innovations", 0.10, dict(ver="ar1_abs", cov=True)),
    ("deflator sqrt(1+|pi-2|)", 0.10, dict(ver="minus2", cov=True)),
    ("pre-reform inflation <= 10", 0.10, dict(ver="abs", cov=True, base_pi_max=10)),
    ("windows ending by 2019", 0.10, dict(ver="abs", cov=True, last_year=2019)),
]
WINDOWS = [("-2", "-10 to -6"), ("0", "0 to 4"), ("1", "5 to 9"), ("2", "10 to 14")]


def annual() -> pd.DataFrame:
    f = sorted(paths.crosscountry_dir().glob("gmd*.parquet")) or sorted(paths.crosscountry_dir().glob("gmd*.csv"))
    paths.require(f[0] if f else paths.crosscountry_dir() / "gmd.parquet", "the Global Macro Database (crosscountry/gmd*)")
    d = pd.read_parquet(f[0]) if f[0].suffix == ".parquet" else pd.read_csv(f[0])
    d["ISO3"] = d["ISO3"].astype(str).str.strip()
    for v in ["year", "infl"]:
        d[v] = pd.to_numeric(d[v], errors="coerce")
    d = d.dropna(subset=["ISO3", "year"])
    d = d[(d.year >= Y0) & (d.year <= Y1)].copy()
    d["infl"] = d["infl"].where(d["infl"].between(INFL_LOWER, INFL_UPPER))
    a = d[["ISO3", "year", "infl"]].dropna().sort_values(["ISO3", "year"])
    out = []
    for _, x in a.groupby("ISO3"):  # country AR(1) residuals over the full sample
        x = x.copy()
        x["lag"] = x["infl"].shift(1)
        x["gap"] = x["year"].diff()
        z = x[x["gap"] == 1].dropna(subset=["lag"])
        x["e"] = np.nan
        if len(z) >= 15:
            A = np.column_stack([np.ones(len(z)), z["lag"]])
            b, *_ = np.linalg.lstsq(A, z["infl"].to_numpy(), rcond=None)
            x.loc[z.index, "e"] = z["infl"] - A @ b
        out.append(x[["ISO3", "year", "infl", "e"]])
    return pd.concat(out)


def block_stats(a: pd.DataFrame, countries: list[str]) -> np.ndarray:
    years = np.arange(Y0, Y1 + 1)
    ST = np.full((len(countries), len(years), len(K)), np.nan)
    for i, c in enumerate(countries):
        x = a[a.ISO3 == c].set_index("year")
        inf = x["infl"].reindex(years).to_numpy()
        e = x["e"].reindex(years).to_numpy()
        for j, s in enumerate(years):
            if s + 4 > Y1:
                break
            w = inf[j:j + 5]
            w = w[~np.isnan(w)]
            if len(w) < 4:
                continue
            sd, m = np.std(w, ddof=1), np.mean(w)
            if sd <= 0:
                continue
            ytot = np.log(sd)
            ylev = 0.5 * np.log1p(abs(m - 2))
            ylev_abs = 0.5 * np.log1p(abs(m))
            ew = e[j:j + 5]
            ew = ew[~np.isnan(ew)]
            ytar = np.log(np.std(ew, ddof=1)) if len(ew) >= 4 and np.std(ew, ddof=1) > 0 else np.nan
            ST[i, j] = [ytot, ylev, ytot - ylev, ytar, ytar - ylev, ylev_abs, ytot - ylev_abs, m, ytar - ylev_abs]
    return ST


def reforms(thr: float) -> pd.DataFrame:
    f = paths.require(paths.crosscountry_dir() / "CBIData_Romelli_2025.csv", "the Romelli CBI index (cbidata.org)")
    cb = pd.read_csv(f).dropna(subset=["cbie_index"]).sort_values(["iso_a3", "year"])
    rows = []
    for c, x in cb.groupby("iso_a3"):
        if c == "ECB":
            continue
        d = x["cbie_index"].diff()
        yrs = x["year"][(d >= thr) & (x["year"].diff() == 1)]
        rows.append({"ISO3": c, "cov0": int(x["year"].min()), "g": int(yrs.iloc[0]) if len(yrs) else np.inf})
    return pd.DataFrame(rows)


def att_all(units, G, C, ST, ver, e_list=(-2, 0, 1, 2), base_pi_max=None, last_year=None, cov=True):
    it, il, inu = (K.index(v) for v in VERSIONS[ver])
    ipi = K.index("pibar")
    cols = [it, il, inu]
    res = {}
    cohorts = sorted(set(G[units][np.isfinite(G[units])].astype(int)))
    for e in e_list:
        num, wsum, cells = np.zeros(3), 0, 0
        for g in cohorts:
            sb, se_ = g - 5, g + 5 * e
            if sb < Y0 or se_ < Y0 or se_ + 4 > Y1:
                continue
            if last_year is not None and e >= 0 and se_ + 4 > last_year:
                continue
            jb, je = sb - Y0, se_ - Y0
            T = units[(G[units] == g) & (C[units] <= g - 5)]
            Cn = units[(G[units] > max(se_ + 4, g - 1)) & (C[units] <= g - 5)]

            def grab(U, jb=jb, je=je):
                Yb, Ye = ST[U, jb][:, cols], ST[U, je][:, cols]
                X = ST[U, jb][:, [il, inu]]
                pb = ST[U, jb][:, ipi]
                ok = ~(np.isnan(Yb).any(1) | np.isnan(Ye).any(1) | np.isnan(X).any(1))
                if base_pi_max is not None:
                    ok &= pb <= base_pi_max
                return Ye[ok] - Yb[ok], X[ok]

            dT, XT = grab(T)
            dC, XC = grab(Cn)
            if len(dT) == 0 or len(dC) < MIN_CTRL:
                continue
            if cov:
                A = np.column_stack([np.ones(len(XC)), XC])
                b, *_ = np.linalg.lstsq(A, dC, rcond=None)
                att = (dT - np.column_stack([np.ones(len(XT)), XT]) @ b).mean(0)
            else:
                att = dT.mean(0) - dC.mean(0)
            num += att * len(dT)
            wsum += len(dT)
            cells += 1
        res[e] = {"att": num / wsum if wsum else np.full(3, np.nan), "n": wsum}
    for v in res.values():
        if np.all(np.isfinite(v["att"])):
            assert abs(v["att"][0] - v["att"][1] - v["att"][2]) < 1e-6  # total = level + distance-free
    return res


def run(spec, G, C, ST, N, rng) -> dict:
    est = att_all(np.arange(N), G, C, ST, **spec)
    keys = [-2, 0, 1, 2]
    draws = {k: [] for k in keys}
    for _ in range(BOOT):
        u = rng.integers(0, N, N)
        r = att_all(u, G, C, ST, **spec)
        for k in keys:
            draws[k].append(r[k]["att"])
    out = {}
    for k in keys:
        D = np.array(draws[k])
        D = D[np.isfinite(D).all(1)]
        th = est[k]["att"]
        out[str(k)] = {"att": th.tolist(), "se": D.std(0, ddof=1).tolist(),
                       "p": (np.abs(D - D.mean(0)) >= np.abs(th)).mean(0).tolist(), "n_treated": int(est[k]["n"])}
    return out


def holm(p: list[float]) -> list[float]:
    o = np.argsort(p)
    m, adj, run_max = len(p), np.empty(len(p)), 0.0
    for r, i in enumerate(o):
        run_max = max(run_max, min(1.0, (m - r) * p[i]))
        adj[i] = run_max
    return adj.tolist()


def main() -> None:
    ex = Exhibit(__file__)
    a = annual()
    countries = sorted(a.ISO3.unique())
    ST = block_stats(a, countries)
    N = len(countries)
    rep = {}
    for name, thr, spec in SPECS:
        rf = reforms(thr).set_index("ISO3")
        keep = [c for c in countries if c in rf.index]
        idx = np.array([countries.index(c) for c in keep])
        G = np.full(N, np.nan)
        C = np.full(N, 9999.0)
        G[idx] = rf.loc[keep, "g"].to_numpy(float)
        C[idx] = rf.loc[keep, "cov0"].to_numpy(float)
        always = np.isfinite(G) & (G < 1965)   # reformed before the sample: never eligible
        C[always] = 9999.0
        G = np.where(np.isnan(G), -1, G)
        r = run(spec, G, C, ST, N, np.random.default_rng(SEED))
        r["n_reformers"] = int((np.isfinite(G) & (G >= 1965) & (C <= G - 5)).sum())
        r["holm_distance_free"] = dict(zip([w for w, _ in WINDOWS], holm([r[w]["p"][2] for w, _ in WINDOWS]), strict=True))
        r["holm_total"] = dict(zip([w for w, _ in WINDOWS], holm([r[w]["p"][0] for w, _ in WINDOWS]), strict=True))
        rep[name] = r
        ex.say(f"{name}: {r['n_reformers']} reformers")
        for w, lab in WINDOWS:
            x = r[w]
            ex.say(f"  years {lab:<10}" + "".join(f"{x['att'][i]:+.3f} ({x['se'][i]:.3f}) p {x['p'][i]:.3f}   " for i in range(3))
                   + f"treated {x['n_treated']}")
        ex.say(f"  Holm, years 5 to 9: distance-free {r['holm_distance_free']['1']:.3f}, total {r['holm_total']['1']:.3f}")

    # The numbers Appendix G prints.
    m = rep["main"]
    assert m["n_reformers"] == 89
    r3 = lambda v: round(v, 3)  # noqa: E731
    assert [r3(v) for v in m["1"]["att"]] == [-0.293, -0.091, -0.203], m["1"]["att"]
    assert [r3(v) for v in m["1"]["se"]] == [0.092, 0.034, 0.081], m["1"]["se"]
    assert [r3(v) for v in m["-2"]["att"]] == [0.066, 0.045, 0.021] and [r3(v) for v in m["0"]["att"]] == [0.041, -0.014, 0.055]
    assert [r3(v) for v in m["2"]["att"]] == [-0.172, -0.068, -0.104]
    assert round(m["holm_distance_free"]["1"], 3) == 0.056 and m["holm_total"]["1"] <= 0.005
    var = [rep[n]["1"] for n, *_ in SPECS[1:]]
    assert -0.24 < min(v["att"][2] for v in var) and max(v["att"][2] for v in var) < -0.14
    assert sum(v["p"][2] <= 0.05 for v in var) == 6
    assert all(-0.35 < v["att"][0] < -0.24 and v["p"][0] < 0.03 for v in var)
    ex.write_results(rep, title="Appendix G (December 2026 version) — inflation variability around central-bank independence reforms")


if __name__ == "__main__":
    main()
