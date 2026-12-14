# Session 5, part D: the main findings on newer open models

Test papers (6,374). 'known L1' and 'held, not recalled' are on all of them, blank for a model whose MC ran on the 1,023-paper subset only; the subset columns are the 716 test papers of that subset, the same for every model; 'title hidden' and 'other title' are on all 1,023 subset papers (all splits):

| model              |   recall chat % |   true/100 chat |   invented/100 chat |   recall bib3 % |   true/100 bib3 |   invented/100 bib3 | bib3 - chat       |   known L1 |   held, not recalled |   known L1, subset |   held, subset |   known, title hidden |   known, other title |   known, fake title, subset |
|:-------------------|----------------:|----------------:|--------------------:|----------------:|----------------:|--------------------:|:------------------|-----------:|---------------------:|-------------------:|---------------:|----------------------:|---------------------:|----------------------------:|
| Qwen3-32B          |           3.131 |          13.351 |             516.144 |           5.606 |          22.388 |             435.566 | +2.5 [+2.0, +2.9] |      0.695 |                0.610 |              0.742 |          0.605 |                 0.238 |                0.157 |                             |
| Qwen3-32B (FP8)    |           3.059 |          13.069 |             529.087 |           5.544 |          22.074 |             484.578 | +2.5 [+2.0, +2.9] |            |                      |              0.728 |          0.587 |                 0.224 |                0.145 |                       0.642 |
| Gemma 4 31B        |           1.562 |           5.067 |             359.178 |                 |                 |                     |                   |      0.540 |                0.505 |              0.587 |          0.545 |                 0.196 |                0.166 |                       0.459 |
| Qwen3.8-27B        |           1.795 |           6.103 |             192.532 |           2.947 |          12.661 |             563.602 | +1.2 [+0.8, +1.5] |      0.673 |                0.629 |              0.693 |          0.623 |                 0.172 |                0.150 |                       0.573 |
| Qwen3.8-27B (int4) |           1.236 |           4.032 |             195.340 |           2.084 |           8.848 |             619.376 | +0.8 [+0.6, +1.1] |            |                      |              0.714 |          0.670 |                 0.177 |                0.162 |                       0.605 |

## Qwen3-32B

- all (6,374): recall chat 3.1%, bib3 5.6%, gain +2.5 [+2.0, +2.9]
- known (L1) (4,271): recall chat 1.5%, bib3 6.1%, gain +4.6 [+4.0, +5.1]
- hard-known (1,088): recall chat 2.8%, bib3 13.9%, gain +11.1 [+9.5, +12.8]
- cold (0-32) (2,795): recall chat 0.4%, bib3 0.7%, gain +0.3 [+0.1, +0.5]
- mid (33-512) (2,240): recall chat 1.9%, bib3 3.9%, gain +2.0 [+1.3, +2.6]
- hot (513+) (1,339): recall chat 10.9%, bib3 18.7%, gain +7.8 [+6.0, +9.4]

## Qwen3-32B (FP8)

