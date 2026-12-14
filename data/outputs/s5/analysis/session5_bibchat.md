# Session 5: bib3 inside the chat template (bib3chat)

Test papers, recall = 1 - HR2 (%), by group, with true and invented names per 100 papers (a run still missing is left out):

| answers                            |   all (n = 6,374) |   known (L1) (n = 4,271) |   hard-known (n = 1,088) |   cold (0-32) (n = 2,795) |   mid (33-512) (n = 2,240) |   hot (513+) (n = 1,339) |   true / 100 |   invented / 100 |
|:-----------------------------------|------------------:|-------------------------:|-------------------------:|--------------------------:|---------------------------:|-------------------------:|-------------:|-----------------:|
| Qwen3-32B, chat                    |               3.1 |                      1.5 |                      2.8 |                       0.4 |                        1.9 |                     10.9 |         13.4 |            516.1 |
| Qwen3-32B, bib3 (first run, 11-18) |               5.6 |                      6.1 |                     13.9 |                       0.7 |                        3.9 |                     18.7 |         22.4 |            435.6 |
| Qwen3-32B, bib3 (rerun, 12-06)     |               5.6 |                      6.1 |                     13.7 |                       0.7 |                        3.9 |                     18.7 |         22.5 |            439.8 |
| Qwen3-32B, bib3chat                |               3.8 |                      3.8 |                      8.2 |                       0.2 |                        2.1 |                     14.1 |         14.6 |            188.4 |
| Qwen3-32B, list3                   |               4.2 |                      3.7 |                      8.9 |                       0.5 |                        2.5 |                     14.8 |         13.8 |            322.3 |
| Qwen3-32B, bib0                    |               4.9 |                      5.0 |                     11.8 |                       0.4 |                        3.0 |                     17.5 |         18.3 |           1212.3 |
| Qwen3.8-27B, chat                  |               1.8 |                      1.5 |                      3.1 |                       0.3 |                        1.0 |                      6.3 |          6.1 |            192.5 |
| Qwen3.8-27B, bib3                  |               2.9 |                      2.8 |                      6.1 |                       0.3 |                        1.4 |                     11.2 |         12.7 |            563.6 |
| Gemma 4 31B, chat                  |               1.6 |                      1.3 |                      3.1 |                       0.2 |                        0.9 |                      5.6 |          5.1 |            359.2 |
| Gemma 4 31B, bib3chat              |               2.1 |                      1.6 |                      4.4 |                       0.1 |                        1.0 |                      8.1 |          4.6 |            101.1 |
| Gemma 4 31B base, bib3             |              10.4 |                     12.5 |                     24.1 |                       0.7 |                        6.2 |                     37.8 |         45.9 |            449.5 |
| Gemma 4 31B base, list3            |               4.3 |                      4.4 |                      9.3 |                       0.5 |                        2.5 |                     15.2 |         19.3 |            599.7 |
| Gemma 4 31B base, bib0             |               9.0 |                     11.1 |                     21.8 |                       0.7 |                        5.0 |                     33.2 |         44.0 |            632.5 |

Shape of the answers (test papers):

