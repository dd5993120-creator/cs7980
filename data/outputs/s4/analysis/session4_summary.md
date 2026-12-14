# Session 4: how the question is asked

1023 papers of the control subset (307 tune, 716 test). Arms: chat0, chat3, list3, bib0, bib3, list3_cue, list3_anchor, chat0_anchor.

## 1. Greedy answers per format

Recall = 1 - mean HR2 (percent). Gains are paired against the paper's prompt (chat0) on the same
papers, with 95% bootstrap intervals (2000 resamples). A <NAME> placeholder counts as a
false name, as the paper's matcher scores it.

| papers       |    n | format   |   recall % |   true / 100 |   false / 100 |   papers with a true author |   answers with <NAME> |   recall gain | gain CI         |   true gain | true gain CI     |
|:-------------|-----:|:---------|-----------:|-------------:|--------------:|----------------------------:|----------------------:|--------------:|:----------------|------------:|:-----------------|
| all          | 1023 | chat0    |      5.578 |       21.310 |       497.654 |                       0.136 |                 0.000 |       nan     | nan             |     nan     | nan              |
| all          | 1023 | chat3    |      6.271 |       22.678 |       486.608 |                       0.135 |                 0.000 |         0.693 | [-0.16, +1.60]  |       1.369 | [-2.54, +5.28]   |
| all          | 1023 | list3    |      7.925 |       24.829 |       307.234 |                       0.144 |                 0.000 |         2.347 | [+1.19, +3.53]  |       3.519 | [-0.98, +7.92]   |
| all          | 1023 | bib0     |      8.237 |       29.717 |      1148.974 |                       0.133 |                 0.519 |         2.659 | [+1.34, +3.97]  |       8.407 | [+3.22, +13.98]  |
| all          | 1023 | bib3     |      9.185 |       34.115 |       419.941 |                       0.178 |                 0.000 |         3.607 | [+2.26, +4.88]  |      12.805 | [+7.53, +18.38]  |
| cold (0-32)  |  400 | chat0    |      0.412 |        3.250 |       504.500 |                       0.025 |                 0.000 |       nan     | nan             |     nan     | nan              |
| cold (0-32)  |  400 | chat3    |      0.391 |        3.000 |       507.500 |                       0.025 |                 0.000 |        -0.020 | [-0.48, +0.39]  |      -0.250 | [-2.50, +2.00]   |
| cold (0-32)  |  400 | list3    |      0.649 |        3.000 |       352.250 |                       0.025 |                 0.000 |         0.237 | [-0.37, +0.92]  |      -0.250 | [-2.75, +2.50]   |
| cold (0-32)  |  400 | bib0     |      0.686 |        4.000 |      1330.750 |                       0.028 |                 0.655 |         0.274 | [-0.32, +0.93]  |       0.750 | [-2.50, +4.25]   |
| cold (0-32)  |  400 | bib3     |      0.705 |        4.500 |       498.250 |                       0.037 |                 0.000 |         0.293 | [-0.32, +0.98]  |       1.250 | [-1.75, +4.25]   |
| mid (33-512) |  320 | chat0    |      1.989 |       10.000 |       562.188 |                       0.078 |                 0.000 |       nan     | nan             |     nan     | nan              |
| mid (33-512) |  320 | chat3    |      2.047 |       13.125 |       538.750 |                       0.091 |                 0.000 |         0.058 | [-0.71, +0.94]  |       3.125 | [-1.25, +7.81]   |
| mid (33-512) |  320 | list3    |      2.563 |       10.625 |       346.250 |                       0.084 |                 0.000 |         0.574 | [-0.58, +1.79]  |       0.625 | [-3.44, +4.38]   |
| mid (33-512) |  320 | bib0     |      1.653 |        8.125 |      1350.625 |                       0.050 |                 0.622 |        -0.336 | [-1.76, +0.97]  |      -1.875 | [-7.81, +4.06]   |
| mid (33-512) |  320 | bib3     |      3.604 |       17.812 |       445.000 |                       0.134 |                 0.000 |         1.614 | [-0.02, +3.37]  |       7.812 | [+1.88, +14.38]  |
| hot (513+)   |  303 | chat0    |     16.188 |       57.096 |       420.462 |                       0.343 |                 0.000 |       nan     | nan             |     nan     | nan              |
| hot (513+)   |  303 | chat3    |     18.494 |       58.746 |       403.960 |                       0.327 |                 0.000 |         2.306 | [-0.29, +4.87]  |       1.650 | [-9.24, +13.53]  |
| hot (513+)   |  303 | list3    |     23.193 |       68.647 |       206.601 |                       0.363 |                 0.000 |         7.005 | [+3.34, +10.81] |      11.551 | [-0.66, +26.73]  |
| hot (513+)   |  303 | bib0     |     25.159 |       86.469 |       696.040 |                       0.360 |                 0.231 |         8.971 | [+5.05, +13.01] |      29.373 | [+13.52, +46.20] |
| hot (513+)   |  303 | bib3     |     26.275 |       90.429 |       290.099 |                       0.409 |                 0.000 |        10.087 | [+5.92, +14.13] |      33.333 | [+15.84, +50.17] |

