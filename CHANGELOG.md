# Changelog

This repository is built in phases; each release records the state of the two papers and the data vintage the exhibits were produced on.

## 1.1.0 — 2026-12-01

### *Tolerable Inflation, Intolerable Uncertainty*, December 2026 version (arXiv v3) (2026-12-01)

- **The paper page follows the December version** (48 pages, appendix included). The November version and its exhibits remain in the history, at commit `8dbb986`.
- **Exhibits.** Scripts are named by the December numbering. Each asserts the numbers the paper prints, and the manuscript's tables are identical to their output.
  - Figures: `fig01_survey_law.py`, `fig02_us_spf_eras.py`, `fig03_distance_free.py` (panels a and b), `fig04_var_ip.py` (with Table E.1), `figC1_law_horizons.py`.
  - Tables: `tab02_arms_by_source.py`, `tab03_forward_controls.py`, `tab05_barro.py`, `tab07_tolerance_dsge.py` (model in `_nk_model.py`).
- **Registers of numbers quoted in the text.** `results_text_numbers.py` covers ten groups of numbers in Sections 2–4 and Appendix F. `results_realized_garch.py` covers the realized-inflation level-GARCH of Section 3.8 (estimator in `_level_garch.py`; numba optional). The November registers that the December text still quotes are kept: `results_register.py`, `results_energy_split.py`, `results_realized_persistence.py`.
- **Library.** `io_us_spf.normal_fit` fits a normal to each histogram on the cumulative probabilities at the interior bin edges, so an open bin fixes only the mass beyond its edge. It is used for the US GDP-deflator densities, whose top bin "4.0 or more" is open on the 2014 grid and held 78–89% of the mass in 2022. It raises Figure 2's 1992–2026 slope from 0.02 (0.04) to 0.11 (0.03). Tests are in `tests/test_open_bin.py`.
- **Inputs and vintages** (`conventions.PUBLISHED_EXTENT`, `PUBLISHED_INPUT_MD5`, `data/README.md`):
  - the ECB macro block fetched on 21 November 2026 (column extents unchanged);
  - core HICP `HICP.M.U2.N.XEF000.4D0.ANR`;
  - the daily deposit facility rate;
  - FRED `DCOILBRENTEU` and `DEXUSEU`;
  - Eurostat annual `prc_hicp_aind` and `nama_10_pc`.