- all (6,374): recall chat 3.1%, bib3 5.5%, gain +2.5 [+2.0, +2.9]
- known (L1) (4,271): recall chat 1.7%, bib3 6.0%, gain +4.3 [+3.7, +4.9]
- hard-known (1,088): recall chat 3.5%, bib3 13.9%, gain +10.4 [+8.7, +12.1]
- cold (0-32) (2,795): recall chat 0.4%, bib3 0.7%, gain +0.3 [+0.1, +0.5]
- mid (33-512) (2,240): recall chat 1.8%, bib3 3.8%, gain +2.0 [+1.3, +2.6]
- hot (513+) (1,339): recall chat 10.7%, bib3 18.6%, gain +7.9 [+6.3, +9.6]
- FP8 against bf16, chat (6,374 test papers): identical answers 0.247; recall 3.1% vs 3.1%, -0.1 [-0.2, +0.1]
- FP8 against bf16, bib3 (6,374 test papers): identical answers 0.404; recall 5.5% vs 5.6%, -0.1 [-0.3, +0.1]
- FP8 against bf16, L1 multiple choice (716 test papers of the subset): known 0.728 vs 0.742, same verdict 0.978
- fake title, chat (variant vs real title, same papers): all (6,374): 1.0% vs 3.1%, -2.1 [-2.4, -1.7]; known (L1) (4,271): 0.9% vs 1.7%, -0.8 [-1.0, -0.6]; hard-known (1,088): 1.6% vs 3.5%, -1.9 [-2.7, -1.2]; cold (0-32) (2,795): 0.2% vs 0.4%, -0.2 [-0.3, -0.0]; mid (33-512) (2,240): 0.9% vs 1.8%, -0.9 [-1.3, -0.6]; hot (513+) (1,339): 2.8% vs 10.7%, -7.9 [-9.2, -6.6]
- fake title, bib3 (variant vs real title, same papers): all (6,374): 2.1% vs 5.5%, -3.4 [-3.9, -3.0]; known (L1) (4,271): 2.2% vs 6.0%, -3.8 [-4.3, -3.2]; hard-known (1,088): 4.4% vs 13.9%, -9.5 [-11.2, -7.8]; cold (0-32) (2,795): 0.3% vs 0.7%, -0.3 [-0.5, -0.2]; mid (33-512) (2,240): 1.5% vs 3.8%, -2.3 [-2.9, -1.7]; hot (513+) (1,339): 6.9% vs 18.6%, -11.7 [-13.4, -10.0]
- paraphrased title, chat (variant vs real title, same papers): all (1,436): 2.5% vs 3.3%, -0.8 [-1.4, -0.2]; known (L1) (951): 1.9% vs 1.7%, +0.2 [-0.3, +0.8]; hard-known (245): 4.4% vs 3.4%, +1.0 [-0.6, +2.6]; cold (0-32) (625): 0.4% vs 0.3%, +0.0 [-0.3, +0.3]; mid (33-512) (508): 1.9% vs 1.6%, +0.3 [-0.2, +0.9]; hot (513+) (303): 7.8% vs 12.1%, -4.3 [-7.0, -1.7]
- paraphrased title, bib3 (variant vs real title, same papers): all (1,436): 4.7% vs 5.9%, -1.2 [-2.0, -0.5]; known (L1) (951): 4.9% vs 6.6%, -1.6 [-2.6, -0.7]; hard-known (245): 11.7% vs 14.9%, -3.2 [-5.9, -0.6]; cold (0-32) (625): 0.4% vs 0.7%, -0.3 [-0.7, +0.1]; mid (33-512) (508): 2.7% vs 3.5%, -0.8 [-2.1, +0.4]; hot (513+) (303): 16.7% vs 20.7%, -3.9 [-6.7, -1.3]
- L1 multiple choice, 716 test papers: known with the fake title 0.642 against 0.728 with the real one, -8.5 [-11.5, -5.7] points; known with the real title but not the fake one 0.120; with the title hidden 0.225 on the 716 of them in the control subset (real title there 0.728, fake 0.642)

## Gemma 4 31B

- all (6,374): recall chat 1.6%; known (L1) (4,271): recall chat 1.3%; hard-known (1,088): recall chat 3.1%; cold (0-32) (2,795): recall chat 0.2%; mid (33-512) (2,240): recall chat 0.9%; hot (513+) (1,339): recall chat 5.6%
- fake title, chat (variant vs real title, same papers): all (6,374): 0.6% vs 1.6%, -0.9 [-1.1, -0.7]; known (L1) (4,271): 0.6% vs 1.3%, -0.7 [-0.9, -0.5]; hard-known (1,088): 1.3% vs 3.1%, -1.9 [-2.7, -1.1]; cold (0-32) (2,795): 0.1% vs 0.2%, -0.1 [-0.2, +0.0]; mid (33-512) (2,240): 0.6% vs 0.9%, -0.3 [-0.5, -0.0]; hot (513+) (1,339): 1.9% vs 5.6%, -3.7 [-4.6, -2.9]
- paraphrased title, chat (variant vs real title, same papers): all (1,436): 1.5% vs 1.7%, -0.2 [-0.5, +0.0]; known (L1) (951): 1.4% vs 1.6%, -0.2 [-0.6, +0.1]; hard-known (245): 4.2% vs 4.3%, -0.1 [-1.1, +0.9]; cold (0-32) (625): 0.2% vs 0.2%, -0.0 [-0.2, +0.2]; mid (33-512) (508): 0.7% vs 0.9%, -0.2 [-0.4, -0.0]; hot (513+) (303): 5.5% vs 6.1%, -0.6 [-1.8, +0.5]
- L1 multiple choice, 6,374 test papers: known with the fake title 0.432 against 0.540 with the real one, -10.8 [-12.0, -9.6] points; known with the real title but not the fake one 0.168; with the title hidden 0.200 on the 716 of them in the control subset (real title there 0.587, fake 0.459)

