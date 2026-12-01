"""The additive level-GARCH-in-mean of realized inflation (Student t), shared by the register of Section 3.8.

Not an exhibit itself (the leading underscore keeps it out of the runner). Monthly gap d_t (annualized
month-on-month HICP, seasonally adjusted, minus 2), AR(6) mean:

    mu_t = X_t b,  trig_t = the first kp terms of X_t b (the predictable part of the gap, F_{t-1}-measurable),
    d_t  = mu_t + varpi h_t + e_t,      e_t = h_t z_t, z standardized Student t,
    h_t^2 = omega + alpha e_{t-1}^2 + beta h_{t-1}^2 + delta+ (trig_t)_+ + delta- (-trig_t)_+ + w' W_{t-1}.

The level terms load on the predicted gap, never on the realized one. Estimation: maximum likelihood from
several starting points (L-BFGS-B, then Nelder--Mead, then L-BFGS-B, keeping the best point of every stage);
tests of delta+ = 0 or delta- = 0 compare the full and restricted fits after cross-polishing each from the
other, with chi-bar-squared p-values (the parameter is on its boundary under the null). The filter runs under
numba when it is installed and in plain Python otherwise (same numbers, slower).
"""

from __future__ import annotations

from math import comb, lgamma, log, pi, sqrt

import numpy as np
from scipy.optimize import minimize
from scipy.stats import chi2

try:  # optional speed-up
    from numba import njit
except ImportError:  # pragma: no cover
    def njit(*args, **kwargs):
        return (lambda f: f) if not args or not callable(args[0]) else args[0]


@njit(cache=True)
def _filter(th, y, X, kp, W, t0, v0):
    n, k = X.shape
    q = W.shape[1]
    b = th[:k]
    vp = th[k]
    om, al, be, dp, dm = th[k + 1], th[k + 2], th[k + 3], th[k + 4], th[k + 5]
    w = th[k + 6:k + 6 + q]
    nu = th[k + 6 + q]
    ll = np.zeros(n)
    ep, hp = v0, v0
    cst = lgamma((nu + 1) / 2) - lgamma(nu / 2) - 0.5 * log(pi * (nu - 2))
    for t in range(t0, n):
        tr = 0.0
        for j in range(kp):
            tr += X[t, j] * b[j]
        mu = tr
        for j in range(kp, k):
            mu += X[t, j] * b[j]
        ex = 0.0
        for j in range(q):
            ex += w[j] * W[t, j]
        hh = om + al * ep + be * hp + dp * max(tr, 0.0) + dm * max(-tr, 0.0) + ex
        if hh <= 1e-8:
            ll[t] = -1e6
            ep = 0.0
            hp = 1e-8
            continue
        e = y[t] - mu - vp * sqrt(hh)
        ll[t] = cst - 0.5 * log(hh) - (nu + 1) / 2 * log(1 + e**2 / ((nu - 2) * hh))
        ep = e**2
        hp = hh
    return ll


def chibar_p(LR: float, n_boundary: int) -> float:
    """p-value of a likelihood-ratio test with n_boundary parameters on the zero bound (binomial weights)."""
    LR = max(LR, 0.0)
    return float(sum(comb(n_boundary, j) / 2**n_boundary * (chi2.sf(LR, j) if j > 0 else float(LR <= 0))
                     for j in range(n_boundary + 1)))


