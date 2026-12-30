# Numbers of the running text of Section 2.5

Source of the results: `saved`, profile `full`.
Rules: `equal`, the value rounded half up to the printed places is the printed one; `at_most`, the text says "at most"; `range_contains`, the text says "about" and the printed value lies between the smallest and the largest computed values.

| Id | Line | What it is | Printed | Computed | Rule | Matches |
|---|---|---|---|---|---|---|
| N1-05_largest_likelihood_gain | dissertacao_AnaOvidio.txt:2371 | largest increase of the log-likelihood with 48 drawn points instead of 16 | 0,07 | 0,0664528 | equal, 2 decimal places | yes |
| N1-06_fits_with_changed_effect | dissertacao_AnaOvidio.txt:2372 | fits in which tau_30 changed by more than 0.005 | 4 | 4 | equal, 0 decimal places | yes |
| N1-07_share_log_search_below | dissertacao_AnaOvidio.txt:2373 | share of fits (%) with log-likelihood more than 0.1 below in the search in log sigma^2 | 22 | 21,6667 | equal, 0 decimal places | yes |
| N1-08_smallest_coverage_standard_error | dissertacao_AnaOvidio.txt:2402 | smallest Monte Carlo standard error (percentage points) among the coverages of Tables 2.7 and 2.8 | 1,1 | 1,10397 | equal, 1 decimal places | yes |
| N1-09_largest_coverage_standard_error | dissertacao_AnaOvidio.txt:2402 | largest Monte Carlo standard error (percentage points) among the coverages of Tables 2.7 and 2.8 | 3,2 | 3,20858 | equal, 1 decimal places | yes |
| N1-10_nominal_coverage_standard_error | dissertacao_AnaOvidio.txt:2403 | Monte Carlo standard error (percentage points) of a coverage of 95% with the replicas of the models with constant tau | 0,5 | 0,48734 | equal, 1 decimal places | yes |
| N1-11_variance_ratio_standard_error | dissertacao_AnaOvidio.txt:2404 | standard error of the variance ratio, sqrt(2/(R - 1)) | 0,03 | 0,0316307 | equal, 2 decimal places | yes |
| N1-12_largest_rmse_change | dissertacao_AnaOvidio.txt:2406 | largest change of the RMSE of M3 with the exclusion of eight periods | 0,003 | 0,00270939 | at_most, 3 decimal places | yes |
| N1-13_largest_coverage_change | dissertacao_AnaOvidio.txt:2406 | largest change (percentage points) of the coverages of M3 (tau_30 and tau_bar) with the exclusion of eight periods | 3 | 3 | at_most, 0 decimal places | yes |
| N1-14_variance_ratio_simple_to_deterministic | dissertacao_AnaOvidio.txt:2413 | ratio of the variance of the difference in means to that of the deterministic model from the eighth day on, in DC and EC (about 1.5): smallest and largest value | 1,5 | 1,3453 to 1,59526 | range_contains, 1 decimal places | yes |
| N1-15_largest_state_space_variance_reduction | dissertacao_AnaOvidio.txt:2414 | largest reduction (%) of the variance of the state space model relative to the deterministic model in scenario EC | 18 | 18,4099 | equal, 0 decimal places | yes |
| N1-16_phi_m3_en_day_10 | dissertacao_AnaOvidio.txt:2479 | phi estimated by M3 on day 10 of scenario EN, in the first replica | 0,02 | 0,0198433 | equal, 2 decimal places | yes |
| N1-17_phi_m3_en_day_11 | dissertacao_AnaOvidio.txt:2479 | phi estimated by M3 on day 11 of scenario EN, in the first replica | 0,78 | 0,776906 | equal, 2 decimal places | yes |
| N1-18_phi_m3_dn_day_7 | dissertacao_AnaOvidio.txt:2479 | phi estimated by M3 on day 7 of scenario DN, in the first replica | 0,47 | 0,471638 | equal, 2 decimal places | yes |
| N1-19_phi_m3_dn_day_8 | dissertacao_AnaOvidio.txt:2479 | phi estimated by M3 on day 8 of scenario DN, in the first replica | 0,05 | 0,0514585 | equal, 2 decimal places | yes |
| N1-20_m2_en_last_day | dissertacao_AnaOvidio.txt:2480 | M2 on the last day of scenario EN, in the first replica | 0,43 | 0,431307 | equal, 2 decimal places | yes |
| N1-21_true_effect_en_last_day | dissertacao_AnaOvidio.txt:2481 | true effect on the last day of scenario EN, in the first replica | 0,16 | 0,15805 | equal, 2 decimal places | yes |
| N1-22_m2c_en_last_day | dissertacao_AnaOvidio.txt:2481 | M2c on the last day of scenario EN, in the first replica | 0,23 | 0,228501 | equal, 2 decimal places | yes |
| N1-23_m3_en_last_day | dissertacao_AnaOvidio.txt:2481 | M3 on the last day of scenario EN, in the first replica | 0,27 | 0,26811 | equal, 2 decimal places | yes |
| N1-24_m3_dq_day_30_daily_tracking | dissertacao_AnaOvidio.txt:2381 | M3 on day 30 of scenario DQ in the daily tracking (figures) | 0,238 | 0,237554 | equal, 3 decimal places | yes |
| N1-25_m3_dq_day_30_replica_zero | dissertacao_AnaOvidio.txt:2381 | M3 on day 30 of scenario DQ in replica 0 (tables) | 0,229 | 0,228582 | equal, 3 decimal places | yes |
| N1-26_smallest_constant_model_mean | dissertacao_AnaOvidio.txt:2435 | smallest mean of the estimates of the models with constant tau (DC and EC) | 0,249 | 0,248675 | equal, 3 decimal places | yes |
| N1-27_largest_constant_model_mean | dissertacao_AnaOvidio.txt:2435 | largest mean of the estimates of the models with constant tau (DC and EC) | 0,250 | 0,249731 | equal, 3 decimal places | yes |
| N1-28_smallest_m1_bias | dissertacao_AnaOvidio.txt:2578 | smallest bias of M1 on the last day among the scenarios | -0,010 | -0,00980273 | equal, 3 decimal places | yes |
| N1-29_largest_m1_bias | dissertacao_AnaOvidio.txt:2578 | largest bias of M1 on the last day among the scenarios | 0,010 | 0,00997591 | equal, 3 decimal places | yes |
| N1-30_smallest_m3_bias | dissertacao_AnaOvidio.txt:2578 | smallest bias of M3 on the last day among the scenarios | -0,005 | -0,00512866 | equal, 3 decimal places | yes |
| N1-31_largest_m3_bias | dissertacao_AnaOvidio.txt:2578 | largest bias of M3 on the last day among the scenarios | 0,003 | 0,00270751 | equal, 3 decimal places | yes |
| N1-32_smallest_decay_bias | dissertacao_AnaOvidio.txt:2579 | smallest bias of M2 and M2c on the last day among the scenarios | -0,024 | -0,0244167 | equal, 3 decimal places | yes |
| N1-33_largest_decay_bias | dissertacao_AnaOvidio.txt:2579 | largest bias of M2 and M2c on the last day among the scenarios (the text prints 0) | 0,000 | 0,000252489 | equal, 3 decimal places | yes |
| N1-34_m2_bias_dq | dissertacao_AnaOvidio.txt:2603 | bias of M2 in scenario DQ | -0,024 | -0,0240957 | equal, 3 decimal places | yes |
| N1-35_m2c_bias_dq | dissertacao_AnaOvidio.txt:2603 | bias of M2c in scenario DQ | -0,024 | -0,0242041 | equal, 3 decimal places | yes |
| N1-36_m3_rmse_excess | dissertacao_AnaOvidio.txt:2468 | how much the RMSE of M3 is above (%) that of the state space model with constant tau in the same replicas, in DC and EC (about 35%): smallest and largest value | 35 | 33,9414 to 34,9722 | range_contains, 0 decimal places | yes |
| N1-37_smallest_m3_coverage_constant_effect | dissertacao_AnaOvidio.txt:2469 | smallest coverage (%) of M3 in the scenarios of constant effect | 94,5 | 94,5 | equal, 1 decimal places | yes |
| N1-38_largest_m3_coverage_constant_effect | dissertacao_AnaOvidio.txt:2469 | largest coverage (%) of M3 in the scenarios of constant effect | 96,5 | 96,5 | equal, 1 decimal places | yes |
| N1-39_smallest_median_phi_large_error | dissertacao_AnaOvidio.txt:2621 | smallest median of phi in the replicas with error of tau_bar above 0.10 (DQ, EN and EQ) | 0,91 | 0,906468 | equal, 2 decimal places | yes |
| N1-40_largest_median_phi_large_error | dissertacao_AnaOvidio.txt:2621 | largest median of phi in the replicas with error of tau_bar above 0.10 (DQ, EN and EQ) | 0,94 | 0,944252 | equal, 2 decimal places | yes |
| N1-41_smallest_median_phi_all | dissertacao_AnaOvidio.txt:2622 | smallest median of phi in all the replicas (DQ, EN and EQ) | 0,68 | 0,679386 | equal, 2 decimal places | yes |
| N1-42_largest_median_phi_all | dissertacao_AnaOvidio.txt:2622 | largest median of phi in all the replicas (DQ, EN and EQ) | 0,85 | 0,853087 | equal, 2 decimal places | yes |
| N1-43_dn_replicas_large_error | dissertacao_AnaOvidio.txt:2622 | replicas of scenario DN with error of tau_bar above 0.10 | 10 | 10 | equal, 0 decimal places | yes |
| N1-44_dn_median_phi_large_error | dissertacao_AnaOvidio.txt:2622 | median of phi in those replicas of scenario DN | 0,78 | 0,776478 | equal, 2 decimal places | yes |
| N1-45_smallest_median_sd_large_error | dissertacao_AnaOvidio.txt:2623 | smallest median of the reported standard deviation of tau_bar in the replicas with error above 0.10 (DQ, EN and EQ) | 0,04 | 0,0425026 | equal, 2 decimal places | yes |
| N1-46_largest_median_sd_large_error | dissertacao_AnaOvidio.txt:2623 | largest median of the reported standard deviation of tau_bar in the replicas with error above 0.10 (DQ, EN and EQ) | 0,06 | 0,0641204 | equal, 2 decimal places | yes |
| N1-47_smallest_median_sd_others | dissertacao_AnaOvidio.txt:2623 | smallest median of the reported standard deviation in the other replicas (DQ, EN and EQ) | 0,03 | 0,029818 | equal, 2 decimal places | yes |
| N1-48_largest_median_sd_others | dissertacao_AnaOvidio.txt:2623 | largest median of the reported standard deviation in the other replicas (DQ, EN and EQ) | 0,04 | 0,0362105 | equal, 2 decimal places | yes |
| N1-49_intervals_covering_large_error | dissertacao_AnaOvidio.txt:2624 | 95% intervals that contain tau_bar among the replicas with error above 0.10 (six scenarios) | 5 | 5 | equal, 0 decimal places | yes |
| N1-50_replicas_large_error | dissertacao_AnaOvidio.txt:2624 | replicas with error of tau_bar above 0.10 (six scenarios) | 67 | 67 | equal, 0 decimal places | yes |
| N1-51_phi_at_lower_bound_all | dissertacao_AnaOvidio.txt:2631 | fits of M3 (%) with phi at the lower bound of the search, in the six scenarios (also in line 2260) | 9 | 8,58333 | equal, 0 decimal places | yes |
| N1-52_phi_at_lower_bound_dc | dissertacao_AnaOvidio.txt:2632 | fits of M3 (%) with phi at the lower bound in scenario DC | 21 | 21 | equal, 0 decimal places | yes |
| N1-53_phi_at_lower_bound_ec | dissertacao_AnaOvidio.txt:2632 | fits of M3 (%) with phi at the lower bound in scenario EC | 24,5 | 24,5 | equal, 1 decimal places | yes |
| N1-54_state_space_mean_en | dissertacao_AnaOvidio.txt:2634 | mean of the state space model with constant tau on the last day, scenario EN | 0,297 | 0,296994 | equal, 3 decimal places | yes |
| N1-55_mean_accumulated_effect_en | dissertacao_AnaOvidio.txt:2635 | mean effect accumulated up to the last day, scenario EN | 0,300 | 0,299961 | equal, 3 decimal places | yes |
| N1-56_long_run_coverage_en | dissertacao_AnaOvidio.txt:2636 | coverage (%) of tau_bar by the interval of the state space model with constant tau, scenario EN | 54 | 54 | equal, 0 decimal places | yes |
| N1-57_mean_above_long_run | dissertacao_AnaOvidio.txt:2635 | how much that mean is above tau_bar (%) | 19 | 18,7975 | equal, 0 decimal places | yes |
| N1-58_long_run_coverage_standard_error | dissertacao_AnaOvidio.txt:2636 | Monte Carlo standard error of that coverage (percentage points) | 5 | 4,98397 | equal, 0 decimal places | yes |
