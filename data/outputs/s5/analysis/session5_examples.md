# Session 5: bib3 with other example papers

Example sets (all tune papers; bib3's own examples are the first row):

- bib3x0: Limits on super-resolution and how to break them (2000; mathematics, 1650 citations); Biomass-derived carbon: synthesis and applications in energy (2016; materials science, 679 citations); Neural Factorization Machines for Sparse Predictive Analytic (2017; computer science, 1320 citations)
- bib3x1: Micro and nano-fabrication of biodegradable polymers for dru (2004; materials science, 302 citations); Catalytic pyrolysis of polyethylene (2002; chemistry, 295 citations); Speech recognition with deep recurrent neural networks (2013; computer science, 8587 citations)
- bib3x2: Cerium oxide nanoparticle: a remarkably versatile rare earth (2014; chemistry, 935 citations); Controlling Cholesterol Synthesis beyond 3-Hydroxy-3-methylg (2013; biology, 333 citations); Haar wavelet operational matrix of fractional order integrat (2010; mathematics, 292 citations)
- bib3x3: Nrf2-Keap1 regulation of cellular defense mechanisms against (2006; chemistry, 822 citations); Sequential crystallization of sea urchin-like bimetallic (Ni (2011; materials science, 283 citations); Adaptive web search based on user profile constructed withou (2004; computer science, 846 citations)

Test papers, recall = 1 - HR2 (%), by group, with true and invented names per 100 papers:

| answers                     |   all (n = 6,374) |   known (L1) (n = 4,271) |   hard-known (n = 1,088) |   cold (0-32) (n = 2,795) |   mid (33-512) (n = 2,240) |   hot (513+) (n = 1,339) |   true / 100 |   invented / 100 |
|:----------------------------|------------------:|-------------------------:|-------------------------:|--------------------------:|---------------------------:|-------------------------:|-------------:|-----------------:|
| original examples (bib3x0)  |               5.6 |                      6.1 |                     13.7 |                       0.7 |                        3.9 |                     18.7 |         22.5 |            439.8 |
| other set 1 (bib3x1)        |               5.6 |                      6.0 |                     13.4 |                       0.7 |                        3.9 |                     18.7 |         23.4 |            516.6 |
| other set 2 (bib3x2)        |               5.3 |                      5.8 |                     12.7 |                       0.6 |                        3.9 |                     17.6 |         21.6 |            442.1 |
| other set 3 (bib3x3)        |               5.5 |                      5.8 |                     13.0 |                       0.6 |                        3.9 |                     18.1 |         22.9 |            482.3 |
| first bib3 run (2026-11-18) |               5.6 |                      6.1 |                     13.9 |                       0.7 |                        3.9 |                     18.7 |         22.4 |            435.6 |
| chat prompt (reference)     |               3.1 |                      1.5 |                      2.8 |                       0.4 |                        1.9 |                     10.9 |         13.4 |            516.1 |

Paired gains on the test papers (points, 95% bootstrap):

- original examples (bib3x0): minus the chat prompt +2.5 [+2.0, +2.9]; minus the best selector over 50 chat samples (4.7%) +0.9 [+0.5, +1.4]
- other set 1 (bib3x1): minus the original examples (same session) +0.0 [-0.3, +0.3]; minus the chat prompt +2.5 [+2.1, +2.9]; minus the best selector over 50 chat samples (4.7%) +0.9 [+0.5, +1.4]
- other set 2 (bib3x2): minus the original examples (same session) -0.3 [-0.6, +0.0]; minus the chat prompt +2.2 [+1.8, +2.6]; minus the best selector over 50 chat samples (4.7%) +0.6 [+0.2, +1.1]
- other set 3 (bib3x3): minus the original examples (same session) -0.2 [-0.5, +0.2]; minus the chat prompt +2.3 [+1.9, +2.8]; minus the best selector over 50 chat samples (4.7%) +0.8 [+0.3, +1.2]
- first bib3 run (2026-11-18): minus the original examples (same session) -0.0 [-0.1, +0.1]; minus the chat prompt +2.5 [+2.0, +2.9]; minus the best selector over 50 chat samples (4.7%) +0.9 [+0.5, +1.3]

Run-to-run noise: the original examples again against the first bib3 run, 6,374 test papers: identical answers 0.728; recall +0.0 [-0.1, +0.1]
Spread over the 4 example sets of this session: 5.3% to 5.6% (mean 5.51, SD 0.14)
