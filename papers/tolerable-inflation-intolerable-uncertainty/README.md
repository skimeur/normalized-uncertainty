# Tolerable Inflation, Intolerable Uncertainty

**Eric Vansteenberghe** (Banque de France; Université Paris 1 Panthéon-Sorbonne)
Working paper, Banque de France, 2026. arXiv [2609.31512](https://arxiv.org/abs/2609.31512). This page follows the **December 2026 version** (arXiv v3; 48 pages, appendix included). The November 2026 version (85 pages) and its exhibits remain in the history, at commit `8dbb986`.

> Central banks can be credible about their target, not about why inflation is off it: optimal tolerance of an overshoot and a target drift are observationally equivalent, even to the bank. This doubt predicts what euro-area forecasters showed after the pandemic: uncertainty flat below 2% and linear above. Its size cannot be measured apart from the distance effect, so we remove it whole. The distance-free remainder moves with global uncertainty, not ECB decisions, lowers growth and raises French loan rates. Both are costly; no central bank can reduce the first without giving up the optimum, nor the second at all.

*Keywords:* inflation uncertainty; central bank credibility; observational equivalence; inflation targeting; density forecasts. *JEL:* D84, E31, E52, E58.

```bibtex
@unpublished{vansteenberghe2026tolerable, author = {Vansteenberghe, Eric}, title = {Tolerable Inflation, Intolerable Uncertainty}, note = {Working paper, Banque de France}, year = {2026}, eprint = {2609.31512}, archivePrefix = {arXiv}, url = {https://arxiv.org/abs/2609.31512}}
```

---

## Two routes through the evidence

**The public route** is everything in this folder: the euro-area and US professional forecasts, realized inflation and its components, the cross-country growth panel, the vector autoregression and the textbook model.

**The restricted route** is the part that rests on data which cannot be redistributed: the loan-level credit register, and the licensed market data (inflation swaps, options, the €STR swap, analysts' consensus). Its code is not published. [`restricted/README.md`](restricted/README.md) states the specification, sample and conventions of every restricted number, so that a reader with the same access can rebuild them.

Where an exhibit combines the two (Table 2's market rows, the market panel of Figure 3), the script estimates the public legs. It carries the restricted numbers *as printed in the paper*, as named constants flagged `computed: false` in its results file.

## Exhibits

One script per exhibit, in [`exhibits/`](exhibits/). Each writes its figure or table **and** a results file (`results/<script>.json` and `.md`) recording every number it prints, and asserts the numbers the paper prints. The manuscript embeds these outputs. The scripts named `results_*` write no exhibit: they recompute and assert numbers quoted in the text.

| # | Label | Script | What it shows | Data |
|---|---|---|---|---|
| Figure 1 | `fig:law` | `fig01_survey_law.py` | the survey law: forecasters' uncertainty flat below 2% and linear above (0.383 / 0.004 / 0.855, n = 109) | ECB SPF |
| Figure 2 | `fig:us` | `fig02_us_spf_eras.py` | US forecasters' uncertainty by era, 0.49 before 1992 and 0.11 since. The open top bin "4.0 or more" of the 2014 grid is repaired by a normal fit (`io_us_spf.normal_fit`). The round series is in `results/fig02_us_spf_eras_rounds.csv`. | US SPF (PRPGDP) |
| Table 1 | `tab:twoterms` | — | the two belief terms of the proposition (theory) | — |
| Table 2 | `tab:arms` | `tab02_arms_by_source.py` | the arms, source by source: survey at 1, 2 and 5 years, core, disagreement, total; realized headline and core; US core CPI before and from 2012. The market rows are carried. | ECB SPF, HICP, US SPF |
| Table 3 | `tab:forward` | `tab03_forward_controls.py` | the survey arm with energy and past-volatility controls | ECB SPF, HICP, Brent |
| Figure 3 (a, b) | `fig:left` | `fig03_distance_free.py` | the distance effect and Normalized Uncertainty (averages 0.63 / 0.94 / 1.12). Panel (c) is restricted. | ECB SPF |
| Figure 4, Table E.1 | `fig:var`, `tab:var` | `fig04_var_ip.py` | industrial production after an uncertainty shock, raw against purged, with and without the distance first; every VAR variant | ECB SPF, ECB macro block, EPU |
| Table 4 | `tab:shares` | — | Shapley shares of distance-free uncertainty | **restricted** |
| Table 5 | `tab:barro` | `tab05_barro.py` | Barro revisited: growth on raw and purged inflation volatility (wild-cluster bootstrap) | Barro–Lee, Global Macro Database |
| Table 6, Table E.2 | `tab:credit`, `tab:ngu` | — | loan pricing, raw against purged | **restricted** |
| Table 7 | `tab:ignorance` | `tab07_tolerance_dsge.py` | optimal tolerance with the slope and the shocks unobserved: no divine coincidence (model in `_nk_model.py`) | none (theory) |
| Table 8 | `tab:experiment` | — | the experiment: arms and predictions (design) | — |
| Table B.1 | `tab:twoway` | — | two-way tests between the expected gap and the expected rate | **restricted** |
| Figure C.1 | `fig:horizons` | `figC1_law_horizons.py` | the law two and five years ahead | ECB SPF |
| Table D.1 | `tab:shares-survey` | — | Shapley shares, survey and market (its euro-area block uses analysts' consensus) | **restricted** |

**Registers of numbers quoted in the text:**

| Script | What it recomputes and asserts |
|---|---|
| `results_text_numbers.py` | lower arm by window (§3.6); the share of raw uncertainty the distance predicts and its correlations (§4.1); Barro's collinearity, the 2% reference and the rebuild footnote (§4.4); the euro-area growth magnitude (§4.4, Eurostat); US non-convexity in 1968–79 (a check; no longer printed since the December cut of Remark 5); the model's pass-through and full-information band (Appendix F); stacked horizons and the five-year numbers (§3.5); the kink with open bins as censoring intervals and on an interquartile measure (§3.2); the realized arm at the survey's horizon (§3.8); the GDP-growth placebo against HP-filtered potential growth (§3.2) |
| `results_realized_garch.py` | the realized-inflation level-GARCH of §3.8: upper term about 8.0 (a flat likelihood ridge, 7.95–7.97; LR 13.0), lower 0.11; with oil about 4.7, still significant (LR 13.0) (estimator in `_level_garch.py`) |
| `results_cbie_event.py` | Appendix G and the Introduction: inflation variability around major increases in central-bank independence (89 reforms; years 5–9: total −0.29, level −0.09, distance-free −0.20; seven variants; Holm across windows; Global Macro Database and the Romelli CBI index) |
| `results_register.py` | the free kink 1.90 [1.76, 2.00] and the survey law's ratios (§3.2) |
| `results_energy_split.py` | energy's share of the realized upper arm, two-thirds; ex-energy 8% (§3.8) |
| `results_realized_persistence.py` | realized variance does not outlast the gap (§3.8) |

## Running it

```bash
export NU_DATA_DIR=/path/to/your/data     # see ../../data/README.md
make tolerable                            # or: python3 run.py
python3 run.py --only fig01_survey_law    # one exhibit
make data                                 # which sources are present, and whether they are the paper's vintages
```

Several registers take minutes: `results_text_numbers.py` fits an interval-censored normal to each of about 4,600 densities; the GARCH registers evaluate their likelihoods from several starting points. With `numba` installed, `_level_garch.py` compiles its filter; without it, it gives the same numbers more slowly.

## Sample calendar

Rounds fielded through **2026Q2** enter every survey estimate: 109 after the [−1, 5] round rule, which removes 2022Q4. The **2026Q3** round, published on 24 July 2026, is held out. Realized and market-free series are cut at the last observation of the download the paper used, as `nu_measures.conventions.PUBLISHED_EXTENT` records, and `make data` compares your files with the paper's by checksum (`PUBLISHED_INPUT_MD5`). A later download is cut at the same date, but a provider's revisions to past values can move the numbers that read it. The December version reads the ECB macro block fetched on 21 November 2026.
