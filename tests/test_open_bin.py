"""The open-bin repair of the US SPF histograms (io_us_spf.normal_fit)."""

from __future__ import annotations

import numpy as np
from scipy.stats import norm

from nu_measures.io_us_spf import normal_fit

EDGES = np.arange(0.0, 4.01, 0.5)  # the US SPF grid since 2014: '<0', 0.5-point bins, '4.0 or more'


def _histogram(mu: float, sd: float) -> np.ndarray:
    return np.diff(np.concatenate([[0.0], norm.cdf(EDGES, mu, sd), [1.0]]))


def test_recovers_a_normal_even_with_most_mass_in_the_open_bin():
    for mu in (2.0, 3.5, 4.3):
        m, v = normal_fit(_histogram(mu, 0.6), EDGES)
        assert abs(m[0] - mu) < 1e-4 and abs(v[0] - 0.36) < 1e-4


def test_no_slope_where_the_histogram_variance_falls():
    """Constant true variance: the histogram's variance falls as the mean nears the open bin, the fit's does not."""
    means = np.linspace(2.0, 4.2, 12)
    P = np.vstack([_histogram(m, 0.5) for m in means])
    centre = np.r_[-0.25, np.arange(0.25, 4.0, 0.5), 4.25]
    hist_var = (P * (centre[None, :] - (P @ centre)[:, None]) ** 2).sum(axis=1)
    _, fit_var = normal_fit(P, EDGES)
    assert np.polyfit(means, hist_var, 1)[0] < -0.05
    assert abs(np.polyfit(means, fit_var, 1)[0]) < 1e-3


def test_two_bins_are_not_identified():
    p = np.zeros(10)
    p[-2:] = [0.3, 0.7]
    _, v = normal_fit(p, EDGES)
    assert np.isnan(v[0])
