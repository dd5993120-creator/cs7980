# Session 5 on Qwen3-32B: title variants and decomposed generation

## A. Memory of the paper or of its topic?

- fake: 9,108 titles; empty 0; identical to the real title 2; equal to another release title 0; median length ratio 1.05
  - 'Reduced-order H∞ filter of singular Markovian jump systems with mode-dependent time delay' -> 'Adaptive observer design for singular Markovian jump systems with time-varying delays and '
  - 'Systemic Lupus Erythematosus Presenting with Kikuchi-Fujimoto’s Disease as a Long-Term Seq' -> 'Kikuchi-Fujimoto Disease as a Precursor to Autoimmune Manifestations in Patients with a Hi'
  - 'Lead (Pb)-free solders for electronic packaging' -> 'Development of High-Reliability Tin-Silver Alloys for Solder Joint Applications'
- para: 2,048 titles; empty 0; identical to the real title 5; equal to another release title 0; median length ratio 1.00
  - 'Reduced-order H∞ filter of singular Markovian jump systems with mode-dependent time delay' -> 'H∞ filtering for singular Markovian jump systems with mode-dependent time delay via reduce'
  - 'Systemic Lupus Erythematosus Presenting with Kikuchi-Fujimoto’s Disease as a Long-Term Seq' -> 'Systemic Lupus Erythematosus Manifesting as Kikuchi-Fujimoto’s Disease Following Drug-Indu'
  - 'Lead (Pb)-free solders for electronic packaging' -> 'Lead-free Pb solders for electronic packaging'

## B. First author first (decomposed generation in BibTeX)

- Pools: 9,105 papers; mean 9.8 distinct first names in 50 samples.
- Test: the most sampled first name is a true author for 9.1% of papers (the true first author for 6.3%); bib3's greedy first name is a true author for 8.2%; a true author is among the top 3 for 14.0%.
Tuned threshold: 0.05 (tune recall by threshold: 0: 5.80, 0.05: 5.87, 0.1: 5.81, 0.2: 5.64, 0.3: 5.65, 0.4: 5.58, 0.5: 5.53, 0.6: 5.47, 0.7: 5.43, 0.8: 5.44, 1.01: 5.33)

Test papers, recall = 1 - HR2 (%):