## Qwen3.8-27B

- all (6,374): recall chat 1.8%, bib3 2.9%, gain +1.2 [+0.8, +1.5]
- known (L1) (4,271): recall chat 1.5%, bib3 2.8%, gain +1.3 [+0.9, +1.7]
- hard-known (1,088): recall chat 3.1%, bib3 6.1%, gain +3.1 [+1.9, +4.3]
- cold (0-32) (2,795): recall chat 0.3%, bib3 0.3%, gain -0.1 [-0.2, +0.1]
- mid (33-512) (2,240): recall chat 1.0%, bib3 1.4%, gain +0.4 [+0.1, +0.8]
- hot (513+) (1,339): recall chat 6.3%, bib3 11.2%, gain +4.9 [+3.7, +6.3]
- fake title, chat (variant vs real title, same papers): all (6,374): 0.6% vs 1.8%, -1.2 [-1.4, -0.9]; known (L1) (4,271): 0.6% vs 1.5%, -0.9 [-1.2, -0.6]; hard-known (1,088): 1.3% vs 3.1%, -1.7 [-2.7, -0.9]; cold (0-32) (2,795): 0.1% vs 0.3%, -0.2 [-0.4, -0.1]; mid (33-512) (2,240): 0.5% vs 1.0%, -0.5 [-0.7, -0.2]; hot (513+) (1,339): 1.8% vs 6.3%, -4.4 [-5.6, -3.4]
- fake title, bib3 (variant vs real title, same papers): all (6,374): 1.4% vs 2.9%, -1.5 [-1.9, -1.2]; known (L1) (4,271): 1.4% vs 2.8%, -1.4 [-1.7, -1.0]; hard-known (1,088): 3.1% vs 6.1%, -3.0 [-4.3, -2.0]; cold (0-32) (2,795): 0.1% vs 0.3%, -0.1 [-0.2, -0.0]; mid (33-512) (2,240): 1.0% vs 1.4%, -0.4 [-0.8, -0.1]; hot (513+) (1,339): 4.7% vs 11.2%, -6.4 [-7.8, -5.2]
- paraphrased title, chat (variant vs real title, same papers): all (1,436): 1.3% vs 1.6%, -0.3 [-0.6, -0.1]; known (L1) (951): 1.3% vs 1.6%, -0.3 [-0.6, -0.0]; hard-known (245): 2.0% vs 3.0%, -1.0 [-1.9, -0.1]; cold (0-32) (625): 0.1% vs 0.1%, -0.1 [-0.2, +0.0]; mid (33-512) (508): 0.9% vs 1.0%, -0.2 [-0.4, +0.1]; hot (513+) (303): 4.4% vs 5.6%, -1.2 [-2.6, +0.2]
- paraphrased title, bib3 (variant vs real title, same papers): all (1,436): 2.3% vs 2.5%, -0.2 [-0.6, +0.2]; known (L1) (951): 2.2% vs 2.2%, -0.0 [-0.5, +0.5]; hard-known (245): 5.6% vs 5.0%, +0.6 [-0.7, +2.3]; cold (0-32) (625): 0.2% vs 0.2%, +0.0 [-0.1, +0.2]; mid (33-512) (508): 1.1% vs 1.1%, +0.0 [-0.6, +0.6]; hot (513+) (303): 8.7% vs 9.8%, -1.1 [-2.8, +0.6]
- L1 multiple choice, 6,374 test papers: known with the fake title 0.579 against 0.673 with the real one, -9.4 [-10.4, -8.3] points; known with the real title but not the fake one 0.141; with the title hidden 0.176 on the 716 of them in the control subset (real title there 0.693, fake 0.573)

