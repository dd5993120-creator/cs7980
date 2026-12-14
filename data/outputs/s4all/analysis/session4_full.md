# Session 4 on every paper: one greedy answer in other formats (recall = 1 - HR2)

Each format's greedy answer, against the paper's prompt (the default answer) on the same papers;
95% bootstrap intervals (2000 resamples). The sampling methods (50 samples, rules tuned on the
tune split) are tools/team_metric.py's, for comparison; they are defined on test papers only.

Share of greedy answers holding a <NAME> placeholder: BibTeX, 3 examples (bib3) 0.0%; listing, 3 examples (list3) 0.0%; chat, 3 examples (chat3) 0.0%; BibTeX, no example (bib0) 53.9%.

## test, all (6,374 papers)

| method                                                 |    n |   recall % |   recall gain | recall gain CI   |   true / 100 |   true gain | true gain CI   |   false / 100 |   false gain |
|:-------------------------------------------------------|-----:|-----------:|--------------:|:-----------------|-------------:|------------:|:---------------|--------------:|-------------:|
| default answer                                         | 6374 |        3.1 |         nan   | nan              |         13.4 |       nan   | nan            |         516.1 |        nan   |
| default answer, BibTeX, 3 examples (bib3)              | 6374 |        5.6 |           2.5 | [+2.0, +2.9]     |         22.4 |         9.0 | [+7.2, +10.9]  |         435.6 |        -80.6 |
| default answer, listing, 3 examples (list3)            | 6374 |        4.2 |           1.1 | [+0.8, +1.4]     |         13.8 |         0.4 | [-0.7, +1.6]   |         322.3 |       -193.9 |
| default answer, chat, 3 examples (chat3)               | 6374 |        3.5 |           0.3 | [+0.1, +0.6]     |         14.6 |         1.2 | [+0.1, +2.4]   |         490.3 |        -25.9 |
| default answer, BibTeX, no example (bib0)              | 6374 |        4.9 |           1.8 | [+1.3, +2.2]     |         18.3 |         5.0 | [+3.1, +6.8]   |        1212.3 |        696.1 |
| count >= 7 of 50 (tuned)                               | 6374 |        4.2 |           1.0 | [+0.8, +1.2]     |         17.2 |         3.9 | [+2.8, +4.8]   |         101.2 |       -414.9 |
| count + reverse, p >= 0.1 (top 1 always) (tuned)       | 6374 |        4.7 |           1.6 | [+1.3, +1.8]     |         16.1 |         2.7 | [+1.7, +3.7]   |         112.6 |       -403.6 |
| count + reverse, expected-score rule (n x 0.75, tuned) | 6374 |        5.0 |           1.9 | [+1.6, +2.1]     |         21.6 |         8.3 | [+7.2, +9.4]   |         423.3 |        -92.8 |
| thinking mode (CoT), 1 answer                          | 6374 |        4.2 |           1.1 | [+0.8, +1.4]     |         15.4 |         2.1 | [+0.9, +3.2]   |         331.1 |       -185.0 |

## test, known (L1) (4,271 papers)

| method                                                 |    n |   recall % |   recall gain | recall gain CI   |   true / 100 |   true gain | true gain CI   |   false / 100 |   false gain |
|:-------------------------------------------------------|-----:|-----------:|--------------:|:-----------------|-------------:|------------:|:---------------|--------------:|-------------:|
| default answer                                         | 4271 |        1.5 |         nan   | nan              |         11.3 |       nan   | nan            |         528.5 |        nan   |
| default answer, BibTeX, 3 examples (bib3)              | 4271 |        6.1 |           4.6 | [+4.0, +5.1]     |         27.4 |        16.1 | [+13.7, +18.7] |         433.1 |        -95.5 |
| default answer, listing, 3 examples (list3)            | 4271 |        3.7 |           2.2 | [+1.8, +2.6]     |         14.4 |         3.1 | [+1.6, +4.5]   |         320.3 |       -208.2 |
| default answer, chat, 3 examples (chat3)               | 4271 |        2.7 |           1.2 | [+0.8, +1.5]     |         15.1 |         3.8 | [+2.4, +5.3]   |         505.2 |        -23.3 |
| default answer, BibTeX, no example (bib0)              | 4271 |        5.0 |           3.5 | [+2.9, +4.0]     |         22.0 |        10.7 | [+8.3, +13.3]  |        1169.4 |        640.9 |
| count >= 7 of 50 (tuned)                               | 4271 |        3.4 |           1.9 | [+1.6, +2.2]     |         17.4 |         6.1 | [+4.8, +7.4]   |         110.7 |       -417.8 |
| count + reverse, p >= 0.1 (top 1 always) (tuned)       | 4271 |        4.1 |           2.6 | [+2.3, +2.9]     |         16.5 |         5.2 | [+4.1, +6.3]   |         116.6 |       -411.9 |
| count + reverse, expected-score rule (n x 0.75, tuned) | 4271 |        4.4 |           2.9 | [+2.6, +3.2]     |         23.9 |        12.6 | [+11.3, +14.0] |         413.6 |       -115.0 |
| thinking mode (CoT), 1 answer                          | 4271 |        3.8 |           2.3 | [+1.9, +2.7]     |         16.5 |         5.2 | [+3.7, +6.6]   |         344.8 |       -183.8 |