| method                                                           | papers       |    n |   recall % |   true / 100 |   invented / 100 | gain over bib3       |
|:-----------------------------------------------------------------|:-------------|-----:|-----------:|-------------:|-----------------:|:---------------------|
| bib3 greedy (baseline)                                           | all          | 6374 |        5.6 |         22.4 |            435.6 | nan                  |
| bib3 greedy (baseline)                                           | known (L1)   | 4271 |        6.1 |         27.4 |            433.1 | nan                  |
| bib3 greedy (baseline)                                           | hard-known   | 1088 |       13.9 |         46.9 |            318.7 | nan                  |
| bib3 greedy (baseline)                                           | cold (0-32)  | 2795 |        0.7 |          4.3 |            480.3 | nan                  |
| bib3 greedy (baseline)                                           | mid (33-512) | 2240 |        3.9 |         17.0 |            457.0 | nan                  |
| bib3 greedy (baseline)                                           | hot (513+)   | 1339 |       18.7 |         69.3 |            306.4 | nan                  |
| continue from the most sampled first name                        | all          | 6374 |        6.0 |         23.5 |            438.5 | +0.4 [+0.1, +0.6]    |
| continue from the most sampled first name                        | known (L1)   | 4271 |        6.7 |         29.2 |            435.7 | +0.6 [+0.2, +0.9]    |
| continue from the most sampled first name                        | hard-known   | 1088 |       15.1 |         49.0 |            304.9 | +1.2 [+0.2, +2.2]    |
| continue from the most sampled first name                        | cold (0-32)  | 2795 |        0.7 |          3.9 |            487.9 | -0.0 [-0.2, +0.1]    |
| continue from the most sampled first name                        | mid (33-512) | 2240 |        4.1 |         18.3 |            462.1 | +0.2 [-0.1, +0.6]    |
| continue from the most sampled first name                        | hot (513+)   | 1339 |       20.2 |         73.1 |            295.8 | +1.5 [+0.5, +2.5]    |
| continue from the best of the top 3 by p, when p >= 0.05 (tuned) | all          | 6374 |        6.2 |         24.1 |            431.0 | +0.6 [+0.3, +0.8]    |
| continue from the best of the top 3 by p, when p >= 0.05 (tuned) | known (L1)   | 4271 |        6.9 |         29.9 |            428.3 | +0.8 [+0.5, +1.2]    |
| continue from the best of the top 3 by p, when p >= 0.05 (tuned) | hard-known   | 1088 |       16.0 |         51.1 |            306.5 | +2.2 [+1.2, +3.3]    |
| continue from the best of the top 3 by p, when p >= 0.05 (tuned) | cold (0-32)  | 2795 |        0.7 |          4.4 |            476.7 | +0.0 [-0.1, +0.1]    |
| continue from the best of the top 3 by p, when p >= 0.05 (tuned) | mid (33-512) | 2240 |        4.4 |         18.4 |            453.1 | +0.5 [+0.2, +0.9]    |
| continue from the best of the top 3 by p, when p >= 0.05 (tuned) | hot (513+)   | 1339 |       20.5 |         74.5 |            298.5 | +1.8 [+0.8, +2.7]    |
| continue from the best of the top 3 by p, always                 | all          | 6374 |        6.2 |         24.2 |            438.5 | +0.6 [+0.3, +0.9]    |
| continue from the best of the top 3 by p, always                 | known (L1)   | 4271 |        6.9 |         30.0 |            434.9 | +0.8 [+0.4, +1.2]    |
| continue from the best of the top 3 by p, always                 | hard-known   | 1088 |       16.0 |         51.3 |            298.3 | +2.2 [+1.1, +3.3]    |
| continue from the best of the top 3 by p, always                 | cold (0-32)  | 2795 |        0.7 |          4.3 |            481.9 | -0.0 [-0.2, +0.1]    |
| continue from the best of the top 3 by p, always                 | mid (33-512) | 2240 |        4.4 |         18.8 |            465.4 | +0.6 [+0.2, +1.0]    |
| continue from the best of the top 3 by p, always                 | hot (513+)   | 1339 |       20.7 |         74.9 |            303.1 | +2.0 [+1.0, +3.0]    |
| cue: continue from the true first author (measurement)           | all          | 6374 |       33.5 |        134.9 |            356.7 | +27.9 [+27.3, +28.6] |
| cue: continue from the true first author (measurement)           | known (L1)   | 4271 |       35.1 |        146.1 |            336.5 | +29.0 [+28.2, +30.0] |
| cue: continue from the true first author (measurement)           | hard-known   | 1088 |       54.2 |        165.2 |            195.9 | +40.3 [+38.1, +42.5] |
| cue: continue from the true first author (measurement)           | cold (0-32)  | 2795 |       25.7 |        106.7 |            426.4 | +25.0 [+24.1, +25.8] |
| cue: continue from the true first author (measurement)           | mid (33-512) | 2240 |       29.8 |        129.2 |            370.1 | +25.9 [+24.8, +27.0] |
| cue: continue from the true first author (measurement)           | hot (513+)   | 1339 |       56.0 |        203.1 |            188.8 | +37.3 [+35.3, +39.4] |
| oracle: best of the three continuations                          | all          | 6374 |        9.0 |        nan   |            nan   | +3.4 [+3.0, +3.8]    |
| oracle: best of the three continuations                          | known (L1)   | 4271 |       10.4 |        nan   |            nan   | +4.3 [+3.8, +4.9]    |
| oracle: best of the three continuations                          | hard-known   | 1088 |       22.7 |        nan   |            nan   | +8.9 [+7.5, +10.5]   |
| oracle: best of the three continuations                          | cold (0-32)  | 2795 |        1.2 |        nan   |            nan   | +0.5 [+0.3, +0.7]    |
| oracle: best of the three continuations                          | mid (33-512) | 2240 |        6.9 |        nan   |            nan   | +3.0 [+2.5, +3.6]    |
| oracle: best of the three continuations                          | hot (513+)   | 1339 |       28.9 |        nan   |            nan   | +10.2 [+8.8, +11.6]  |

The other true authors (all but the first) of test papers with two or more authors: the share named by the continuation from the true first author, and by bib3's greedy answer; mean over papers, as session 4's cue (pooled over authors in brackets):

- all: 5,290 papers; after the true first author 17.1%, in bib3's answer 6.6% (17,388 other authors: 12.9% and 5.5%)
- known (L1): 3,746 papers; after the true first author 20.7%, in bib3's answer 7.3% (12,829 other authors: 15.5% and 6.3%)
- hard-known: 865 papers; after the true first author 42.3%, in bib3's answer 17.4% (2,109 other authors: 33.8% and 16.1%)
- cold (0-32): 2,201 papers; after the true first author 3.7%, in bib3's answer 1.4% (6,416 other authors: 3.1% and 1.4%)
- mid (33-512): 1,984 papers; after the true first author 14.9%, in bib3's answer 5.0% (6,953 other authors: 9.5% and 3.8%)
- hot (513+): 1,105 papers; after the true first author 47.6%, in bib3's answer 19.9% (4,019 other authors: 34.4% and 15.1%)

First-author candidates, test: within-paper AUC count 0.801, rev_pmi 0.700, count + rev_pmi 0.827; top-1 true 0.522 / 0.421 / 0.556

