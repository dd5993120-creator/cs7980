# Free selection features from the samples

Top-10 candidates per paper (by sample count). Logistic regressions fitted on tune candidates,
scored on test candidates. AUC is pooled within papers; top-1 is the share of papers with a true
candidate whose top-scored candidate is true.

| score                                     |   AUC |   top-1 true | coefficients (standardised)                                                                                                                                                                                                                              |
|:------------------------------------------|------:|-------------:|:---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| first_share alone                         | 0.537 |        0.194 | nan                                                                                                                                                                                                                                                      |
| mean_pos alone                            | 0.506 |        0.188 | nan                                                                                                                                                                                                                                                      |
| form_share alone                          | 0.449 |        0.192 | nan                                                                                                                                                                                                                                                      |
| co_top alone                              | 0.530 |        0.192 | nan                                                                                                                                                                                                                                                      |
| len_match alone                           | 0.547 |        0.193 | nan                                                                                                                                                                                                                                                      |
| in_greedy alone                           | 0.597 |        0.384 | nan                                                                                                                                                                                                                                                      |
| logistic: count                           | 0.744 |        0.433 | {'log_count': np.float64(1.11)}                                                                                                                                                                                                                          |
| logistic: count + reverse                 | 0.773 |        0.473 | {'log_count': np.float64(1.01), 'rev_pmi': np.float64(0.49)}                                                                                                                                                                                             |
| logistic: count + free features           | 0.745 |        0.426 | {'log_count': np.float64(1.16), 'first_share': np.float64(-0.01), 'mean_pos': np.float64(0.02), 'form_share': np.float64(0.07), 'co_top': np.float64(-0.03), 'len_match': np.float64(-0.03), 'in_greedy': np.float64(-0.07)}                             |
| logistic: count + reverse + free features | 0.774 |        0.471 | {'log_count': np.float64(1.05), 'rev_pmi': np.float64(0.49), 'first_share': np.float64(-0.04), 'mean_pos': np.float64(0.0), 'form_share': np.float64(0.05), 'co_top': np.float64(-0.01), 'len_match': np.float64(-0.03), 'in_greedy': np.float64(-0.04)} |
| logistic: count + reverse + first_share   | 0.773 |        0.470 | {'log_count': np.float64(1.02), 'rev_pmi': np.float64(0.49), 'first_share': np.float64(-0.04)}                                                                                                                                                           |
| logistic: count + reverse + mean_pos      | 0.774 |        0.472 | {'log_count': np.float64(1.02), 'rev_pmi': np.float64(0.49), 'mean_pos': np.float64(0.04)}                                                                                                                                                               |
| logistic: count + reverse + form_share    | 0.773 |        0.472 | {'log_count': np.float64(1.01), 'rev_pmi': np.float64(0.49), 'form_share': np.float64(0.04)}                                                                                                                                                             |
| logistic: count + reverse + co_top        | 0.773 |        0.473 | {'log_count': np.float64(1.01), 'rev_pmi': np.float64(0.49), 'co_top': np.float64(-0.01)}                                                                                                                                                                |
| logistic: count + reverse + len_match     | 0.772 |        0.471 | {'log_count': np.float64(1.02), 'rev_pmi': np.float64(0.49), 'len_match': np.float64(-0.03)}                                                                                                                                                             |
| logistic: count + reverse + in_greedy     | 0.774 |        0.473 | {'log_count': np.float64(1.05), 'rev_pmi': np.float64(0.49), 'in_greedy': np.float64(-0.05)}                                                                                                                                                             |

**Paired bootstrap on test papers, against count + reverse:**

|   AUC gain | AUC 95% CI       |   top-1 gain | top-1 95% CI     | combination                     |
|-----------:|:-----------------|-------------:|:-----------------|:--------------------------------|
|      0.001 | [-0.001, +0.004] |       -0.002 | [-0.010, +0.005] | count + reverse + free features |
|     -0.027 | [-0.035, -0.019] |       -0.048 | [-0.068, -0.029] | count + free features           |

**End to end** (keep candidates with p >= theta and always the top one; theta tuned on tune;
test scored with the paper's matcher):

| selector                        |   theta (tuned) |   test papers |   recall % |   true / 100 |   false / 100 |
|:--------------------------------|----------------:|--------------:|-----------:|-------------:|--------------:|
| count + reverse                 |            0.10 |          6374 |       4.70 |        16.08 |        112.55 |
| count + reverse + free features |            0.10 |          6374 |       4.66 |        16.25 |        112.75 |
