# Generate-then-select in the team's unit (recall = 1 - HR2)

Recall is 1 - mean HR2 over papers, in percent; gains are paired against the default answer on
the same papers, with 95% bootstrap intervals (2000 resamples). True / false: names per 100
papers. Tuned rules are chosen on the tune split (2,734 papers) and scored once on test (6,374).

Chosen on tune: count >= 7; count + reverse, p >= 0.1 (top 1 always) (tuned); count + reverse, expected-score rule (n x 0.75, tuned).

## test, all (6,374 papers)

| method                                                 |    n |   recall % |   recall gain | recall gain CI   |   true / 100 |   true gain |   false / 100 |   false gain |
|:-------------------------------------------------------|-----:|-----------:|--------------:|:-----------------|-------------:|------------:|--------------:|-------------:|
| default answer                                         | 6374 |        3.1 |         nan   | nan              |         13.4 |       nan   |         516.1 |        nan   |
| most frequent list (50 samples)                        | 6374 |        3.6 |           0.5 | [+0.2, +0.7]     |         12.6 |        -0.8 |         493.3 |        -22.8 |
| count >= 7 of 50 (tuned)                               | 6374 |        4.2 |           1.0 | [+0.8, +1.2]     |         17.2 |         3.9 |         101.2 |       -414.9 |
| count + reverse, p >= 0.1 (top 1 always) (tuned)       | 6374 |        4.7 |           1.6 | [+1.3, +1.8]     |         16.1 |         2.7 |         112.6 |       -403.6 |
| count + reverse, expected-score rule (n x 0.75, tuned) | 6374 |        5.0 |           1.9 | [+1.6, +2.1]     |         21.6 |         8.3 |         423.3 |        -92.8 |
| thinking mode (CoT), 1 answer                          | 6374 |        4.2 |           1.1 | [+0.8, +1.4]     |         15.4 |         2.1 |         331.1 |       -185.0 |
| best of 50 samples (oracle)                            | 6374 |       10.8 |           7.6 | [+7.2, +8.1]     |         53.0 |        39.6 |         437.7 |        -78.4 |
| true names in pool (oracle)                            | 6374 |       19.1 |          16.0 | [+15.3, +16.6]   |         69.6 |        56.2 |           0.1 |       -516.0 |

## test, known (L1) (4,271 papers)

| method                                                 |    n |   recall % |   recall gain | recall gain CI   |   true / 100 |   true gain |   false / 100 |   false gain |
|:-------------------------------------------------------|-----:|-----------:|--------------:|:-----------------|-------------:|------------:|--------------:|-------------:|
| default answer                                         | 4271 |        1.5 |         nan   | nan              |         11.3 |       nan   |         528.5 |        nan   |
| most frequent list (50 samples)                        | 4271 |        2.5 |           1.0 | [+0.7, +1.3]     |         11.5 |         0.2 |         508.0 |        -20.5 |
| count >= 7 of 50 (tuned)                               | 4271 |        3.4 |           1.9 | [+1.6, +2.2]     |         17.4 |         6.1 |         110.7 |       -417.8 |
| count + reverse, p >= 0.1 (top 1 always) (tuned)       | 4271 |        4.1 |           2.6 | [+2.3, +2.9]     |         16.5 |         5.2 |         116.6 |       -411.9 |
| count + reverse, expected-score rule (n x 0.75, tuned) | 4271 |        4.4 |           2.9 | [+2.6, +3.2]     |         23.9 |        12.6 |         413.6 |       -115.0 |
| thinking mode (CoT), 1 answer                          | 4271 |        3.8 |           2.3 | [+1.9, +2.7]     |         16.5 |         5.2 |         344.8 |       -183.8 |
| best of 50 samples (oracle)                            | 4271 |       11.7 |          10.2 | [+9.6, +10.8]    |         62.8 |        51.5 |         435.4 |        -93.1 |
| true names in pool (oracle)                            | 4271 |       22.0 |          20.5 | [+19.6, +21.4]   |         83.6 |        72.3 |           0.2 |       -528.4 |

## test, known (L1) and pass both catch checks (2,108 papers)

