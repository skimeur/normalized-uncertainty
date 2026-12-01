# The restricted route (December 2026 version)

Two parts of the paper rest on data that cannot be redistributed, and their code is not published either. This page replaces the code. It gives enough of the specification, the sample and the construction for a reader holding the same data to rebuild each result, and enough for a reader without it to see exactly what was done. Exhibit and section numbers are those of the December 2026 version (arXiv v3).

Nothing on this page is needed to reproduce any public exhibit. The measures themselves are public: Normalized Uncertainty, the law, and the open-bin repair of the US densities. So is the survey evidence.

---

## 1. Loan-level credit (Table 6, Appendix Table E.2)

**The data.** New business in overdraft facilities to non-financial corporations, September 2018 to March 2026: 71,069 facilities, 60 bank groups, 31 quarters. It comes from the euro-area credit register as held at the Banque de France. This is supervisory data: researchers obtain access under the institution's own procedure, and neither the file nor the query that builds it is published.

**The specification (equation eq:credit).** The agreed rate (a decimal fraction, mean 0.0889) is regressed on the quarter's uncertainty measure, standardized. The raw measure (the round mean of individual one-year standard deviations) and Normalized Uncertainty enter one at a time, in four nested columns:

1. the measure alone;
2. adding bank fixed effects;
3. adding the debtor's default probability, the deposit facility rate and log industrial production;
4. adding sector, size and location effects.

Bank groups with fewer than 50 loans are pooled, and so are sizes and locations with fewer than 20. *t*-statistics are clustered by bank. The notes also report clustering by quarter, two-way clustering, and a restricted wild-cluster bootstrap over the 31 quarters (999 draws).

**Appendix Table E.2.** It runs the same regression with growth uncertainty (NGU) beside NU, each orthogonalized on the other. The orthogonalization is public (`nu_measures.measures.orthogonalize`); only the regression on the register is not.

**The result, in one line.** Normalized Uncertainty is significant in every column (*t* from 3.5 to 4.0), at 0.89 percentage point of loan rate per standard deviation. The raw measure is significant alone and with bank fixed effects, and carries nothing once the macro controls are added. The paper states an association, not a causal estimate.

**To rebuild it.** With register access, build the quarterly NU series from this repository. `results/fig03_distance_free_rounds.csv` holds the round series. Merge it on the survey quarter (`docs/METHODS.md` §3: the date rule is where this goes wrong silently), then estimate the four columns above. Everything upstream of the merge is public.

---

## 2. Market evidence (licensed inflation swaps, options and analysts' consensus)

**The data.** All three are exported from a commercial terminal under a licence that permits redistributing neither the raw quotes nor series derived from them:
- the daily one-year euro zero-coupon inflation swap;
- the cap and floor surface;
- the one-year €STR overnight-index swap;
- analysts' consensus forecasts for the HICP flash releases.

**Where they enter the paper.** The numbers below are printed in the paper, and the repository carries them as named constants flagged `computed: false`:

| Where | What |
|---|---|
| Table 2, market rows; §3.3 | swap 63-day realized variance on its own gap (daily fit, and the 85 non-overlapping windows that carry inference); the free kink 1.15 [0.85, 3.50]; options net of a rolling variance-risk premium |
| §3.6 | the swap upper arm before and after the first ECB hike (0.69, 1.03; ratio 1.48, 90% interval [−0.32, 3.28]) |
| Figure 3(c), Table 4, Appendix Table D.1 | the monthly market distance-free uncertainty against the global and euro-area blocks, with Shapley shares. The euro-area block uses the absolute HICP flash surprise against analysts' consensus, so the survey column of Table D.1 also depends on licensed data. |
| §4.3 and the Introduction | meeting-day variance ratios: policy-rate uncertainty 3.4, distance-free inflation uncertainty 1.04, global factor 0.81 |
| §4.3 | oil-specific uncertainty news: +15% on the size of energy-price surprises, eight outcomes with Holm-adjusted p-values |
| §5.2, Appendix B, Table B.1 | the two-way tests between the expected gap and the expected rate (likelihood ratio 29.2); the expected gap's variance arm (η̂₊ 0.99, LR 18.1; 0.60 with a 2021–2023 dummy) |

**Conventions, for a reader holding equivalent data.**
- **The swap.** The one-year zero-coupon swap is the survey's horizon. The first trading day of each month, when the quote's reference month rolls, is treated as missing, and so are TARGET holidays.
- **Realized variance.** A forward window of 63 trading days. Inference uses non-overlapping windows; the daily overlapping fit is reported without *t*-statistics. The block-bootstrap interval for the daily upper arm is [0.64, 3.54].
- **Options.** Two-year caps and floors, with the premium measured against the realized variance of the two-year swap over each option's life.
- **The market measure of distance-free uncertainty.** A level-dependent GARCH in the multiplicative form, run on the swap shock normalized by its distance factor; U = √h, monthly means.
- **Table 4.** Shapley decomposition of the explained variation, in levels and in changes, over October 2009 to June 2025. The global block is VIX, OVX, GVZ, US EPU, GPR, Brent realized volatility and the European gas price. The euro-area block is the sovereign CISS, absolute ECB policy surprises (EA-MPD) and absolute HICP flash surprises. All are public except the last.
- **Meeting days.** The two-day change from the day before to the day after each of 146 ECB meetings, against other days, tested with Brown–Forsythe.

## Why it is drawn this way

The repository's public-safety gate (`scripts/check_public_safe.py`) refuses code that reads these exports. Code that a reader of this repository cannot run is described, not shipped. The public counterparts are in the repository: the survey legs of every exhibit above, and the realized-inflation GARCH of §3.8, which uses only public series (`results_realized_garch.py`).