class LevelGarch:
    def __init__(self, y, X, kp, W, t0, xn, wn, fix=()):
        self.y, self.X, self.kp, self.t0 = np.asarray(y, float), np.ascontiguousarray(X, float), int(kp), int(t0)
        self.W = np.zeros((len(y), 0)) if W is None else np.ascontiguousarray(W, float)
        k, q = X.shape[1], self.W.shape[1]
        self.names = list(xn) + ["varpi", "omega", "alpha", "beta", "delta_plus", "delta_minus"] + list(wn) + ["nu"]
        self.lo = np.array([-np.inf] * k + [-50, 1e-6, 0, 0, 0, 0] + [0] * q + [2.1])
        self.hi = np.array([np.inf] * k + [50, np.inf, 1, 1, np.inf, np.inf] + [np.inf] * q + [200])
        self.free = np.array([n not in fix for n in self.names])
        self.fixed = np.zeros(len(self.names))
        self.v0 = float(np.var(self.y[t0:]))

    def full(self, x):
        th = self.fixed.copy()
        th[self.free] = x
        return th

    def nll(self, x):
        th = self.full(x)
        k = self.X.shape[1]
        if th[k + 2] + th[k + 3] >= 0.999:
            return 1e8
        v = -_filter(th, self.y, self.X, self.kp, self.W, self.t0, self.v0)[self.t0:].sum()
        return v if np.isfinite(v) else 1e8

    def starts(self, n, rng):
        Xs, ys = self.X[self.t0:], self.y[self.t0:]
        b = np.linalg.lstsq(Xs, ys, rcond=None)[0]
        v = np.var(ys - Xs @ b)
        out = []
        for _ in range(n):
            a = 0.02 + 0.15 * rng.random()
            bb = min(0.2 + 0.6 * rng.random(), 0.95 - a)
            th = np.r_[b, 0.05, v * (1 - a - bb) * (0.3 + 0.7 * rng.random()), a, bb, 2 * rng.random(), 0.5 * rng.random(),
                       0.1 * rng.random(self.W.shape[1]), 6 + 4 * rng.random()]
            out.append(th[self.free])
        return out

    def warm(self, other):
        th = np.zeros(len(self.names))
        th[[self.names.index(n) for n in ("alpha", "beta", "nu")]] = 0.05, 0.5, 8.0
        th[self.names.index("omega")] = 0.5 * self.v0
        of = other.full(other.x)
        for i, n in enumerate(self.names):
            if n in other.names:
                th[i] = of[other.names.index(n)]
        return th[self.free]

    def fit(self, warm=(), nstart=8, seed=0):
        rng = np.random.default_rng(seed)
        lo, hi = self.lo[self.free], self.hi[self.free]
        bnds = list(zip(np.where(np.isfinite(lo), lo, None), np.where(np.isfinite(hi), hi, None), strict=True))
        bx, bf = None, np.inf
        for x0 in [self.warm(w) for w in warm] + self.starts(nstart, rng):
            x0 = np.clip(x0, lo + 1e-8, hi - 1e-8)
            try:
                r = minimize(self.nll, x0, method="L-BFGS-B", bounds=bnds, options={"maxiter": 5000, "maxfun": 50000})
                r2 = minimize(self.nll, r.x, method="Nelder-Mead", options={"maxiter": 20000, "maxfev": 20000, "xatol": 1e-7, "fatol": 1e-9})
                r3 = minimize(self.nll, np.clip(r2.x, lo, hi), method="L-BFGS-B", bounds=bnds, options={"maxiter": 5000, "maxfun": 50000})
                for c in (r.x, r2.x, r3.x):
                    f = self.nll(np.clip(c, lo, hi))
                    if f < bf:
                        bx, bf = np.clip(c, lo, hi), f
            except Exception:  # noqa: BLE001 -- a failed start is skipped, as in the original
                continue
        self.x, self.llf = bx, -bf
        return self

    def params(self) -> dict:
        return {n: float(v) for n, v in zip(self.names, self.full(self.x), strict=True) if not n.startswith("phi")}


def test_arm(y, X, kp, W, t0, xn, wn, arm: str) -> dict:
    """Full model against the one with ``arm`` (delta_plus or delta_minus) at zero, cross-polished."""
    full = LevelGarch(y, X, kp, W, t0, xn, wn).fit(nstart=12)
    rest = LevelGarch(y, X, kp, W, t0, xn, wn, fix=(arm,)).fit(warm=[full], nstart=8)
    for _ in range(4):
        f2 = LevelGarch(y, X, kp, W, t0, xn, wn).fit(warm=[full, rest], nstart=2)
        r2 = LevelGarch(y, X, kp, W, t0, xn, wn, fix=(arm,)).fit(warm=[f2, rest], nstart=2)
        moved = False
        if f2.llf > full.llf + 0.01:
            full, moved = f2, True
        if r2.llf > rest.llf + 0.01:
            rest, moved = r2, True
        if not moved:
            break
    LR = 2 * (full.llf - rest.llf)
    return {"n": int(len(y) - t0), "llf_full": float(full.llf), "llf_restricted": float(rest.llf), "LR": float(LR),
            "p": chibar_p(LR, 1), "params": full.params()}