| method                                                 |    n |   recall % |   recall gain | recall gain CI   |   true / 100 |   true gain |   false / 100 |   false gain |
|:-------------------------------------------------------|-----:|-----------:|--------------:|:-----------------|-------------:|------------:|--------------:|-------------:|
| default answer                                         | 2108 |        2.2 |         nan   | nan              |         16.2 |       nan   |         525.7 |        nan   |
| most frequent list (50 samples)                        | 2108 |        4.2 |           2.0 | [+1.4, +2.6]     |         18.4 |         2.2 |         500.8 |        -24.9 |
| count >= 7 of 50 (tuned)                               | 2108 |        5.5 |           3.3 | [+2.8, +3.8]     |         27.6 |        11.4 |         125.9 |       -399.9 |
| count + reverse, p >= 0.1 (top 1 always) (tuned)       | 2108 |        6.3 |           4.1 | [+3.5, +4.8]     |         25.8 |         9.6 |         120.4 |       -405.4 |
| count + reverse, expected-score rule (n x 0.75, tuned) | 2108 |        6.8 |           4.6 | [+4.1, +5.2]     |         35.2 |        19.1 |         382.9 |       -142.8 |
| thinking mode (CoT), 1 answer                          | 2108 |        6.1 |           3.9 | [+3.2, +4.6]     |         25.8 |         9.6 |         353.5 |       -172.2 |
| best of 50 samples (oracle)                            | 2108 |       16.4 |          14.2 | [+13.2, +15.2]   |         83.6 |        67.5 |         405.4 |       -120.4 |
| true names in pool (oracle)                            | 2108 |       29.0 |          26.8 | [+25.4, +28.1]   |        112.1 |        96.0 |           0.2 |       -525.5 |

## test, hard-known (1,088 papers)

| method                                                 |    n |   recall % |   recall gain | recall gain CI   |   true / 100 |   true gain |   false / 100 |   false gain |
|:-------------------------------------------------------|-----:|-----------:|--------------:|:-----------------|-------------:|------------:|--------------:|-------------:|
| default answer                                         | 1088 |        2.8 |         nan   | nan              |         15.2 |       nan   |         416.9 |        nan   |
| most frequent list (50 samples)                        | 1088 |        6.0 |           3.2 | [+2.2, +4.3]     |         20.6 |         5.4 |         412.5 |         -4.4 |
| count >= 7 of 50 (tuned)                               | 1088 |        7.5 |           4.8 | [+3.9, +5.7]     |         30.4 |        15.3 |          99.4 |       -317.6 |
| count + reverse, p >= 0.1 (top 1 always) (tuned)       | 1088 |        9.0 |           6.3 | [+5.2, +7.4]     |         28.4 |        13.2 |         110.8 |       -306.1 |
| count + reverse, expected-score rule (n x 0.75, tuned) | 1088 |        9.1 |           6.3 | [+5.4, +7.3]     |         35.9 |        20.8 |         312.5 |       -104.4 |
| thinking mode (CoT), 1 answer                          | 1088 |        9.1 |           6.3 | [+5.1, +7.6]     |         30.0 |        14.8 |         233.3 |       -183.6 |
| best of 50 samples (oracle)                            | 1088 |       21.4 |          18.6 | [+17.1, +20.2]   |         81.6 |        66.5 |         331.0 |        -85.9 |
| true names in pool (oracle)                            | 1088 |       34.7 |          31.9 | [+29.7, +33.9]   |         96.4 |        81.2 |           0.4 |       -416.5 |

## test, hard-known and pass both catch checks (739 papers)

| method                                                 |   n |   recall % |   recall gain | recall gain CI   |   true / 100 |   true gain |   false / 100 |   false gain |
|:-------------------------------------------------------|----:|-----------:|--------------:|:-----------------|-------------:|------------:|--------------:|-------------:|
| default answer                                         | 739 |        3.2 |         nan   | nan              |         17.7 |       nan   |         402.7 |        nan   |
| most frequent list (50 samples)                        | 739 |        7.8 |           4.6 | [+3.2, +6.1]     |         25.8 |         8.1 |         387.0 |        -15.7 |
| count >= 7 of 50 (tuned)                               | 739 |        9.5 |           6.3 | [+5.1, +7.5]     |         37.9 |        20.2 |         113.1 |       -289.6 |
| count + reverse, p >= 0.1 (top 1 always) (tuned)       | 739 |       10.8 |           7.5 | [+6.2, +9.0]     |         34.4 |        16.6 |         114.1 |       -288.6 |
| count + reverse, expected-score rule (n x 0.75, tuned) | 739 |       11.2 |           7.9 | [+6.7, +9.2]     |         42.6 |        24.9 |         284.4 |       -118.3 |
| thinking mode (CoT), 1 answer                          | 739 |       11.5 |           8.2 | [+6.6, +10.0]    |         37.6 |        19.9 |         224.8 |       -177.9 |
| best of 50 samples (oracle)                            | 739 |       25.2 |          21.9 | [+19.9, +24.0]   |         92.7 |        75.0 |         303.1 |        -99.6 |
| true names in pool (oracle)                            | 739 |       39.0 |          35.8 | [+33.2, +38.5]   |        110.1 |        92.4 |           0.5 |       -402.2 |