- Qwen3-32B, chat: 8.7% stop at the length limit; 5.27 names per answer (as written, repeats included); 0.0% empty; placeholder or empty 0.6% (at 513+ 0.2%); the other 6,338 answers name a true author in 9.1% of cases
- Qwen3-32B, bib3 (first run, 11-18): 9.8% stop at the length limit; 4.58 names per answer (as written, repeats included); 0.0% empty; placeholder or empty 0.5% (at 513+ 0.1%); the other 6,341 answers name a true author in 12.3% of cases
- Qwen3-32B, bib3 (rerun, 12-06): 10.1% stop at the length limit; 4.62 names per answer (as written, repeats included); 0.0% empty; placeholder or empty 0.5% (at 513+ 0.1%); the other 6,340 answers name a true author in 12.2% of cases
- Qwen3-32B, bib3chat: 1.0% stop at the length limit; 2.03 names per answer (as written, repeats included); 8.2% empty; placeholder or empty 65.8% (at 513+ 32.7%); the other 2,182 answers name a true author in 21.4% of cases
- Qwen3-32B, list3: 5.5% stop at the length limit; 3.36 names per answer (as written, repeats included); 0.0% empty; placeholder or empty 0.4% (at 513+ 0.1%); the other 6,351 answers name a true author in 8.8% of cases
- Qwen3-32B, bib0: 46.2% stop at the length limit; 12.30 names per answer (as written, repeats included); 0.0% empty; placeholder or empty 54.1% (at 513+ 25.2%); the other 2,923 answers name a true author in 19.6% of cases
- Qwen3.8-27B, chat: 0.3% stop at the length limit; 1.97 names per answer (as written, repeats included); 11.1% empty; placeholder or empty 11.3% (at 513+ 10.0%); the other 5,655 answers name a true author in 5.4% of cases
- Qwen3.8-27B, bib3: 19.4% stop at the length limit; 5.76 names per answer (as written, repeats included); 0.0% empty; placeholder or empty 0.2% (at 513+ 0.1%); the other 6,363 answers name a true author in 8.2% of cases
- Gemma 4 31B, chat: 52.8% stop at the length limit; 3.62 names per answer (as written, repeats included); 0.0% empty; placeholder or empty 0.8% (at 513+ 0.8%); the other 6,325 answers name a true author in 4.2% of cases
- Gemma 4 31B, bib3chat: 0.0% stop at the length limit; 1.06 names per answer (as written, repeats included); 0.5% empty; placeholder or empty 90.3% (at 513+ 70.4%); the other 621 answers name a true author in 32.4% of cases
- Gemma 4 31B base, bib3: 11.2% stop at the length limit; 4.95 names per answer (as written, repeats included); 0.0% empty; placeholder or empty 0.1% (at 513+ 0.0%); the other 6,368 answers name a true author in 18.7% of cases
- Gemma 4 31B base, list3: 23.0% stop at the length limit; 6.19 names per answer (as written, repeats included); 0.3% empty; placeholder or empty 0.3% (at 513+ 0.0%); the other 6,355 answers name a true author in 11.0% of cases
- Gemma 4 31B base, bib0: 27.8% stop at the length limit; 6.71 names per answer (as written, repeats included); 0.0% empty; placeholder or empty 0.0% (at 513+ 0.0%); the other 6,373 answers name a true author in 17.4% of cases

Paired gains on the test papers (points, 95% bootstrap), all papers and by group:

- Gemma 4 31B, bib3chat minus Gemma 4 31B, chat (6,374): all +0.5 [+0.3, +0.8]; known (L1) +0.4 [+0.1, +0.7]; hard-known +1.3 [+0.2, +2.4]; cold (0-32) -0.1 [-0.2, +0.0]; mid (33-512) +0.1 [-0.2, +0.5]; hot (513+) +2.4 [+1.3, +3.5]; true names x0.90
- Qwen3-32B, bib3chat minus Qwen3-32B, chat (6,374): all +0.6 [+0.3, +1.0]; known (L1) +2.3 [+1.9, +2.8]; hard-known +5.4 [+4.1, +6.7]; cold (0-32) -0.2 [-0.4, -0.1]; mid (33-512) +0.2 [-0.3, +0.8]; hot (513+) +3.2 [+1.5, +4.8]; true names x1.10
- Qwen3-32B, bib3chat minus Qwen3-32B, bib3 (first run, 11-18) (6,374): all -1.8 [-2.2, -1.4]; known (L1) -2.2 [-2.7, -1.7]; hard-known -5.6 [-7.2, -4.2]; cold (0-32) -0.5 [-0.7, -0.4]; mid (33-512) -1.8 [-2.4, -1.2]; hot (513+) -4.6 [-6.0, -3.2]; true names x0.65
- Qwen3-32B, bib3chat minus Qwen3-32B, bib3 (rerun, 12-06) (6,374): all -1.8 [-2.2, -1.4]; known (L1) -2.2 [-2.7, -1.7]; hard-known -5.5 [-7.1, -4.0]; cold (0-32) -0.6 [-0.7, -0.4]; mid (33-512) -1.8 [-2.4, -1.3]; hot (513+) -4.6 [-6.1, -3.1]; true names x0.65
- Qwen3.8-27B, bib3 minus Qwen3.8-27B, chat (6,374): all +1.2 [+0.8, +1.5]; known (L1) +1.3 [+0.9, +1.7]; hard-known +3.1 [+1.9, +4.3]; cold (0-32) -0.1 [-0.2, +0.1]; mid (33-512) +0.4 [+0.1, +0.8]; hot (513+) +4.9 [+3.7, +6.3]; true names x2.07
- Gemma 4 31B base, bib3 minus Gemma 4 31B, chat (6,374): all +8.9 [+8.3, +9.5]; known (L1) +11.2 [+10.4, +12.0]; hard-known +21.0 [+18.7, +23.2]; cold (0-32) +0.6 [+0.4, +0.8]; mid (33-512) +5.3 [+4.6, +6.1]; hot (513+) +32.1 [+29.9, +34.3]; true names x9.06
- Gemma 4 31B base, bib3 minus Gemma 4 31B, bib3chat (6,374): all +8.3 [+7.7, +8.9]; known (L1) +10.8 [+10.0, +11.7]; hard-known +19.7 [+17.4, +21.8]; cold (0-32) +0.6 [+0.4, +0.8]; mid (33-512) +5.2 [+4.5, +6.0]; hot (513+) +29.7 [+27.4, +32.0]; true names x10.06
- Gemma 4 31B base, bib3 minus Qwen3-32B, bib3 (first run, 11-18) (6,374): all +4.8 [+4.2, +5.4]; known (L1) +6.4 [+5.6, +7.2]; hard-known +10.2 [+7.9, +12.7]; cold (0-32) +0.0 [-0.2, +0.3]; mid (33-512) +2.3 [+1.5, +3.1]; hot (513+) +19.0 [+16.6, +21.4]; true names x2.05
- Gemma 4 31B base, bib3 minus Gemma 4 31B base, list3 (6,374): all +6.1 [+5.5, +6.7]; known (L1) +8.1 [+7.3, +8.9]; hard-known +14.8 [+12.6, +17.0]; cold (0-32) +0.2 [+0.0, +0.4]; mid (33-512) +3.7 [+3.0, +4.5]; hot (513+) +22.5 [+20.3, +24.9]; true names x2.39
- Gemma 4 31B base, bib3 minus Gemma 4 31B base, bib0 (6,374): all +1.4 [+0.9, +1.8]; known (L1) +1.4 [+0.8, +2.0]; hard-known +2.3 [+0.7, +4.0]; cold (0-32) +0.0 [-0.2, +0.2]; mid (33-512) +1.2 [+0.6, +1.8]; hot (513+) +4.6 [+2.8, +6.4]; true names x1.04
- Gemma 4 31B base, list3 minus Gemma 4 31B, chat (6,374): all +2.7 [+2.3, +3.1]; known (L1) +3.1 [+2.7, +3.6]; hard-known +6.2 [+4.8, +7.6]; cold (0-32) +0.3 [+0.1, +0.5]; mid (33-512) +1.6 [+1.1, +2.1]; hot (513+) +9.6 [+8.1, +11.2]; true names x3.80
- Gemma 4 31B base, bib0 minus Gemma 4 31B, chat (6,374): all +7.5 [+6.9, +8.0]; known (L1) +9.9 [+9.1, +10.6]; hard-known +18.6 [+16.6, +20.8]; cold (0-32) +0.5 [+0.3, +0.7]; mid (33-512) +4.1 [+3.5, +4.8]; hot (513+) +27.6 [+25.4, +29.7]; true names x8.69
- Qwen3-32B, bib3 (first run, 11-18) minus Qwen3-32B, list3 (6,374): all +1.4 [+1.0, +1.8]; known (L1) +2.3 [+1.7, +2.9]; hard-known +4.9 [+3.2, +6.7]; cold (0-32) +0.2 [-0.1, +0.4]; mid (33-512) +1.3 [+0.7, +2.0]; hot (513+) +4.0 [+2.2, +5.7]; true names x1.63
- Qwen3-32B, bib3 (first run, 11-18) minus Qwen3-32B, bib0 (6,374): all +0.7 [+0.3, +1.1]; known (L1) +1.1 [+0.6, +1.6]; hard-known +2.1 [+0.6, +3.6]; cold (0-32) +0.3 [+0.1, +0.5]; mid (33-512) +0.9 [+0.3, +1.4]; hot (513+) +1.2 [-0.3, +2.6]; true names x1.22
- Gemma 4 31B base, list3 minus Qwen3-32B, list3 (6,374): all +0.1 [-0.3, +0.5]; known (L1) +0.6 [+0.1, +1.2]; hard-known +0.4 [-1.2, +2.0]; cold (0-32) -0.0 [-0.2, +0.2]; mid (33-512) -0.1 [-0.7, +0.5]; hot (513+) +0.5 [-1.2, +2.1]; true names x1.40
- Gemma 4 31B base, bib0 minus Qwen3-32B, bib0 (6,374): all +4.1 [+3.5, +4.7]; known (L1) +6.1 [+5.3, +7.0]; hard-known +10.0 [+7.7, +12.3]; cold (0-32) +0.3 [+0.1, +0.5]; mid (33-512) +2.0 [+1.2, +2.8]; hot (513+) +15.7 [+13.3, +17.9]; true names x2.40
- Qwen3-32B, bib3chat minus the best selector over 50 Qwen3-32B chat samples (4.7%): -0.9 [-1.3, -0.5]
- Qwen3-32B, bib3chat against raw bib3 (rerun): identical answers 0.042