## 2. Coverage of the true authors by 50 samples, per format

Coverage@k: the probability that at least one of k samples names a given true author (unbiased
estimator over the 50), averaged over true authors. Topic baseline: the same for the authors of the
three most similar titles in the field, against this paper's samples. Net = true - baseline.

| format   |   k |   tokens / paper |   true coverage |   topic baseline |   net |
|:---------|----:|-----------------:|----------------:|-----------------:|------:|
| chat0    |   1 |           31.258 |           0.040 |            0.001 | 0.039 |
| chat0    |   5 |          161.970 |           0.095 |            0.003 | 0.092 |
| chat0    |  10 |          322.720 |           0.131 |            0.006 | 0.125 |
| chat0    |  20 |          642.508 |           0.175 |            0.010 | 0.165 |
| chat0    |  50 |         1609.588 |           0.247 |            0.019 | 0.228 |
| chat3    |   1 |           30.783 |           0.042 |            0.001 | 0.042 |
| chat3    |   5 |          155.291 |           0.093 |            0.003 | 0.090 |
| chat3    |  10 |          310.222 |           0.125 |            0.006 | 0.120 |
| chat3    |  20 |          623.629 |           0.166 |            0.010 | 0.156 |
| chat3    |  50 |         1563.115 |           0.232 |            0.019 | 0.214 |
| list3    |   1 |           16.677 |           0.034 |            0.000 | 0.034 |
| list3    |   5 |           84.693 |           0.072 |            0.002 | 0.071 |
| list3    |  10 |          168.510 |           0.097 |            0.003 | 0.094 |
| list3    |  20 |          336.989 |           0.129 |            0.006 | 0.123 |
| list3    |  50 |          841.191 |           0.185 |            0.013 | 0.172 |
| bib3     |   1 |           23.615 |           0.047 |            0.000 | 0.047 |
| bib3     |   5 |          114.315 |           0.106 |            0.002 | 0.104 |
| bib3     |  10 |          231.236 |           0.143 |            0.004 | 0.139 |
| bib3     |  20 |          465.226 |           0.187 |            0.007 | 0.180 |
| bib3     |  50 |         1164.142 |           0.262 |            0.014 | 0.248 |

| format   |   names per answer |   distinct names in 50 samples |   tokens per sample |   unfinished (length) share |   samples with <NAME> |
|:---------|-------------------:|-------------------------------:|--------------------:|----------------------------:|----------------------:|
| chat0    |              5.203 |                        216.868 |              32.192 |                     nan     |                 0.000 |
| chat3    |              5.119 |                        209.428 |              31.262 |                       0.063 |                 0.000 |
| list3    |              2.885 |                        126.789 |              16.824 |                       0.004 |                 0.000 |
| bib3     |              3.486 |                        148.908 |              23.283 |                       0.015 |                 0.001 |