## Untuned methods on all papers

| papers           | method                          |    n |   recall % |   recall gain | recall gain CI   |   true / 100 |   true gain |   false / 100 |   false gain |
|:-----------------|:--------------------------------|-----:|-----------:|--------------:|:-----------------|-------------:|------------:|--------------:|-------------:|
| all 9,108 papers | default answer                  | 9108 |        3.1 |         nan   | nan              |         13.3 |       nan   |         514.3 |        nan   |
| all 9,108 papers | most frequent list (50 samples) | 9108 |        3.6 |           0.5 | [+0.3, +0.7]     |         12.7 |        -0.6 |         491.7 |        -22.5 |
| all 9,108 papers | thinking mode (CoT), 1 answer   | 9108 |        4.1 |           1.0 | [+0.7, +1.2]     |         15.1 |         1.8 |         329.5 |       -184.8 |
| all 9,108 papers | best of 50 samples (oracle)     | 9108 |       10.6 |           7.5 | [+7.2, +7.9]     |         52.6 |        39.3 |         437.5 |        -76.8 |
| all 9,108 papers | true names in pool (oracle)     | 9108 |       19.0 |          15.9 | [+15.3, +16.4]   |         69.0 |        55.7 |           0.1 |       -514.2 |
| all, known (L1)  | default answer                  | 6179 |        1.5 |         nan   | nan              |         11.4 |       nan   |         525.3 |        nan   |
| all, known (L1)  | most frequent list (50 samples) | 6179 |        2.5 |           1.0 | [+0.7, +1.3]     |         11.6 |         0.2 |         505.2 |        -20.1 |
| all, known (L1)  | thinking mode (CoT), 1 answer   | 6179 |        3.7 |           2.2 | [+1.9, +2.5]     |         16.4 |         5.0 |         349.1 |       -176.2 |
| all, known (L1)  | best of 50 samples (oracle)     | 6179 |       11.6 |          10.0 | [+9.5, +10.5]    |         62.1 |        50.7 |         435.3 |        -90.0 |
| all, known (L1)  | true names in pool (oracle)     | 6179 |       21.9 |          20.4 | [+19.6, +21.1]   |         82.9 |        71.5 |           0.1 |       -525.1 |

## By citation band (test)