- **Restricted route.** `restricted/README.md` is rewritten for the December specification: loans (Table 6, Table E.2) and the licensed market evidence (Table 2's market rows, Figure 3(c), Tables 4, B.1 and D.1, the meeting-day ratios). Their code stays unpublished, as the safety gate requires.
- **Checks.**
  - The repository rebuilds the certified ECB-SPF panel exactly (4,638 rows, every column within 1e-12).
  - The US eras figure's 179 histogram rounds match the author's earlier build within 5e-6.
  - Rebuilding the text numbers exposed four rounding errors in the manuscript, corrected there before release: the lower arm by window (−0.44, *t* −3.3 and −1.5, *p* 0.005), the euro-area measure 0.54, and the Barro 2% variant −0.131.
  - The GDP-growth placebo of Section 3.2 could not be reproduced from the public round files as printed. It is now built transparently (`results_text_numbers.py`, part K: bin midpoints, HP-filtered potential growth). Growth uncertainty rises on both sides of the benchmark (b− 0.90, *t* 3.1; b+ 0.58, *t* 3.4), and the manuscript's sentence says so: only inflation has a flat side.

### Abstracts shortened for the target journals; Figure 5 of the November version (2026-11-13)

- **Text.** Both paper pages carry the new abstracts: the tolerance paper's abstract has 100 words (JME limit) and the first paper's 145 words (IJF limit). Their numbers are unchanged. The tolerance paper's November version now has 84 pages.
- **Figure 5 (`fig:dsge`).** The November version has two panels; the three-bank comparison is in Table 5 only (`exhibits/fig07_tolerance_dsge.py`, `exhibits/nk_tolerance_dsge.py`).

### *Tolerable Inflation, Intolerable Uncertainty*, November 2026 version: recheck and the new numbers (2026-11-12)

- **Recheck.** In a clean Python 3.10 environment built from `requirements-lock.txt`, with the input files the paper used: the safety gate, `ruff` and the unit and reproduction tests pass; `run.py` rebuilds every exhibit; the four tables are byte-identical to the files the manuscript embeds; Figures 1–4 and 8 (and v1's Figure 2) are pixel-identical; Figures 5 and 7 reproduce every number, while the embedded PDFs were drawn with matplotlib 3.11 and differ by a few pixels of layout.
- **Fix: `results_episodes.py`.** Headline inflation is now read explicitly as the official annual rate (the macro block's `HICP_YOY`), like core in the same script. Before, `load_hicp_yoy` switched to the rate recomputed from the index whenever `ecb/hicp_index.csv` was present, which every reader following `data/README.md` has; that gave slopes of 0.52 and 0.66 and $p = 0.18$ instead of the published 0.50, 0.65 and $p = 0.13$. Both setups now give the published numbers.
- **New registers** for numbers the November version prints in its text: `results_wages.py` (Section 3, wages), `results_energy_split.py` (Section 3, the energy share of the realized upper arm), `results_realized_persistence.py` (Section 3, realized variance does not outlast the gap: ARMA–GARCH with the arms and the survey's habituation) and `results_us_appendix.py` (Appendix A, the United States). Each reproduces every number it supports.
- **Library.** `exhibit.load_ecb_series` (one ECB Data Portal series by key, cached as `ecb/series/<key>.csv`), `exhibit.load_eurostat_series` and `io_other.eurostat_fetch`, `paths.ecb_series_csv`, `paths.eurostat_csv`; their extents in `conventions.PUBLISHED_EXTENT`.
- **Vintages.** `conventions.PUBLISHED_INPUT_MD5` records the md5 of every input file the published numbers were computed from; `make data` (`scripts/check_data_sources.py`) compares a reader's files with them. With other downloads, in this recheck, a later ECB macro block moved the industrial-production responses and the episode register, an earlier Philadelphia Fed workbook the US row of Table 1, and an earlier EPU workbook the purge's agreement with EPU.
- **Test.** The rebuilt-panel reproduction test compares numbers to $10^{-12}$ instead of text byte for byte: the shortest representation of a float can differ in its last digit across machines (a gap of $3 \times 10^{-15}$ was seen).
- **Documentation.** The paper page follows the November version: abstract, numbering (89 pages; the script names keep v1's), the new registers, Figure 2 of v1 (`fig02_us_daily_breakeven.py`) kept and marked v1-only, and the reverse link of Section 4 and Appendix B listed as not yet in the repository.

### The ECB-SPF series at one, two and five years (2026-10-21)

- **New module** `nu_measures.series`: `ecb_spf_series(rounds_dir)` returns, by horizon and survey round, the level, disagreement, raw uncertainty, NU (unit calibration), mean Bowley skewness and AC, with the number of densities, the aggregate uncertainty $T = W + D$, the point-forecast level and disagreement, and AC's components; `to_wide` / `to_long` lay them out for CSV. Every series is built by the functions the exhibits use, so the one-year columns are the papers' numbers (tested). AC is on the one-year scales at every horizon by default (`ac_scales="own"` otherwise).
- **Horizons in the reader.** `io_ecb_spf.target_period`, `read_round`, `read_rounds` and `build_panels` take `horizon="1Y" | "2Y" | "5Y"` (`conventions.HORIZONS`): the rolling two-year target and the longer-term calendar target. The default is unchanged, and so is the one-year panel, byte for byte. The flat panel of every horizon carries the round's one-year target period as `Date`, so the grid regime follows the round. `asymmetry.ac_panel` accepts imposed `scales`.
- **Script** `scripts/build_ecb_spf_series.py` (`make series`) writes the wide and long CSVs, the individual panel of each horizon and the scales used to `NU_DATA_DIR/derived/series/`. No derived series is committed.
- **New exhibit** `papers/uncertain-and-asymmetric-forecasts/exhibits/fig15_horizons.py` → `figures/fig15_horizons.pdf` (`fig:horizons`, Figure 15 of the manuscript, placed last so that no figure is renumbered).
- **Checks.** Against the author's earlier separately built panels: two-year moments equal to $10^{-15}$ on 4,119 common forecaster-rounds (eleven Bowley values differ, where the tail rule applies here and did not there); five-year flat panel identical on 5,731 common rows. The longer-term question is absent from 1999Q2–Q4 and 2000Q2–Q4.

### *Uncertain and Asymmetric Forecasts*: division or residual (new Table 2)

- **New exhibit** `papers/uncertain-and-asymmetric-forecasts/exhibits/tab01b_residuals.py` → `tables/tab01b_residuals.tex` (`tab:residuals`, Table 2 of the manuscript) and its results file. On the 109 rounds of the fitted envelope it fits the two-arm envelope of the mean individual variance $W_t$ by least squares (the fit of Table 1: $a=0.3828$, $b_-=+0.0044$, $b_+=0.8546$, $r_+=2.232$) and, as the mean of the multiplicative model $W_t=V_{\mathrm{struct}}(d_t)e^{u_t}$, by Poisson pseudo-maximum likelihood with an identity link (Santos Silva and Tenreyro, 2006: $0.3672$, $+0.0288$, $0.9347$, $r_+=2.546$, s.e. $0.529$), Newey--West $t$ at four lags; then regresses the fitted NU series on each residual ($W_t-\widehat W_t$: slope $0.544$, $t=9.54$, $R^2=0.811$; $\log(W_t/\widehat W_t)$: $0.270$, $t=28.26$, $R^2=0.914$). The manuscript's paragraph "Division or residual." (Section 3) explains why the measure is the ratio.
- **Library.** `nu_measures.econometrics.poisson_pml_identity`: Poisson pseudo-maximum likelihood with an identity link by iteratively reweighted least squares, with the Newey--West sandwich in the papers' convention (Bartlett weights, $n/(n-k)$); tested against statsmodels' GLM (coefficients, and the sandwich built from its scores and expected information).
- **Numbering.** The new table is the manuscript's Table 2, so the tables of release 1.0.0 are now Tables 3–7. Their scripts keep their published file names (`tab02`…`tab06`); docstrings, results headers and the paper page's exhibit map carry the new numbers (Figure 12's consistency check now names Table 6).
- **Manuscript.** The table file is embedded in the manuscript verbatim (`UAF_rework/paper/tab/tab01b_residuals.tex`); `santos2006log` is in its bibliography.

## 1.0.0 — 2026-09-28 — first public release

### 2026-09-28 — the pre-publication audit against the published papers (phase G6)

Both papers are out: *Tolerable Inflation, Intolerable Uncertainty* as arXiv:2609.31512 v1, *Uncertain and Asymmetric Forecasts* in its version of 24 September 2026 (SSRN 4995675). The audit found the code faithful to both. Every figure and table they embed is byte-identical to the file here, and all 32 scripts, re-run from a clean copy, give byte-identical tables, pixel-identical figures and identical printed numbers. It fixed what follows.

- **Text.** The tolerance paper's abstract on its package page now says 89 basis points, as published (75 was the figure before the fitted ratio moved to 2.23). "Appendix A.4" replaces "Appendix A.8" for the renewal calibration, the re-basing feedback and the swap-curvature check (`app:clocks` in v1). The first paper's Figure 5 agreement numbers are in its Section 3.1. The R² of the law on the average individual variance reads 0.705, as both papers' tables print it (`CERTIFIED["W_r2"]`). The span 1999Q1–2026Q3 is 111 rounds.
- **Citations and status.** The two BibTeX blocks keep the author's fields and gain the identifiers (arXiv:2609.31512; arXiv:2411.05938 and SSRN 4995675, year 2026). `CITATION.cff`, `codemeta.json` and `pyproject.toml` carry version 1.0.0 and the same identifiers. The status line, the paper pages and the public-safety gate's docstring no longer speak of a private repository.
- **pandas 3.** `growth.growth_densities` wrote into an array that pandas 3 hands out read-only under Copy-on-Write, so four exhibits stopped on any install that picked pandas 3: the tolerance paper's Figure 6, the first paper's Figures 10–11 and Table 4. Fixed by one copy, with a test that runs the moments under Copy-on-Write.
- **The extent the papers use, pinned.** A download made after publication already holds observations the papers never saw: the US SPF 2026Q3 round, FRED through September, later EPU, GDP and HICP months. With them the first paper's Table 5 core-CPI row moves (t 7.6 → 7.7, b₊ 0.294 → 0.290), and its Figure 12 stops on its own consistency check. The loaders of `nu_measures.exhibit` now stop every source at the last observation the exhibits use (`conventions.PUBLISHED_EXTENT`; `published=False` reads everything):
  - the ECB-SPF round files through 2026Q3, before the panels are built; the cached panels record the extent they were built on;
  - the US SPF through 2026Q2;
  - each FRED series, the EPU basket (by month), real GDP and the HICP index at their dates;
  - the macro block column by column.

  With the downloads behind the papers every pin is a no-op, and all outputs are unchanged. `data/README.md` lists the extents and the download dates. The cross-country table prefers the Global Macro Database release it was built on (2025_12).
- **Reproduction environment.** `requirements-lock.txt` pins the versions that reproduce the committed files exactly (Python 3.10, numpy 2.2.6, pandas 2.3.3, scipy 1.15.3, statsmodels 0.14.5, matplotlib 3.10.9). Newer versions reproduce every table and number, checked up to Python 3.12 with pandas 3.0.
- **The gate outside git.** Without `.git` (a ZIP or Zenodo download), the public-safety gate now skips build products and virtual environments, as `.gitignore` does. `pip install -e .` no longer makes the gate's test fail on the README copy inside `*.egg-info`.

### 2026-09-24 — the manuscripts embed the package's outputs and cite the repository (phase G5)

- **Both manuscripts now include the files this repository produces** — every figure PDF in `papers/<paper>/figures/` and every table in `papers/<paper>/tables/` — copied verbatim into their builds; those PDFs and `.tex` files are now committed (the PNG previews the scripts also write stay local), and each manuscript acknowledges *Replication code for every figure and table, and for the measures themselves, is available at https://github.com/skimeur/normalized-uncertainty*. The paper pages say so exhibit by exhibit.
- **Conventions the manuscripts adopted from the package on that occasion.** *Uncertain and Asymmetric Forecasts*: Figure 2 on the exact identity (mean individual variance plus disagreement, missing cells read as no mass, through the latest round) with the identity stated in Section 2; Figure 14 the current rendering with its caption rewritten to the panels as drawn; Table 3 prints $R^2 = 0.011$ and Table 5 $t = 8.9$, rounded once; Table 5's "old grid" row is the old grid before the 2012 announcement. *Tolerable Inflation, Intolerable Uncertainty*: Table 1's US row clustered by survey round, $(0.59)$ and $(2.67)$ (the Newey–West statistics of the stacked observations kept in the results file); Figure 3 and Appendix A.8 on the caption's denominator — respondents who reported a longer-term point (`DENOMINATOR = "reporting"`), so 39 to 52 respondents per round over the fit window, $r = 0.66$, RMSE 0.062, the expected-gap clock at $\eta = 0.18$ and $r = 0.58$, and the re-basing feedback numbers that follow (`fig03_benefit_of_doubt.rebasing_feedback` computes them); Table 5's extended rows on the December 2025 HICP vintage's tail closure ($+0.299$, $+0.226$; the respondent-filter check $+0.297$ against $+0.299$); the realized-shadow arm $0.377$; the share of the variation the distance explains printed $70\%$ (from 70.45, rounded once); Figure 2's excluded point 19.5, and the daily overlapping statistic quoted at sixty-three lags ($t \approx 13$) beside the one-lag $29$.
- `fig03_benefit_of_doubt.py` computes the re-basing feedback block of Appendix A.4 (the excess of re-based longer-term points over the target, the move at the crossing, the within-round difference, and the margin, multiplier, decay and half-lives on both clocks) and keeps the earlier all-rows denominator under `with_the_all_rows_denominator`; `tab01_arms_by_source.py` clusters the US row by round; `figA_abel2016_replication.py` also writes the appendix's reading of Abel et al.'s null through the law (the arms form on their window and on the full sample, fitted on their variance-based measure: $b_+ = +0.61$, the above-target regressor's spread 0.057 against 0.374, its sum 0.9 against 10.9 points), under `arms_form_on_their_measure`.

### 2026-09-24 — the public-data exhibits of *Tolerable Inflation, Intolerable Uncertainty* (phase G4)

- **Twelve scripts** in `papers/tolerable-inflation-intolerable-uncertainty/exhibits/`: seven figures, the appendix's replication figure with its table, three tables and `results_register.py` (every number of the survey law on one sample, from which the paper page's key-numbers table is generated); `run.py` rebuilds them in order. Checked against the manuscript: Figures 1, 3, 5, 6, 7 and Tables 1, 3, 6 identical; Figure 2 identical but for a hand-typed label; Figure 4 drawn from the printed market coefficients; the replication table identical on the authors' sample, one thousandth apart on the extended rows (HICP vintage of the tail closure).
- **Market legs carried as printed**: the swap and option numbers of Figures 1 and 4, Table 1 and Appendix A.4 are named constants flagged `computed: false` in the results files; `restricted/README.md` says so, exhibit by exhibit.
- **Inputs added**: FRED `T10YIE` and `CPILFESL`, the NY Fed workbooks under `nyfed/`, the Barro–Lee long file and the Global Macro Database under `crosscountry/` (`make data` reports them); the scenario matrices read from published PDFs travel with the repository as `inputs/nyfed_scenario_matrices_pdf_read.csv`, each row with its source. `tab03_cross_country.py` builds Barro's panel from the source when present and reads the panel it last built otherwise.
- Library: `io_ecb_spf.longer_term_points` / `longer_term_panel` (the four-to-five-years-ahead points of a round file), `exhibit.load_longer_term_points`; `law.kink_bootstrap` accepts a shared generator; `econometrics.wild_cluster_p` gains `add_one`.
- The retired subtitle of the tolerance paper removed from the package page and the library docstring.

### 2026-09-24 — the exhibits of *Uncertain and Asymmetric Forecasts* (phase G3)

- **Twenty scripts** in `papers/uncertain-and-asymmetric-forecasts/exhibits/`, one per figure and table of the manuscript (14 figures, 6 tables), each writing its exhibit and a results file; `run.py` rebuilds them in manuscript order. Checked against the manuscript: the six table files byte-identical but for two cells the manuscript had rounded twice (Table 3, $R^2$ 0.0115 printed 0.012; Table 5, $t = 8.947$ printed 9.0), eleven figures pixel-identical, two illustrations regenerated from their parameters (Figures 3 and 7), Figure 14 identical to the current output of the simulation code.
- **Figure 2** draws the equal-weight average of the individual densities with every missing cell read as no mass, so that the variance of the averaged density equals $W + D$ exactly (`io_ecb_spf.averaged_density`, the panel builder's preprocessing factored into `_prepare`); the manuscript's file, produced by an older script that averaged the reported cells only, overstated disagreement.
- `_common.style()` restores matplotlib's defaults before applying the manuscript's settings (the library's house style, which `Exhibit` applies, was leaking into the paper's figures); title and legend sizes are per-figure arguments.
- `_simulation.py`: the Monte Carlo of Section 7 (DGP, measures, strategies A, B, E, the four-panel figure), transcribed from the internal script with the same seed and draw order.
- `io_other.monthly_yoy`: year-on-year change lagged by calendar month, so a month skipped by a release (FRED's October 2025 CPI) does not shift the lag; `exhibit.load_us_quartiles` for the core questions' quartiles.
- Table 5's "old grid" row documented as the old grid before the 2012 announcement (81 rounds); the eight old-grid rounds of 2012–2013 go to the results file.
- Lint: `UP031` (printf-style formatting) ignored — the LaTeX cell templates read better that way.

### 2026-09-24 — the library completed (phase G2): readers, the certified pipeline, AC, NU at a = b = 1 by default

- **NU defaults to the unit calibration**, $r = 1$ ($a = b = 1$): no estimate, hence the same value for a forecaster-round whatever the sample; the fitted reading stays available through `r=NU_R_FITTED`, which now carries the ratio of the certified fit at full precision (2.2322, printed 2.23), as the papers' scripts do. `README.md`, `docs/METHODS.md` and the paper pages lead with the unit form.
- **Readers.** `io_ecb_spf` (the ECB round files to the flat and individual panels, the authoritative builder reproduced line for line; `build_panels` is the pipeline step), `growth` (the growth block, potential growth, NGU), `io_us_spf` (the Philadelphia Fed workbook), `io_ecb_data_portal` (the macro block, HICP, real GDP; the dataflow derived from the key, candidates probed, coverage printed), `io_other` (FRED, the EPU basket), `paths` (`NU_DATA_DIR`).
- **`asymmetry`**: Asymmetry Coherence, individual and by round, with the normalisation window an explicit argument and the scales reported.
- **`econometrics`**: the estimators with the papers' conventions named — Newey–West with the $n/(n-k)$ factor, White, cluster-robust, the restricted wild-cluster bootstrap, Wald; tests check them against `statsmodels`.
- **`law`**: round aggregates ($W$, $D$, $T$), the estimation sample, the law by object, the delta-method ratio, the split test, the kink profile and its bootstrap; the individual within/between split of the first commit, which no paper reports, is removed.
- **Reproduction tests** (`tests/test_reproduction.py`, run with the data present): the rebuilt individual panel byte-identical to the certified one; the law, the kink, AC and the EPU agreement at their printed digits; the US panel rebuilt to $10^{-15}$.
- `calendar.py` renamed `conventions.py` (the old name shadowed the standard library's `calendar` when Python was started inside the package folder); exact tail closures (`HICP_MIN`, `HICP_MAX`), the grid tables of both questionnaires, the AC conventions and `NU_R_DEFAULT` added.
- Citation blocks of both papers as the author gives them (`vansteenberghe2026tolerable`: "Working paper, Banque de France", 2026; `vansteenberghe2026uncertain`: "Working paper", forthcoming) in the README, the paper pages, `CITATION.cff` and `codemeta.json`; the retired subtitle of the tolerance paper removed everywhere.
- `examples/nu_and_ac_from_ecb_spf.py`: NU ($a = b = 1$) and AC from the round files in five steps, the AC window frozen on the papers' sample.

### 2026-09-21 — the fitted calibration aligned with the papers

- `NU_R_FITTED` is now 2.23, the ratio of the law on the average individual predictive variance (0.855/0.383): what the denominator divides is one forecaster's density. The round-mean total variance keeps its own ratio, 4.48, in `CERTIFIED` as `total_r_plus`; it is not the calibration. Both papers made the same change on 2026-09-21.
- `CERTIFIED` gains `W_r_plus` and `epu_corr_nu_fitted` (0.785). `corr_nu_ngu` is now the full-sample correlation, 0.66, with the credit-sample quarters' −0.06 beside it.
- The $[-1, 5]$ rule is described as coded: a round rule for the round-level law, which removes 2022Q4 through 2026Q2, and a per-density rule in the pooled individual fits.

### 2026-09-18 — repository opened (phase G1)

Skeleton and shared library started.

- Repository created, private. It becomes public when *Tolerable Inflation, Intolerable Uncertainty* is posted.
- Licences (MIT for code, CC BY 4.0 for produced exhibits), citation metadata (`CITATION.cff`, `codemeta.json`), packaging, `Makefile`, continuous integration.
- Public-safety gate (`scripts/check_public_safe.py`) active from the first commit: it refuses restricted code, redistributed data, local paths and internal working files. It runs in CI and as a test.
- Library: sample calendar and conventions (`conventions.py`), moments from binned density forecasts (`moments.py`), the NU and NGU measures and the orthogonalisation (`measures.py`), the two-arm variance law with its Wald tests and the kink profile (`law.py`), the house plotting style (`plotting.py`).
- Documentation: `docs/METHODS.md` (constructions, conventions, traps), `data/README.md` (every source with its keys, terms and download page), one page per paper with its exhibit map.
- No data is distributed, by design: the sources are downloaded from their official homes and the derived panels are built locally.

### Next

- The Zenodo DOI of this release, into `README.md` and `CITATION.cff`.
- **G7** — maintenance: a new data round is a new sample, never a silent change to the published one.
- The Barro–Lee build of the cross-country panel, tested once the 1994 long file is in the data layout.
