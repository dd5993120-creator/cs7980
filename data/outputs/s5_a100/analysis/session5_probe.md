# Session 5, part C: a linear probe on the hidden state, for selection

Probe by depth (hidden_states index; 64 = after the final norm):

| layer   |   tune AUC (out of fold) |   test AUC |   test top-1 |   swap-title AUC (test, subset) |
|:--------|-------------------------:|-----------:|-------------:|--------------------------------:|
| L8      |                    0.569 |      0.585 |        0.229 |                           0.572 |
| L16     |                    0.646 |      0.656 |        0.299 |                           0.590 |
| L24     |                    0.679 |      0.690 |        0.341 |                           0.567 |
| L32     |                    0.680 |      0.688 |        0.348 |                           0.558 |
| L40     |                    0.731 |      0.731 |        0.404 |                           0.533 |
| L48     |                    0.778 |      0.780 |        0.504 |                           0.508 |
| L56     |                    0.743 |      0.738 |        0.453 |                           0.568 |
| L64     |                    0.735 |      0.728 |        0.411 |                           0.545 |

Layer chosen on tune: L48.

Test candidates (6,374 papers):

| score                      |   test AUC |   top-1 |
|:---------------------------|-----------:|--------:|
| sample count               |      0.744 |   0.433 |
| authors to title (rev PMI) |      0.640 |   0.383 |
| probe (layer L48)          |      0.780 |   0.504 |
| count + reverse            |      0.773 |   0.473 |
| count + probe              |      0.809 |   0.537 |
| count + reverse + probe    |      0.814 |   0.545 |

Adding the probe to count + reverse: AUC +0.042 [+0.032, +0.051] (paper bootstrap).

Team unit (test), threshold rule with top 1 always: count + reverse at p >= 0.1, with the probe at p >= 0.15:

| papers       |    n |   recall %, count + reverse |   recall %, + probe | gain              |   invented / 100, count + reverse |   invented / 100, + probe |
|:-------------|-----:|----------------------------:|--------------------:|:------------------|----------------------------------:|--------------------------:|
| all          | 6374 |                         4.7 |                 5.2 | +0.5 [+0.3, +0.7] |                             112.6 |                     103.4 |
| known (L1)   | 4271 |                         4.1 |                 5.0 | +0.9 [+0.6, +1.1] |                             116.6 |                     105.6 |
| hard-known   | 1088 |                         9.0 |                11.2 | +2.1 [+1.4, +2.9] |                             110.8 |                     103.0 |
| cold (0-32)  | 2795 |                         0.9 |                 0.8 | -0.1 [-0.2, +0.1] |                             109.8 |                     100.6 |
| mid (33-512) | 2240 |                         3.3 |                 4.1 | +0.9 [+0.5, +1.3] |                             116.8 |                     101.5 |
| hot (513+)   | 1339 |                        15.1 |                16.1 | +1.0 [+0.4, +1.7] |                             111.1 |                     112.2 |