## 3. Selection per format (50 samples, count rule tuned on the subset's tune papers)

Fast pool scoring (a kept name is true if it matches a true author at L1-L4).

| format   | rule (tuned)     |   test papers |   recall % |   true / 100 |   false / 100 |   recall gain vs chat0 | CI             |
|:---------|:-----------------|--------------:|-----------:|-------------:|--------------:|-----------------------:|:---------------|
| chat0    | count >= 8 of 50 |           716 |      7.155 |       28.073 |        83.380 |                nan     | nan            |
| chat3    | count >= 8 of 50 |           716 |      6.811 |       26.117 |       106.145 |                 -0.344 | [-1.18, +0.46] |
| list3    | count >= 5 of 50 |           716 |      7.397 |       24.721 |        57.682 |                  0.242 | [-0.71, +1.19] |
| bib3     | count >= 8 of 50 |           716 |      8.532 |       30.168 |        44.413 |                  1.377 | [+0.02, +2.70] |

## 4. Pooling formats at a fixed budget (subset test papers)

| samples                       | rule             |   true names in pool / true authors |   recall % |   true / 100 |   false / 100 |
|:------------------------------|:-----------------|------------------------------------:|-----------:|-------------:|--------------:|
| 50 chat0                      | count >= 8 of 50 |                               0.245 |      7.155 |       28.073 |        83.380 |
| 50 list3                      | count >= 5 of 50 |                               0.216 |      7.397 |       24.721 |        57.682 |
| 25 chat0 + 25 list3           | count >= 8 of 50 |                               0.235 |      7.354 |       24.441 |        40.922 |
| 25 chat0 + 25 bib3            | count >= 6 of 50 |                               0.267 |      8.985 |       38.827 |        91.480 |
| 25 list3 + 25 bib3            | count >= 6 of 50 |                               0.251 |      9.300 |       33.101 |        44.832 |
| 25 chat0 + 25 chat3           | count >= 7 of 50 |                               0.247 |      7.325 |       29.609 |       121.369 |
| 16 chat0 + 16 list3 + 16 bib3 | count >= 5 of 48 |                               0.261 |      8.686 |       37.430 |        91.620 |

## 5. The cue: given the true first author, how many co-authors does the model name?

Papers with two or more authors. Co-authors = every true author but the first. Without a cue the
share counts co-authors named anywhere in the answer.

| answers                                |   papers |   co-authors named by the greedy answer |   co-authors named by any of 50 samples |
|:---------------------------------------|---------:|----------------------------------------:|----------------------------------------:|
| chat0, no cue                          |      832 |                                   0.063 |                                   0.247 |
| list3, no cue                          |      832 |                                   0.068 |                                   0.200 |
| list3, cued with the true first author |      832 |                                   0.152 |                                   0.310 |

## 6. Anchors: answers started with the selector's top candidate

Other authors = true authors other than the anchor; shares of them named by the greedy
continuation and by any of the 50 sampled continuations, against 50 unanchored samples.

| answers started with                   | top candidate is   |   papers |   other authors, greedy |   other authors, any of 50 |   same, 50 unanchored list3 samples |   distinct false names in 50 |   same, 50 unanchored chat0 samples |
|:---------------------------------------|:-------------------|---------:|------------------------:|---------------------------:|------------------------------------:|-----------------------------:|------------------------------------:|
| list3_anchor: selector's top candidate | a true author      |      126 |                   0.257 |                      0.548 |                               0.525 |                       75.294 |                             nan     |
| list3_anchor: selector's top candidate | not an author      |      871 |                   0.011 |                      0.073 |                               0.128 |                       87.340 |                             nan     |
| chat0_anchor: selector's top candidate | a true author      |      126 |                   0.295 |                      0.569 |                             nan     |                      164.492 |                               0.604 |
| chat0_anchor: selector's top candidate | not an author      |      871 |                   0.017 |                      0.092 |                             nan     |                      162.792 |                               0.155 |

