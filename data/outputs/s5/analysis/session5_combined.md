# Session 5: free signals for the first-name choice, and one combined method (no new generation)

9,105 papers with all five formats' greedy answers; 2,731 tune and 6,374 test. Chat samples per paper: [(50, 9105)].

The top three first-name candidates of the test papers (part B's pool, 50 first-author samples):

| is_true          |   candidates |   named by >= 1 format |   named by >= 3 formats |   in >= 1 chat sample |   among the chat top ten (has a probe score) |
|:-----------------|-------------:|-----------------------:|------------------------:|----------------------:|---------------------------------------------:|
| false candidates |    18040.000 |                  0.166 |                   0.022 |                 0.202 |                                        0.090 |
| true candidates  |     1018.000 |                  0.734 |                   0.345 |                 0.753 |                                        0.563 |

Ranking the top three (test papers with a true author among them: 890 of 6,374, 14.0%). Top-1 true: among those papers, the share whose highest-scored candidate is true (ties go to the more sampled name).

| score                                              |   within-paper AUC |   top-1 true |
|:---------------------------------------------------|-------------------:|-------------:|
| count                                              |              0.732 |        0.654 |
| authors to title                                   |              0.676 |        0.620 |
| format votes                                       |              0.751 |        0.719 |
| chat count                                         |              0.748 |        0.720 |
| probe (chat prompt, depth 48)                      |              0.700 |        0.713 |
| selector: count + rev (part B)                     |              0.760 |        0.689 |
| selector: + votes                                  |              0.798 |        0.733 |
| selector: + votes + chat count                     |              0.815 |        0.746 |
| selector: + votes + chat count + probe (white-box) |              0.821 |        0.757 |

Test papers, recall = 1 - HR2 (%), by group:

| method                                                                                 |   all (n = 6,374) |   known (L1) (n = 4,271) |   hard-known (n = 1,088) |   cold (0-32) (n = 2,795) |   mid (33-512) (n = 2,240) |   hot (513+) (n = 1,339) |   true / 100 |   invented / 100 |
|:---------------------------------------------------------------------------------------|------------------:|-------------------------:|-------------------------:|--------------------------:|---------------------------:|-------------------------:|-------------:|-----------------:|
| bib3 greedy (baseline)                                                                 |               5.6 |                      6.1 |                     13.9 |                       0.7 |                        3.9 |                     18.7 |         22.4 |            435.6 |
| bib3 + agreed names                                                                    |               5.9 |                      6.2 |                     14.1 |                       0.7 |                        4.1 |                     19.8 |         25.0 |            450.9 |
| first author first, count + rev (part B)                                               |               6.2 |                      6.9 |                     16.0 |                       0.7 |                        4.4 |                     20.5 |         24.1 |            431.0 |
| first author first, + votes                                                            |               6.5 |                      7.1 |                     16.5 |                       0.7 |                        4.5 |                     21.9 |         24.5 |            443.1 |
| first author first, + votes + chat count                                               |               6.4 |                      7.0 |                     16.1 |                       0.8 |                        4.5 |                     21.2 |         24.4 |            433.9 |
| first author first, + votes + chat count + probe (white-box)                           |               6.4 |                      7.0 |                     15.9 |                       0.8 |                        4.4 |                     21.6 |         24.7 |            433.3 |
| first author first, count + rev (part B), + agreed names (k tuned)                     |               6.5 |                      7.0 |                     16.1 |                       0.8 |                        4.6 |                     21.5 |         26.9 |            446.8 |
| first author first, + votes, + agreed names (k tuned)                                  |               6.6 |                      7.1 |                     16.4 |                       0.7 |                        4.7 |                     22.3 |         26.8 |            460.3 |
| first author first, + votes + chat count, + agreed names (k tuned)                     |               6.5 |                      7.0 |                     15.9 |                       0.8 |                        4.6 |                     21.6 |         26.6 |            449.0 |
| first author first, + votes + chat count + probe (white-box), + agreed names (k tuned) |               6.7 |                      7.2 |                     16.0 |                       0.8 |                        4.8 |                     22.2 |         27.3 |            461.2 |
| oracle: best of the three continuations, by the answer key (part B's ceiling)          |               9.0 |                     10.4 |                     22.7 |                       1.2 |                        6.9 |                     28.9 |        nan   |            nan   |

Paired gains on the test papers (points, 95% bootstrap):

- bib3 + agreed names minus bib3: all: +0.3 [+0.2, +0.4]; known (L1): +0.2 [+0.0, +0.3]; hard-known: +0.3 [-0.2, +0.7]; cold (0-32): +0.0 [+0.0, +0.1]; mid (33-512): +0.3 [+0.1, +0.4]; hot (513+): +1.0 [+0.6, +1.5]
- first author first, count + rev (part B) minus bib3: all: +0.6 [+0.3, +0.8]; known (L1): +0.8 [+0.5, +1.2]; hard-known: +2.2 [+1.2, +3.3]; cold (0-32): +0.0 [-0.1, +0.1]; mid (33-512): +0.5 [+0.2, +0.9]; hot (513+): +1.8 [+0.8, +2.7]
- first author first, + votes minus bib3: all: +0.9 [+0.6, +1.2]; known (L1): +1.0 [+0.7, +1.3]; hard-known: +2.6 [+1.5, +3.8]; cold (0-32): -0.0 [-0.1, +0.1]; mid (33-512): +0.6 [+0.2, +1.1]; hot (513+): +3.1 [+2.1, +4.2]
- first author first, + votes + chat count minus bib3: all: +0.8 [+0.5, +1.0]; known (L1): +0.9 [+0.6, +1.3]; hard-known: +2.2 [+1.2, +3.4]; cold (0-32): +0.1 [+0.0, +0.2]; mid (33-512): +0.6 [+0.2, +1.0]; hot (513+): +2.5 [+1.5, +3.5]
- first author first, + votes + chat count + probe (white-box) minus bib3: all: +0.8 [+0.6, +1.1]; known (L1): +0.9 [+0.6, +1.2]; hard-known: +2.1 [+1.1, +3.2]; cold (0-32): +0.1 [+0.0, +0.2]; mid (33-512): +0.5 [+0.2, +0.9]; hot (513+): +2.8 [+1.8, +3.8]
- first author first, count + rev (part B), + agreed names (k tuned) minus bib3: all: +0.9 [+0.6, +1.1]; known (L1): +0.9 [+0.6, +1.3]; hard-known: +2.2 [+1.2, +3.3]; cold (0-32): +0.1 [-0.0, +0.2]; mid (33-512): +0.8 [+0.4, +1.1]; hot (513+): +2.8 [+1.8, +3.7]
- first author first, + votes, + agreed names (k tuned) minus bib3: all: +1.0 [+0.8, +1.3]; known (L1): +1.0 [+0.7, +1.4]; hard-known: +2.5 [+1.5, +3.7]; cold (0-32): +0.0 [-0.1, +0.2]; mid (33-512): +0.8 [+0.4, +1.3]; hot (513+): +3.5 [+2.5, +4.6]
- first author first, + votes + chat count, + agreed names (k tuned) minus bib3: all: +0.9 [+0.7, +1.2]; known (L1): +0.9 [+0.6, +1.3]; hard-known: +2.1 [+1.0, +3.3]; cold (0-32): +0.1 [+0.0, +0.2]; mid (33-512): +0.8 [+0.4, +1.1]; hot (513+): +2.9 [+1.9, +3.9]
- first author first, + votes + chat count + probe (white-box), + agreed names (k tuned) minus bib3: all: +1.1 [+0.8, +1.4]; known (L1): +1.1 [+0.7, +1.5]; hard-known: +2.2 [+1.1, +3.5]; cold (0-32): +0.1 [-0.1, +0.2]; mid (33-512): +0.9 [+0.5, +1.4]; hot (513+): +3.5 [+2.4, +4.6]

- first author first, + votes minus part B: +0.3 [+0.1, +0.6]; minus bib3 + agreed names: +0.6 [+0.3, +0.8]
- first author first, + votes + chat count minus part B: +0.2 [-0.0, +0.4]; minus bib3 + agreed names: +0.4 [+0.2, +0.7]
- first author first, + votes + chat count + probe (white-box) minus part B: +0.3 [+0.0, +0.5]; minus bib3 + agreed names: +0.5 [+0.2, +0.7]
- first author first, count + rev (part B), + agreed names (k tuned) minus part B: +0.3 [+0.2, +0.4]; minus bib3 + agreed names: +0.6 [+0.4, +0.8]
- first author first, + votes, + agreed names (k tuned) minus part B: +0.5 [+0.2, +0.7]; minus bib3 + agreed names: +0.7 [+0.5, +1.0]
- first author first, + votes + chat count, + agreed names (k tuned) minus part B: +0.4 [+0.1, +0.6]; minus bib3 + agreed names: +0.6 [+0.4, +0.8]
- first author first, + votes + chat count + probe (white-box), + agreed names (k tuned) minus part B: +0.5 [+0.3, +0.8]; minus bib3 + agreed names: +0.8 [+0.5, +1.0]

The best black-box rule (chosen on tune) and what the probe adds to it (test papers, by group):

- best black-box (+ votes, + agreed names) minus bib3: all: +1.0 [+0.8, +1.3]; known (L1): +1.0 [+0.7, +1.4]; hard-known: +2.5 [+1.5, +3.7]; cold (0-32): +0.0 [-0.1, +0.2]; mid (33-512): +0.8 [+0.4, +1.3]; hot (513+): +3.5 [+2.5, +4.6]
- best black-box minus part B: all: +0.5 [+0.2, +0.7]; known (L1): +0.2 [-0.1, +0.5]; hard-known: +0.4 [-0.6, +1.4]; cold (0-32): +0.0 [-0.1, +0.2]; mid (33-512): +0.3 [-0.1, +0.7]; hot (513+): +1.8 [+0.8, +2.8]
- with the probe minus the best black-box rule: all: +0.1 [-0.1, +0.2]; known (L1): +0.1 [-0.1, +0.3]; hard-known: -0.4 [-1.0, +0.3]; cold (0-32): +0.1 [-0.0, +0.1]; mid (33-512): +0.1 [-0.1, +0.4]; hot (513+): -0.0 [-0.6, +0.5]
- first author first: + probe minus + votes + chat count (no addition): all: +0.1 [-0.0, +0.2]; known (L1): -0.0 [-0.1, +0.1]; hard-known: -0.1 [-0.5, +0.2]; cold (0-32): -0.0 [-0.0, +0.0]; mid (33-512): -0.0 [-0.2, +0.1]; hot (513+): +0.4 [-0.1, +0.8]

Note: bib3 + agreed names appends the agreed names to bib3's own answer; tools/analyze_session5_agree.py rewrites every name in the formats' most frequent spelling, which gives +0.4 instead of +0.3.

Choices tuned on the tune split (mean recall, %):

- bib3 + agreed names: k = 3 (best on tune: theta 1.01, k 3: 5.51; theta 1.01, k 4: 5.41; theta 1.01, k 2: 5.40)
- first author first, count + rev (part B): theta = 0.05 (best on tune: theta 0.05, k None: 5.87; theta 0.1, k None: 5.81; theta 0, k None: 5.80)
- first author first, + votes: theta = 0 (best on tune: theta 0, k None: 6.06; theta 0.05, k None: 6.03; theta 0.1, k None: 5.86)
- first author first, + votes + chat count: theta = 0.05 (best on tune: theta 0.05, k None: 5.95; theta 0, k None: 5.92; theta 0.1, k None: 5.90)
- first author first, + votes + chat count + probe (white-box): theta = 0.05 (best on tune: theta 0.05, k None: 5.99; theta 0, k None: 5.99; theta 0.1, k None: 5.96)
- first author first, count + rev (part B), + agreed names: theta = 0.05, k = 3 (best on tune: theta 0.05, k 3: 6.02; theta 0, k 3: 5.97; theta 0.1, k 3: 5.93)
- first author first, + votes, + agreed names: theta = 0, k = 3 (best on tune: theta 0, k 3: 6.15; theta 0.05, k 3: 6.08; theta 0, k 4: 6.07)
- first author first, + votes + chat count, + agreed names: theta = 0.05, k = 3 (best on tune: theta 0.05, k 3: 6.02; theta 0, k 3: 6.00; theta 0.05, k None: 5.95)
- first author first, + votes + chat count + probe (white-box), + agreed names: theta = 0, k = 3 (best on tune: theta 0, k 3: 6.05; theta 0.05, k 3: 6.04; theta 0.05, k None: 5.99)
- best black-box rule on tune: + votes (theta 0, k 3, tune recall 6.15); with the probe: theta 0, k 3, tune recall 6.05