## test, hard-known (1,088 papers)

| method                                                 |    n |   recall % |   recall gain | recall gain CI   |   true / 100 |   true gain | true gain CI   |   false / 100 |   false gain |
|:-------------------------------------------------------|-----:|-----------:|--------------:|:-----------------|-------------:|------------:|:---------------|--------------:|-------------:|
| default answer                                         | 1088 |        2.8 |         nan   | nan              |         15.2 |       nan   | nan            |         416.9 |        nan   |
| default answer, BibTeX, 3 examples (bib3)              | 1088 |       13.9 |          11.1 | [+9.4, +12.8]    |         46.9 |        31.7 | [+26.2, +37.8] |         318.7 |        -98.3 |
| default answer, listing, 3 examples (list3)            | 1088 |        8.9 |           6.1 | [+4.8, +7.5]     |         25.9 |        10.8 | [+6.9, +14.8]  |         261.6 |       -155.3 |
| default answer, chat, 3 examples (chat3)               | 1088 |        6.0 |           3.2 | [+2.3, +4.3]     |         25.5 |        10.3 | [+6.8, +14.0]  |         407.4 |         -9.5 |
| default answer, BibTeX, no example (bib0)              | 1088 |       11.8 |           9.0 | [+7.4, +10.7]    |         38.9 |        23.7 | [+18.4, +29.4] |         840.6 |        423.7 |
| count >= 7 of 50 (tuned)                               | 1088 |        7.5 |           4.8 | [+3.9, +5.7]     |         30.4 |        15.3 | [+11.9, +18.8] |          99.4 |       -317.6 |
| count + reverse, p >= 0.1 (top 1 always) (tuned)       | 1088 |        9.0 |           6.3 | [+5.2, +7.3]     |         28.4 |        13.2 | [+10.2, +16.2] |         110.8 |       -306.1 |
| count + reverse, expected-score rule (n x 0.75, tuned) | 1088 |        9.1 |           6.3 | [+5.4, +7.3]     |         35.9 |        20.8 | [+17.6, +24.0] |         312.5 |       -104.4 |
| thinking mode (CoT), 1 answer                          | 1088 |        9.1 |           6.3 | [+5.0, +7.6]     |         30.0 |        14.8 | [+11.0, +18.8] |         233.3 |       -183.6 |

## test, cold (0-32) (2,795 papers)

| method                                                 |    n |   recall % |   recall gain | recall gain CI   |   true / 100 |   true gain | true gain CI   |   false / 100 |   false gain |
|:-------------------------------------------------------|-----:|-----------:|--------------:|:-----------------|-------------:|------------:|:---------------|--------------:|-------------:|
| default answer                                         | 2795 |        0.4 |         nan   | nan              |          3.0 |       nan   | nan            |         514.2 |        nan   |
| default answer, BibTeX, 3 examples (bib3)              | 2795 |        0.7 |           0.3 | [+0.1, +0.5]     |          4.3 |         1.3 | [+0.1, +2.5]   |         480.3 |        -34.0 |
| default answer, listing, 3 examples (list3)            | 2795 |        0.5 |           0.1 | [-0.1, +0.3]     |          2.6 |        -0.4 | [-1.1, +0.4]   |         330.8 |       -183.4 |
| default answer, chat, 3 examples (chat3)               | 2795 |        0.5 |           0.1 | [-0.1, +0.2]     |          2.8 |        -0.3 | [-1.0, +0.6]   |         479.3 |        -34.9 |
| default answer, BibTeX, no example (bib0)              | 2795 |        0.4 |           0.0 | [-0.2, +0.2]     |          1.8 |        -1.2 | [-2.2, -0.0]   |        1366.6 |        852.4 |
| count >= 7 of 50 (tuned)                               | 2795 |        0.6 |           0.3 | [+0.1, +0.4]     |          4.1 |         1.1 | [+0.3, +2.0]   |          85.0 |       -429.2 |
| count + reverse, p >= 0.1 (top 1 always) (tuned)       | 2795 |        0.9 |           0.5 | [+0.3, +0.7]     |          3.4 |         0.4 | [-0.4, +1.1]   |         109.8 |       -404.4 |
| count + reverse, expected-score rule (n x 0.75, tuned) | 2795 |        0.9 |           0.6 | [+0.4, +0.7]     |          6.3 |         3.3 | [+2.4, +4.3]   |         462.8 |        -51.4 |
| thinking mode (CoT), 1 answer                          | 2795 |        0.5 |           0.1 | [-0.0, +0.3]     |          2.6 |        -0.4 | [-1.1, +0.4]   |         325.2 |       -189.0 |