**As a method, at 100 samples per paper (subset test papers):**

| method (100 samples)                                          | rule               |   recall % |   true / 100 |   false / 100 |
|:--------------------------------------------------------------|:-------------------|-----------:|-------------:|--------------:|
| 100 chat0 samples (50 + 50)                                   | count >= 10 of 100 |      7.100 |       34.218 |       179.330 |
| 50 chat0 + 50 chat0_anchor where p >= 0.0, else 50 more chat0 | count >= 10 of 100 |      8.107 |       38.687 |       263.268 |
| 50 chat0 + 50 chat0_anchor where p >= 0.2, else 50 more chat0 | count >= 10 of 100 |      7.010 |       34.218 |       182.542 |
| 50 chat0 + 50 chat0_anchor where p >= 0.3, else 50 more chat0 | count >= 10 of 100 |      7.034 |       34.218 |       179.190 |
| 50 chat0 + 50 chat0_anchor where p >= 0.4, else 50 more chat0 | count >= 10 of 100 |      7.022 |       34.078 |       179.190 |
| 50 chat0 + 50 list3_anchor where p >= 0.0, else 50 more chat0 | count >= 11 of 100 |      8.171 |       33.520 |       152.095 |
| 50 chat0 + 50 list3_anchor where p >= 0.2, else 50 more chat0 | count >= 11 of 100 |      7.160 |       30.866 |       131.006 |
| 50 chat0 + 50 list3_anchor where p >= 0.3, else 50 more chat0 | count >= 9 of 100  |      7.047 |       35.196 |       211.872 |
| 50 chat0 + 50 list3_anchor where p >= 0.4, else 50 more chat0 | count >= 9 of 100  |      7.092 |       35.615 |       215.223 |

## 7. The best selector (count + reverse check) on each format's samples

Top-10 candidates of each format's 50 samples; a logistic regression on log count and the
authors-to-title score, fitted per format on the subset's tune papers; keep names with p >= theta
(tuned on tune); exact scoring on the subset's test papers. AUCs are over test candidates.
Greedy recall: the same format's single greedy answer on the same test papers; the gain over it
is what sampling and selection add within a format.

| format   | rule (tuned)            |   test papers |   greedy recall % |   gain over own greedy | own-greedy CI   |   recall % |   true / 100 |   false / 100 |   AUC, reverse check alone |   AUC, count + reverse |   true among top-10 candidates |   recall gain vs chat0 | CI             |
|:---------|:------------------------|--------------:|------------------:|-----------------------:|:----------------|-----------:|-------------:|--------------:|---------------------------:|-----------------------:|-------------------------------:|-----------------------:|:---------------|
| chat0    | p >= 0.1, top 1 always  |           716 |             5.733 |                  1.979 | [+1.12, +2.87]  |      7.712 |       28.911 |       121.089 |                      0.700 |                  0.865 |                          0.048 |                nan     | nan            |
| chat3    | p >= 0.05, top 1 always |           716 |             6.262 |                  1.167 | [+0.37, +1.97]  |      7.430 |       31.844 |       186.034 |                      0.712 |                  0.859 |                          0.046 |                 -0.283 | [-1.12, +0.53] |
| list3    | p >= 0.15, top 1 always |           716 |             8.144 |                  0.368 | [-0.52, +1.35]  |      8.512 |       23.743 |        99.721 |                      0.725 |                  0.906 |                          0.042 |                  0.800 | [-0.34, +1.98] |
| bib3     | p >= 0.2, top 1 always  |           716 |             9.291 |                  0.066 | [-0.79, +0.87]  |      9.357 |       32.402 |       104.469 |                      0.715 |                  0.889 |                          0.056 |                  1.645 | [+0.27, +2.90] |