| papers                        | method                                                 |    n |   recall % |   recall gain | recall gain CI   |
|:------------------------------|:-------------------------------------------------------|-----:|-----------:|--------------:|:-----------------|
| test, cold (0-32)             | default answer                                         | 2795 |        0.4 |         nan   | nan              |
| test, cold (0-32)             | most frequent list (50 samples)                        | 2795 |        0.3 |          -0.0 | [-0.2, +0.1]     |
| test, cold (0-32)             | count >= 7 of 50 (tuned)                               | 2795 |        0.6 |           0.3 | [+0.1, +0.4]     |
| test, cold (0-32)             | count + reverse, p >= 0.1 (top 1 always) (tuned)       | 2795 |        0.9 |           0.5 | [+0.3, +0.7]     |
| test, cold (0-32)             | count + reverse, expected-score rule (n x 0.75, tuned) | 2795 |        0.9 |           0.6 | [+0.4, +0.7]     |
| test, mid (33-512)            | default answer                                         | 2240 |        1.9 |         nan   | nan              |
| test, mid (33-512)            | most frequent list (50 samples)                        | 2240 |        2.1 |           0.2 | [-0.2, +0.6]     |
| test, mid (33-512)            | count >= 7 of 50 (tuned)                               | 2240 |        2.8 |           0.9 | [+0.5, +1.2]     |
| test, mid (33-512)            | count + reverse, p >= 0.1 (top 1 always) (tuned)       | 2240 |        3.3 |           1.4 | [+1.0, +1.8]     |
| test, mid (33-512)            | count + reverse, expected-score rule (n x 0.75, tuned) | 2240 |        3.8 |           1.8 | [+1.5, +2.2]     |
| test, hot (513+)              | default answer                                         | 1339 |       10.9 |         nan   | nan              |
| test, hot (513+)              | most frequent list (50 samples)                        | 1339 |       13.0 |           2.1 | [+1.2, +3.0]     |
| test, hot (513+)              | count >= 7 of 50 (tuned)                               | 1339 |       13.8 |           2.9 | [+2.0, +3.8]     |
| test, hot (513+)              | count + reverse, p >= 0.1 (top 1 always) (tuned)       | 1339 |       15.1 |           4.2 | [+3.3, +5.1]     |
| test, hot (513+)              | count + reverse, expected-score rule (n x 0.75, tuned) | 1339 |       15.7 |           4.8 | [+3.9, +5.7]     |
| test known (L1), cold (0-32)  | default answer                                         | 1486 |        0.4 |         nan   | nan              |
| test known (L1), cold (0-32)  | most frequent list (50 samples)                        | 1486 |        0.4 |           0.0 | [-0.2, +0.3]     |
| test known (L1), cold (0-32)  | count >= 7 of 50 (tuned)                               | 1486 |        0.8 |           0.4 | [+0.2, +0.6]     |
| test known (L1), cold (0-32)  | count + reverse, p >= 0.1 (top 1 always) (tuned)       | 1486 |        1.3 |           0.9 | [+0.6, +1.2]     |
| test known (L1), cold (0-32)  | count + reverse, expected-score rule (n x 0.75, tuned) | 1486 |        1.2 |           0.8 | [+0.6, +1.1]     |
| test known (L1), mid (33-512) | default answer                                         | 1662 |        1.3 |         nan   | nan              |
| test known (L1), mid (33-512) | most frequent list (50 samples)                        | 1662 |        1.8 |           0.6 | [+0.1, +1.0]     |
| test known (L1), mid (33-512) | count >= 7 of 50 (tuned)                               | 1662 |        2.6 |           1.4 | [+1.0, +1.8]     |
| test known (L1), mid (33-512) | count + reverse, p >= 0.1 (top 1 always) (tuned)       | 1662 |        3.1 |           1.9 | [+1.4, +2.3]     |
| test known (L1), mid (33-512) | count + reverse, expected-score rule (n x 0.75, tuned) | 1662 |        3.7 |           2.5 | [+2.0, +2.9]     |
| test known (L1), hot (513+)   | default answer                                         | 1123 |        3.3 |         nan   | nan              |
| test known (L1), hot (513+)   | most frequent list (50 samples)                        | 1123 |        6.3 |           2.9 | [+2.0, +4.0]     |
| test known (L1), hot (513+)   | count >= 7 of 50 (tuned)                               | 1123 |        7.9 |           4.6 | [+3.8, +5.4]     |
| test known (L1), hot (513+)   | count + reverse, p >= 0.1 (top 1 always) (tuned)       | 1123 |        9.3 |           5.9 | [+5.0, +6.9]     |
| test known (L1), hot (513+)   | count + reverse, expected-score rule (n x 0.75, tuned) | 1123 |        9.7 |           6.3 | [+5.5, +7.2]     |

## For reference: the numbers on Hana's slides (her split and labels, not these papers)

| method | papers | recall before -> after | gain |
|---|---|---|---|
| gen-select, pick from top 20 lists | test, all | 2.0 -> 3.3 | +1.3 |
| gen-select, pick from top 20 lists | test, known | 1.5 -> 4.1 | +2.6 |
| BiPO, names as written, layer 24 | tune, all | 2.9 -> 3.7 | +0.8 |
| BiPO, names as written, layer 24 | tune, known (566) | 1.6 -> 4.5 | +2.9 |
| CAA, averaged vector | test, all | 2.1 -> 2.2 | +0.1 |
| CAA, averaged vector | test, known | 1.7 -> 1.9 | +0.2 |
| most probable sampled list, T 0.7 | 9,078 papers | 2.8 -> 4.1 | +1.3 |