## test, mid (33-512) (2,240 papers)

| method                                                 |    n |   recall % |   recall gain | recall gain CI   |   true / 100 |   true gain | true gain CI   |   false / 100 |   false gain |
|:-------------------------------------------------------|-----:|-----------:|--------------:|:-----------------|-------------:|------------:|:---------------|--------------:|-------------:|
| default answer                                         | 2240 |        1.9 |         nan   | nan              |         10.3 |       nan   | nan            |         547.2 |        nan   |
| default answer, BibTeX, 3 examples (bib3)              | 2240 |        3.9 |           2.0 | [+1.4, +2.6]     |         17.0 |         6.7 | [+4.0, +9.4]   |         457.0 |        -90.2 |
| default answer, listing, 3 examples (list3)            | 2240 |        2.5 |           0.6 | [+0.2, +1.1]     |          9.6 |        -0.6 | [-2.1, +0.8]   |         360.0 |       -187.2 |
| default answer, chat, 3 examples (chat3)               | 2240 |        2.1 |           0.2 | [-0.2, +0.6]     |         11.5 |         1.2 | [-0.4, +3.1]   |         522.3 |        -24.9 |
| default answer, BibTeX, no example (bib0)              | 2240 |        3.0 |           1.1 | [+0.5, +1.6]     |         10.9 |         0.7 | [-1.8, +3.0]   |        1288.9 |        741.7 |
| count >= 7 of 50 (tuned)                               | 2240 |        2.8 |           0.9 | [+0.5, +1.2]     |         13.0 |         2.7 | [+0.8, +4.6]   |         113.4 |       -433.8 |
| count + reverse, p >= 0.1 (top 1 always) (tuned)       | 2240 |        3.3 |           1.4 | [+1.0, +1.8]     |         12.0 |         1.7 | [-0.2, +3.5]   |         116.8 |       -430.4 |
| count + reverse, expected-score rule (n x 0.75, tuned) | 2240 |        3.8 |           1.8 | [+1.5, +2.2]     |         18.8 |         8.5 | [+6.4, +10.4]  |         443.9 |       -103.3 |
| thinking mode (CoT), 1 answer                          | 2240 |        3.1 |           1.1 | [+0.7, +1.6]     |         13.1 |         2.8 | [+1.0, +4.6]   |         340.3 |       -206.9 |

## test, hot (513+) (1,339 papers)

