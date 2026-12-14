# Exposure in pretraining text against citations

Index v4_olmo-mix-1124_llama; 9,105 of 9,105 papers counted. Mentions = exact title occurrences (as written + sentence case), a lower bound.

Spearman correlation of mentions and citations: 0.676; papers with no mention: 34.9%; median mentions 1.

## Qwen3-32B

By title mentions (recall in %, others as shares):

| expo_bin   |        n |   median_citations |   named_chat |   named_bib3 |   recall_chat |   recall_bib3 |   known |
|:-----------|---------:|-------------------:|-------------:|-------------:|--------------:|--------------:|--------:|
| 0          | 3174.000 |             10.000 |        0.033 |        0.049 |         0.827 |         1.554 |   0.580 |
| 1          | 2076.000 |             17.000 |        0.050 |        0.074 |         0.938 |         1.920 |   0.640 |
| 2-3        |  615.000 |             90.000 |        0.098 |        0.098 |         2.937 |         4.150 |   0.767 |
| 4-9        |  742.000 |            143.000 |        0.111 |        0.148 |         3.386 |         6.932 |   0.798 |
| 10-31      |  842.000 |            314.000 |        0.127 |        0.186 |         4.665 |         8.697 |   0.811 |
| 32-99      |  794.000 |            573.000 |        0.157 |        0.218 |         6.297 |        10.086 |   0.861 |
| 100+       |  862.000 |           1385.000 |        0.276 |        0.365 |        11.856 |        21.292 |   0.925 |

- named_bib3: AUC of citations 0.784, of mentions 0.725; cross-validated logistic AUC, citations 0.784, mentions 0.721, both 0.784
- named_chat: AUC of citations 0.772, of mentions 0.724; cross-validated logistic AUC, citations 0.771, mentions 0.721, both 0.771
- known: AUC of citations 0.726, of mentions 0.661; cross-validated logistic AUC, citations 0.726, mentions 0.659, both 0.725
  - cold (0-32): 3,995 papers; AUC of mentions for named_bib3 0.551, of citations 0.613
  - mid (33-512): 3,200 papers; AUC of mentions for named_bib3 0.563, of citations 0.602
  - hot (513+): 1,910 papers; AUC of mentions for named_bib3 0.593, of citations 0.654

## Qwen3.8-27B

By title mentions (recall in %, others as shares):

| expo_bin   |        n |   median_citations |   named_chat |   named_bib3 |   recall_chat |   recall_bib3 |   known |
|:-----------|---------:|-------------------:|-------------:|-------------:|--------------:|--------------:|--------:|
| 0          | 3174.000 |             10.000 |        0.017 |        0.024 |         0.499 |         0.464 |   0.557 |
| 1          | 2076.000 |             17.000 |        0.022 |        0.040 |         0.544 |         0.916 |   0.609 |
| 2-3        |  615.000 |             90.000 |        0.031 |        0.062 |         0.878 |         1.621 |   0.693 |
| 4-9        |  742.000 |            143.000 |        0.044 |        0.070 |         1.440 |         2.324 |   0.756 |
| 10-31      |  842.000 |            314.000 |        0.059 |        0.134 |         2.579 |         4.973 |   0.777 |
| 32-99      |  794.000 |            573.000 |        0.082 |        0.151 |         2.803 |         5.080 |   0.841 |
| 100+       |  862.000 |           1385.000 |        0.157 |        0.307 |         7.452 |        14.309 |   0.915 |

- named_bib3: AUC of citations 0.823, of mentions 0.766; cross-validated logistic AUC, citations 0.822, mentions 0.763, both 0.822
- named_chat: AUC of citations 0.788, of mentions 0.728; cross-validated logistic AUC, citations 0.787, mentions 0.722, both 0.786
- known: AUC of citations 0.712, of mentions 0.652; cross-validated logistic AUC, citations 0.712, mentions 0.651, both 0.710
  - cold (0-32): 3,995 papers; AUC of mentions for named_bib3 0.536, of citations 0.561
  - mid (33-512): 3,200 papers; AUC of mentions for named_bib3 0.595, of citations 0.656
  - hot (513+): 1,910 papers; AUC of mentions for named_bib3 0.608, of citations 0.672

## Qwen3.8-27B (int4)

By title mentions (recall in %, others as shares):

| expo_bin   |        n |   median_citations |   named_chat |   named_bib3 |   recall_chat |   recall_bib3 |   known |
|:-----------|---------:|-------------------:|-------------:|-------------:|--------------:|--------------:|--------:|
| 0          | 3174.000 |             10.000 |        0.013 |        0.021 |         0.397 |         0.448 |   0.572 |
| 1          | 2076.000 |             17.000 |        0.014 |        0.031 |         0.334 |         0.632 |   0.600 |
| 2-3        |  615.000 |             90.000 |        0.020 |        0.044 |         0.731 |         0.914 |   0.694 |
| 4-9        |  742.000 |            143.000 |        0.040 |        0.067 |         1.247 |         1.704 |   0.912 |
| 10-31      |  842.000 |            314.000 |        0.042 |        0.096 |         1.469 |         3.316 |   0.840 |
| 32-99      |  794.000 |            573.000 |        0.058 |        0.130 |         2.096 |         4.299 |   0.825 |
| 100+       |  862.000 |           1385.000 |        0.109 |        0.230 |         5.028 |         8.963 |   0.960 |

- named_bib3: AUC of citations 0.806, of mentions 0.752; cross-validated logistic AUC, citations 0.805, mentions 0.746, both 0.805
- named_chat: AUC of citations 0.796, of mentions 0.729; cross-validated logistic AUC, citations 0.794, mentions 0.723, both 0.793
- known: AUC of citations 0.752, of mentions 0.700; cross-validated logistic AUC, citations 0.748, mentions 0.695, both 0.744
  - cold (0-32): 3,995 papers; AUC of mentions for named_bib3 0.532, of citations 0.586
  - mid (33-512): 3,200 papers; AUC of mentions for named_bib3 0.586, of citations 0.625
  - hot (513+): 1,910 papers; AUC of mentions for named_bib3 0.601, of citations 0.657