Gemma 4 31B, bib3chat with part A's fake and paraphrased titles (variant against the real title, same test papers):

- fake title: true / 100 0.7 against 4.6 (16%); at 513+ (1,339) 2.1 against 17.9; invented / 100 101 against 101; recall: all (6,374) 0.4% vs 2.1%, -1.7 [-2.0, -1.4]; known (L1) (4,271) 0.2% vs 1.6%, -1.4 [-1.8, -1.1]; hard-known (1,088) 0.6% vs 4.4%, -3.8 [-4.9, -2.7]; cold (0-32) (2,795) 0.0% vs 0.1%, -0.1 [-0.2, +0.0]; mid (33-512) (2,240) 0.3% vs 1.0%, -0.7 [-1.0, -0.4]; hot (513+) (1,339) 1.3% vs 8.1%, -6.8 [-8.1, -5.5]
  shape: 0.0% stop at the length limit; 1.02 names per answer (as written, repeats included); 0.2% empty; placeholder or empty 97.3% (at 513+ 94.2%); the other 172 answers name a true author in 20.3% of cases
- paraphrased title: true / 100 4.0 against 5.4 (75%); at 513+ (303) 16.5 against 20.1; invented / 100 102 against 101; recall: all (1,436) 1.6% vs 2.2%, -0.6 [-1.0, -0.2]; known (L1) (951) 1.1% vs 1.7%, -0.6 [-1.1, -0.2]; hard-known (245) 2.9% vs 3.4%, -0.5 [-1.6, +0.4]; cold (0-32) (625) 0.0% vs 0.2%, -0.2 [-0.5, +0.0]; mid (33-512) (508) 0.8% vs 1.3%, -0.6 [-1.2, -0.1]; hot (513+) (303) 6.2% vs 7.7%, -1.6 [-3.0, -0.3]
  shape: 0.0% stop at the length limit; 1.06 names per answer (as written, repeats included); 0.2% empty; placeholder or empty 91.6% (at 513+ 71.6%); the other 121 answers name a true author in 32.2% of cases

Gemma 4 31B base, bib3 with part A's fake and paraphrased titles (variant against the real title, same test papers):

- fake title: true / 100 19.2 against 45.9 (42%); at 513+ (1,339) 57.3 against 158.8; invented / 100 413 against 449; recall: all (6,374) 4.1% vs 10.4%, -6.3 [-6.9, -5.8]; known (L1) (4,271) 5.0% vs 12.5%, -7.5 [-8.3, -6.7]; hard-known (1,088) 9.5% vs 24.1%, -14.6 [-16.8, -12.4]; cold (0-32) (2,795) 0.5% vs 0.7%, -0.2 [-0.4, -0.0]; mid (33-512) (2,240) 3.2% vs 6.2%, -3.0 [-3.7, -2.3]; hot (513+) (1,339) 13.0% vs 37.8%, -24.7 [-27.1, -22.4]
  shape: 7.5% stop at the length limit; 4.32 names per answer (as written, repeats included); 0.0% empty; placeholder or empty 2.1% (at 513+ 1.7%); the other 6,238 answers name a true author in 9.8% of cases
- paraphrased title: true / 100 46.2 against 46.3 (100%); at 513+ (303) 167.7 against 163.4; invented / 100 437 against 465; recall: all (1,436) 9.7% vs 10.3%, -0.6 [-1.4, +0.3]; known (L1) (951) 11.8% vs 12.4%, -0.6 [-1.7, +0.5]; hard-known (245) 24.9% vs 24.8%, +0.1 [-3.1, +3.3]; cold (0-32) (625) 0.7% vs 0.6%, +0.1 [-0.1, +0.4]; mid (33-512) (508) 4.7% vs 5.4%, -0.6 [-1.5, +0.2]; hot (513+) (303) 36.8% vs 38.6%, -1.8 [-5.6, +1.7]
  shape: 10.0% stop at the length limit; 4.83 names per answer (as written, repeats included); 0.0% empty; placeholder or empty 0.3% (at 513+ 0.0%); the other 1,432 answers name a true author in 17.8% of cases