| method                                                 |    n |   recall % |   recall gain | recall gain CI   |   true / 100 |   true gain | true gain CI   |   false / 100 |   false gain |
|:-------------------------------------------------------|-----:|-----------:|--------------:|:-----------------|-------------:|------------:|:---------------|--------------:|-------------:|
| default answer                                         | 1339 |       10.9 |         nan   | nan              |         40.1 |       nan   | nan            |         468.2 |        nan   |
| default answer, BibTeX, 3 examples (bib3)              | 1339 |       18.7 |           7.8 | [+6.1, +9.6]     |         69.3 |        29.2 | [+22.6, +36.2] |         306.4 |       -161.8 |
| default answer, listing, 3 examples (list3)            | 1339 |       14.8 |           3.9 | [+2.4, +5.2]     |         43.9 |         3.8 | [-0.4, +8.2]   |         241.3 |       -226.9 |
| default answer, chat, 3 examples (chat3)               | 1339 |       12.0 |           1.1 | [+0.1, +2.2]     |         44.4 |         4.3 | [+0.1, +8.2]   |         459.7 |         -8.5 |
| default answer, BibTeX, no example (bib0)              | 1339 |       17.5 |           6.6 | [+4.9, +8.3]     |         65.2 |        25.1 | [+18.0, +32.2] |         761.9 |        293.7 |
| count >= 7 of 50 (tuned)                               | 1339 |       13.8 |           2.9 | [+2.0, +3.7]     |         51.6 |        11.5 | [+8.6, +14.6]  |         114.6 |       -353.6 |
| count + reverse, p >= 0.1 (top 1 always) (tuned)       | 1339 |       15.1 |           4.2 | [+3.2, +5.2]     |         49.4 |         9.3 | [+6.6, +12.3]  |         111.1 |       -357.1 |
| count + reverse, expected-score rule (n x 0.75, tuned) | 1339 |       15.7 |           4.8 | [+3.9, +5.7]     |         58.5 |        18.4 | [+15.2, +21.6] |         306.4 |       -161.8 |
| thinking mode (CoT), 1 answer                          | 1339 |       14.0 |           3.1 | [+1.9, +4.3]     |         46.0 |         5.9 | [+1.8, +10.1]  |         328.2 |       -140.0 |

## all 9,105 papers (9,105 papers)

| method                                      |    n |   recall % |   recall gain | recall gain CI   |   true / 100 |   true gain | true gain CI   |   false / 100 |   false gain |
|:--------------------------------------------|-----:|-----------:|--------------:|:-----------------|-------------:|------------:|:---------------|--------------:|-------------:|
| default answer                              | 9105 |        3.1 |         nan   | nan              |         13.3 |       nan   | nan            |         514.4 |        nan   |
| default answer, BibTeX, 3 examples (bib3)   | 9105 |        5.5 |           2.4 | [+2.1, +2.8]     |         22.2 |         9.0 | [+7.5, +10.4]  |         433.1 |        -81.3 |
| default answer, listing, 3 examples (list3) | 9105 |        4.2 |           1.1 | [+0.8, +1.4]     |         13.9 |         0.6 | [-0.4, +1.6]   |         322.2 |       -192.2 |
| default answer, chat, 3 examples (chat3)    | 9105 |        3.4 |           0.3 | [+0.1, +0.6]     |         14.3 |         1.1 | [+0.2, +2.0]   |         486.2 |        -28.1 |
| default answer, BibTeX, no example (bib0)   | 9105 |        4.8 |           1.7 | [+1.4, +2.0]     |         18.0 |         4.8 | [+3.3, +6.3]   |        1212.9 |        698.6 |
| thinking mode (CoT), 1 answer               | 9105 |        4.1 |           1.0 | [+0.7, +1.2]     |         15.1 |         1.8 | [+0.9, +2.8]   |         329.5 |       -184.9 |

## all, known (L1) (6,177 papers)

| method                                      |    n |   recall % |   recall gain | recall gain CI   |   true / 100 |   true gain | true gain CI   |   false / 100 |   false gain |
|:--------------------------------------------|-----:|-----------:|--------------:|:-----------------|-------------:|------------:|:---------------|--------------:|-------------:|
| default answer                              | 6177 |        1.5 |         nan   | nan              |         11.4 |       nan   | nan            |         525.4 |        nan   |
| default answer, BibTeX, 3 examples (bib3)   | 6177 |        6.0 |           4.5 | [+4.0, +4.9]     |         27.1 |        15.7 | [+13.8, +17.7] |         426.9 |        -98.4 |
| default answer, listing, 3 examples (list3) | 6177 |        3.7 |           2.2 | [+1.8, +2.5]     |         14.5 |         3.1 | [+1.8, +4.4]   |         320.6 |       -204.7 |
| default answer, chat, 3 examples (chat3)    | 6177 |        2.7 |           1.2 | [+0.9, +1.4]     |         14.9 |         3.5 | [+2.3, +4.6]   |         500.8 |        -24.5 |
| default answer, BibTeX, no example (bib0)   | 6177 |        4.8 |           3.3 | [+2.9, +3.8]     |         21.4 |        10.0 | [+8.0, +12.0]  |        1173.6 |        648.3 |
| thinking mode (CoT), 1 answer               | 6177 |        3.7 |           2.2 | [+1.9, +2.5]     |         16.4 |         5.0 | [+3.7, +6.3]   |         349.2 |       -176.2 |
