# Numbers printed in the text of the December 2026 version

  grwb1 vs 1960-1965: corr +1.000 (n=108)
  grwb2 vs 1965-1970: corr +1.000 (n=113)
  grwb3 vs 1970-1975: corr +1.000 (n=117)
  grwb4 vs 1975-1980: corr +1.000 (n=119)
  grwb5 vs 1980-1985: corr +1.000 (n=124)
  grwb6 vs 1985-1990: corr +1.000 (n=119)
  1985-90: gvxdxe / geetot / tot carried forward from 1980-85; investment ratio from the Summers-Heston v5 block invsh56
panel built from barlee_long.csv and gmd_2025_12_subset.parquet: 408 country-periods; written to derived/crosscountry_panel.csv
  grwb1 vs 1960-1965: corr +1.000 (n=108)
  grwb2 vs 1965-1970: corr +1.000 (n=113)
  grwb3 vs 1970-1975: corr +1.000 (n=117)
  grwb4 vs 1975-1980: corr +1.000 (n=119)
  grwb5 vs 1980-1985: corr +1.000 (n=124)
  grwb6 vs 1985-1990: corr +1.000 (n=119)
  1985-90: gvxdxe / geetot / tot carried forward from 1980-85; investment ratio from the Summers-Heston v5 block invsh56
panel built from barlee_long.csv and gmd_2025_12_subset.parquet: 408 country-periods; written to derived/crosscountry_panel.csv
  grwb1 vs 1960-1965: corr +1.000 (n=108)
  grwb2 vs 1965-1970: corr +1.000 (n=113)
  grwb3 vs 1970-1975: corr +1.000 (n=117)
  grwb4 vs 1975-1980: corr +1.000 (n=119)
  grwb5 vs 1980-1985: corr +1.000 (n=124)
  grwb6 vs 1985-1990: corr +1.000 (n=119)
  1985-90: gvxdxe / geetot / tot carried forward from 1980-85; investment ratio from the Summers-Heston v5 block invsh56
panel built from barlee_long.csv and gmd_2025_12_subset.parquet: 408 country-periods; written to derived/crosscountry_panel.csv
A_lower_arm_by_window: {'full': {'n': 109, 'b_minus': 0.004399774486878812, 't_minus': 0.04547921122364335, 'b_plus': 0.8545993986855123, 't_plus': 12.223673770917511, 'p_symmetric': 4.480924501094594e-22}, '1999_2016Q3': {'n': 72, 'b_minus': 0.12643799728127733, 't_minus': 2.5840732766413, 'b_plus': 0.4550542060164756, 't_plus': 3.186569950440675, 'p_symmetric': 0.0052994752728407184}, '2016Q4_2026': {'n': 37, 'b_minus': -0.44493250756026864, 't_minus': -3.2877753731965766, 'b_plus': 0.6116365719361325, 't_plus': 9.490627781401255, 'p_symmetric': 1.7007852479547928e-20}, '2016Q4_2023': {'n': 28, 'b_minus': -0.31588300041029516, 't_minus': -1.4758052240148989, 'b_plus': 0.6666219790494947, 't_plus': 6.324977966218348, 'p_symmetric': 5.273655982882705e-13}}
B_purge_inference: {'loan_window': {'rounds': 31, 'share_predicted_by_distance': 0.8563368228881242, 'corr_raw_mu': 0.9479728295734956, 'corr_raw_dfr': 0.28248185254859975, 'corr_raw_nu': -0.04452154809297322}, '1999_2019': {'rounds': 85, 'share_predicted_by_distance': 0.0091448008710985}}
C_barro_collinearity: {'country_periods': 408, 'raw': {'corr_with_mean_inflation': 0.8281277212560767, 'r2_on_other_regressors': 0.7253305989897761, 'regression_sample': 241}, 'purged': {'corr_with_mean_inflation': 0.4886976610962251, 'r2_on_other_regressors': 0.4355379771633745, 'regression_sample': 241}}
D_euro_area_magnitude: {'purged_by_window': {'1999-2008': 0.2842360131176865, '1999-2020': 0.5445653782805847, '2011-2020': 0.6207165222660196, '2016-2025': 1.2823481665115757, '2021-2025': 1.1428382945062654}, 'effect_pp': 0.10512945887486508, 'interval_95_pp': [0.010527781464689927, 0.19973113628504022], 'other_windows_pp': [0.09427839445916308, 0.08525016975945131, 0.14222477435983943, 0.07439910534374931], 'per_capita_growth_1999_2025': 1.1037037037037036, 'coefficient_col5': {'b': -0.14249378076023955, 'se': 0.06542055834576525}}
E_us_not_convex_1968_79: {'rounds': 44, 'b_quadratic': -0.008374570519798893, 'se_quadratic': 0.013187973620586057, 'p_one_sided_convex': 0.7372909176747635}
F_model: {'pass_through_at_lambda0_phi1.5': 2.4280911468061275, 'full_information_band_rho0.5': [0.4850000000000001, 1.125]}
G_horizons: {'ratios': {'2Y': {'ratio': 0.46916314404589204, 'interval_95': [0.2850178493540335, 0.6533084387377506], 'common_rounds': 103}, '5Y': {'ratio': 0.23151335956020164, 'interval_95': [0.13152884033902235, 0.33149787878138093], 'common_rounds': 103}}, 'W_5Y_before_2021Q4': 0.6493525446475016, 'W_5Y_2022_2024': 0.9750844625137622, 'level_5Y_rise_2022_2024': 0.25401125926293067, 'level_5Y_arms': {'b_minus': -0.29072496244988466, 't_minus': -6.14408097898375, 'b_plus': 0.13754365498986182, 't_plus': 6.0799111370452135}}
H_kink_without_closing_the_bins: {'censored_normal': {'rounds': 110, 'kink': 1.868563039593023, 'set_95': [1.758563039593023, 1.9885630395930232]}, 'interquartile': {'rounds': 110, 'kink': 1.828563039593023, 'set_95': [1.6785630395930229, 1.9485630395930231]}}
I_barro_reference_and_rebuild: {'purged_one_sided_2': {'b': -0.1314642884631514, 't': -2.2802324370330704, 'wild_p': 0.024024024024024024}, 'purged_symmetric_2': {'b': -0.12854495952634215, 't': -1.7200516133140298, 'wild_p': 0.07907907907907907}, 'rebuild': {'within_two_se': 11, 'missed': ['inv', 'lfert'], 'interaction': [-0.43367308761557766, 0.14554634161890687], 'r2': 0.6025430080564609, 'n': 241, 'inflation_alone': [-0.01703683916227042, 0.004837420688036974]}}
J_realized_at_survey_horizon: {'realized_quarterly_b_plus': 0.37749798352319586, 'realized_at_survey_horizon': 1.5099919340927834, 'survey_b_plus': 0.8545993986855126, 'survey_over_realized': 0.5659628898607088}
K_gdp_growth_placebo: {'rounds': 108, 'b_minus': 0.9011508522340458, 't_minus': 3.1216605201278447, 'b_plus': 0.5790497046421721, 't_plus': 3.4103896466572556, 'p_symmetric': 0.20200578730301078}