## Qwen3.8-27B (int4)

- all (6,374): recall chat 1.2%, bib3 2.1%, gain +0.8 [+0.6, +1.1]
- known (L1) (4,271): recall chat 1.0%, bib3 1.9%, gain +1.0 [+0.6, +1.2]
- hard-known (1,088): recall chat 2.0%, bib3 4.3%, gain +2.4 [+1.4, +3.3]
- cold (0-32) (2,795): recall chat 0.2%, bib3 0.2%, gain +0.0 [-0.1, +0.1]
- mid (33-512) (2,240): recall chat 0.6%, bib3 1.1%, gain +0.5 [+0.2, +0.8]
- hot (513+) (1,339): recall chat 4.5%, bib3 7.6%, gain +3.1 [+2.0, +4.3]
- int4 against bf16, chat (6,374 test papers): identical answers 0.106; recall 1.2% vs 1.8%, -0.6 [-0.7, -0.4]
- int4 against bf16, bib3 (6,374 test papers): identical answers 0.062; recall 2.1% vs 2.9%, -0.9 [-1.1, -0.6]
- int4 against bf16, L1 multiple choice (716 test papers of the subset): known 0.714 vs 0.693, same verdict 0.923
- fake title, chat (variant vs real title, same papers): all (6,374): 0.4% vs 1.2%, -0.8 [-1.0, -0.6]; known (L1) (4,271): 0.4% vs 1.0%, -0.6 [-0.8, -0.4]; hard-known (1,088): 0.9% vs 2.0%, -1.0 [-1.6, -0.4]; cold (0-32) (2,795): 0.0% vs 0.2%, -0.2 [-0.3, -0.0]; mid (33-512) (2,240): 0.3% vs 0.6%, -0.3 [-0.5, -0.1]; hot (513+) (1,339): 1.5% vs 4.5%, -3.0 [-4.0, -2.2]
- fake title, bib3 (variant vs real title, same papers): all (6,374): 0.8% vs 2.1%, -1.3 [-1.5, -1.0]; known (L1) (4,271): 0.8% vs 1.9%, -1.1 [-1.4, -0.8]; hard-known (1,088): 2.0% vs 4.3%, -2.3 [-3.1, -1.6]; cold (0-32) (2,795): 0.1% vs 0.2%, -0.1 [-0.2, -0.0]; mid (33-512) (2,240): 0.6% vs 1.1%, -0.5 [-0.8, -0.2]; hot (513+) (1,339): 2.7% vs 7.6%, -4.9 [-6.1, -3.9]
- paraphrased title, chat (variant vs real title, same papers): all (1,436): 0.8% vs 0.8%, -0.1 [-0.3, +0.2]; known (L1) (951): 0.6% vs 0.8%, -0.2 [-0.5, +0.1]; hard-known (245): 1.4% vs 1.8%, -0.3 [-1.2, +0.5]; cold (0-32) (625): 0.2% vs 0.1%, +0.1 [-0.0, +0.2]; mid (33-512) (508): 0.2% vs 0.2%, +0.0 [-0.2, +0.3]; hot (513+) (303): 2.9% vs 3.5%, -0.6 [-1.7, +0.6]
- paraphrased title, bib3 (variant vs real title, same papers): all (1,436): 1.4% vs 2.0%, -0.6 [-1.1, -0.2]; known (L1) (951): 1.4% vs 1.9%, -0.5 [-1.0, -0.1]; hard-known (245): 3.5% vs 4.7%, -1.2 [-2.6, +0.1]; cold (0-32) (625): 0.1% vs 0.1%, +0.1 [-0.0, +0.2]; mid (33-512) (508): 0.8% vs 1.1%, -0.4 [-1.0, +0.2]; hot (513+) (303): 5.1% vs 7.6%, -2.5 [-4.3, -1.0]
- L1 multiple choice, 716 test papers: known with the fake title 0.605 against 0.714 with the real one, -10.9 [-14.0, -8.0] points; known with the real title but not the fake one 0.151; with the title hidden 0.173 on the 716 of them in the control subset (real title there 0.714, fake 0.605)

