# Session 5: agreement across the five question formats (no new generation)

9,105 papers; recall = 1 - HR2 (%); k chosen on the 2,731 tune papers, reported on the 6,374 test papers; gains are paired against bib3's greedy answer (95% bootstrap).

Share of names that are true authors, by the number of formats naming them (test):

|   vote |   true share |     names |
|-------:|-------------:|----------:|
|      1 |        0.015 | 78561.000 |
|      2 |        0.077 |  8257.000 |
|      3 |        0.173 |  1785.000 |
|      4 |        0.474 |   529.000 |
|      5 |        0.642 |   274.000 |

All rules:

| rule         |     k |   tune recall % |   test recall % |   true / 100 |   invented / 100 |
|:-------------|------:|----------------:|----------------:|-------------:|-----------------:|
| vote         |   2.0 |             5.1 |             5.5 |         21.5 |            148.6 |
| vote         |   3.0 |             3.7 |             4.0 |         11.5 |             29.1 |
| vote         |   4.0 |             2.3 |             2.6 |          6.7 |              5.9 |
| vote         |   5.0 |             1.2 |             1.3 |          2.8 |              1.5 |
| bib3+        |   2.0 |             5.4 |             5.7 |         28.6 |            415.4 |
| bib3+        |   3.0 |             5.5 |             6.0 |         24.9 |            330.8 |
| bib3+        |   4.0 |             5.4 |             5.8 |         22.9 |            316.5 |
| bib3+        |   5.0 |             5.4 |             5.6 |         22.3 |            315.4 |
| bib3&        |   2.0 |             4.4 |             4.7 |         15.3 |             48.6 |
| bib3&        |   3.0 |             3.0 |             3.2 |          8.9 |             13.7 |
| bib3&        |   4.0 |             2.1 |             2.4 |          6.1 |              4.8 |
| bib3&        |   5.0 |             1.2 |             1.3 |          2.8 |              1.5 |
| chat0 greedy | nan   |             3.0 |             3.1 |         13.4 |            516.1 |
| bib3 greedy  | nan   |             5.3 |             5.6 |         22.4 |            435.6 |

Tuned rules against bib3's greedy answer, by group (test):

- vote (k = 2): all: -0.1 [-0.4, +0.3]; known (L1): -0.9 [-1.3, -0.5]; hard-known: -1.8 [-3.1, -0.5]; cold (0-32): -0.0 [-0.2, +0.1]; mid (33-512): -0.2 [-0.8, +0.3]; hot (513+): +0.2 [-1.0, +1.5]
- bib3+ (k = 3): all: +0.4 [+0.2, +0.5]; known (L1): +0.2 [+0.1, +0.3]; hard-known: +0.3 [-0.2, +0.7]; cold (0-32): +0.1 [+0.0, +0.1]; mid (33-512): +0.3 [+0.2, +0.5]; hot (513+): +1.1 [+0.6, +1.5]
- bib3& (k = 2): all: -0.9 [-1.2, -0.7]; known (L1): -1.4 [-1.7, -1.1]; hard-known: -2.4 [-3.4, -1.5]; cold (0-32): -0.3 [-0.4, -0.1]; mid (33-512): -0.9 [-1.3, -0.6]; hot (513+): -2.4 [-3.2, -1.5]

Against count + authors-to-title over 50 chat samples (p >= 0.1, top 1 always; test):

- vote (k = 2) minus the selector: all: +0.8 [+0.5, +1.2]; known (L1): +1.1 [+0.7, +1.6]; hard-known: +3.0 [+1.7, +4.3]; cold (0-32): -0.2 [-0.4, -0.0]; mid (33-512): +0.4 [-0.1, +0.9]; hot (513+): +3.9 [+2.6, +5.1]
- bib3+ (k = 3) minus the selector: all: +1.3 [+0.9, +1.7]; known (L1): +2.2 [+1.6, +2.7]; hard-known: +5.1 [+3.5, +6.7]; cold (0-32): -0.1 [-0.4, +0.1]; mid (33-512): +0.9 [+0.3, +1.6]; hot (513+): +4.7 [+3.2, +6.2]
- bib3& (k = 2) minus the selector: all: -0.0 [-0.4, +0.4]; known (L1): +0.6 [+0.1, +1.1]; hard-known: +2.4 [+0.9, +4.1]; cold (0-32): -0.4 [-0.7, -0.2]; mid (33-512): -0.3 [-0.9, +0.3]; hot (513+): +1.3 [-0.3, +2.8]
- the selector itself: recall 4.7%, true / 100 16.1, invented / 100 112.6
