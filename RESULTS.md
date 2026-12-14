# Generate-then-select: results so far

Minyan Xu, CS 7980 "Enhancing Memory of LLMs". Runs of 2026-10-26. All numbers come from
`data/outputs/` and the scripts in `tools/`; nothing here is estimated.

## Setup

- **Model.** Qwen3-32B in bf16 (the paper's precision), thinking off unless stated, vLLM 0.32.0 on a Colab
  RTX PRO 6000 (96 GB).
- **Data.** The 9,108 papers of Zhong et al. (EMNLP 2026), 8 fields x 13 citation bins.
- **Open question.** The paper's own Qwen3-32B prompt. "Default answer" = greedy. Sampling = 50 answers per
  paper at T = 1.0, no top-p or top-k truncation, max 96 tokens.
- **Scoring.** The paper's matcher. It reproduces all 9,108 shipped (M, H, U) scores exactly, with
  nameparser 1.1.3 pinned. HR2 = (H+U)/(M+H+U).
- **Recognition labels.** Built with the team's rules on our data:
  - recalled: default HR2 <= 0.5;
  - otherwise known / notsure / unknown: the true list is chosen in >= 3 / 2 / <= 1 of the 4 cyclic option
    orders of a multiple-choice test.

  All option names are rendered "F. Lastname". The answer is read from the first token's log-probabilities.
- **Split.** For anything tuned: 30% tune (2,734 papers) / 70% test (6,374), stratified by field x citation
  bin. Test is scored once.

## 1. The default answers reproduce the paper

| | ours | paper's run |
|---|---|---|
| true authors named (all 9,108 papers) | 1,211 | 1,202 |
| papers with HR2 <= 0.5 | 222 | 222 |
| mean HR2 | 0.9691 | 0.9691 |

52.4% of answers are identical strings. The rest differ because greedy decoding of invented names is
sensitive to small numerical differences between HF transformers and vLLM.

## 2. Recognition tests leak, and harder distractors cut "known" sharply

Share of papers whose true list is chosen in >= 3 of 4 orders. Independent guessing would give about 5%.

| distractors | standard | title hidden | title swapped |
|---|---|---|---|
| real teams, same field and author count | 0.703 | 0.238 | 0.157 |
| same, published within +-2 years | 0.668 | 0.176 | 0.158 |
| the model's own most frequent wrong lists | 0.412 | 0.252 | 0.155 |

The controls use 1,023 papers (up to 10 per field x bin). Three findings:

- **The false-positive floor is about 16%, not 5%.** The title-swapped control stays at about 0.16 because the
  model prefers some lists consistently across orders. Labels should be read against this control.
- **Most of the title-hidden excess is a year cue.** Matching distractor years (+-2) lowers it from 0.238 to
  0.176, close to the floor, while the standard condition barely moves (0.703 to 0.668).
- **The model's own wrong answers are much harder distractors.** Of the 6,179 papers that are known under real
  teams, 3,344 stay known, 826 become notsure and 2,009 become unknown. Only 82 move the other way.

## 3. Sampling reaches far more true authors than the default answer

"Reachable" means a true author the default answer misses but at least one of the 50 samples names. "Net" means
after subtracting a chance baseline: the same count for the authors of the 3 most similar titles in the field,
measured against this paper's samples. A random same-field, same-bin baseline is smaller still.

| papers | named by default | reachable | net of topic baseline [95% CI] |
|---|---|---|---|
| all 9,108 | 13.3 | 58.5 | 48.4 [46.2, 50.7] |
| known (6,179) | 11.4 | 75.2 | 64.5 [61.8, 67.6] |
| unknown (1,783) | 1.3 | 21.8 | 12.9 [10.1, 15.9] |

All counts are true authors per 100 papers.

- **Reach rises steadily with citations.** Net of the topic baseline it is 11.5 [7.5, 15.4] per 100 papers at
  0-2 citations and 139 at 4097+.
- **Per true author, coverage@50 rises from 0.069 to 0.635**, while the topic baseline stays at 0.02-0.03.
- **Known papers have five times the net reach of unknown ones** (64.5 vs 12.9). So the recognition label does
  carry signal about what sampling can recover.
- **Sampling reaches later authors as well as first authors.** 19.2% of both appear in at least one sample.
  The default answer names first authors more often (4.7% vs 3.2%).
- **The finding does not depend on the sampling settings.** On the 1,023-paper subset, with Qwen's recommended
  settings (T = 0.7, top-p 0.8, top-k 20):

  | settings | coverage@10 | coverage@50 | topic baseline @50 |
  |---|---|---|---|
  | T = 1.0, untruncated | 0.131 | 0.248 | 0.019 |
  | T = 0.7, top-p 0.8, top-k 20 | 0.136 | 0.213 | 0.013 |

  Truncation helps slightly at small k but saturates earlier.

## 4. Selection: frequency is the signal; self-judgement adds little

**P(True), one candidate at a time** ("Is X an author of ...? Yes/No"), on each paper's 10 most frequent sampled
names. It separates true from false candidates worse than the sample count does:

| score | pairwise AUC within paper | top-1 is a true author (papers whose top 10 hold one) |
|---|---|---|
| sample count | 0.740 | 0.427 |
| P(True) | 0.606 | 0.313 |

**Joint multiple choice over the top 4 candidates plus "E: none of these".**

- When a true author is among the four, the model picks one 58.9% of the time, against 55.9% for picking the most
  frequent candidate: +3.0 points [+0.2, +5.8] (1,391 papers, paired by paper).
- When none is, it answers E only 30.2% of the time.

**Frequency rules, tuned on tune and scored on test** (6,374 papers):

| method | tokens / paper | mean HR2 | HR2 <= 0.5 | true / 100 | false names / 100 |
|---|---|---|---|---|---|
| default answer | 33 | 0.9687 | 2.5% | 13.4 | 516 |
| thinking mode (CoT), 1 answer | 646 | 0.9577 | 3.5% | 15.4 | 331 |
| names in >= 3 of the first 20 samples | 645 | 0.9599 | 3.1% | 18.6 | 155 |
| names in >= 7 of 50 samples | 1,610 | 0.9585 | 3.4% | 17.2 | 101 |
| same, minus 0.5 x field background count | 1,610 | 0.9582 | 3.4% | 17.7 | 104 |

For CoT, 10.9% of answers are explicit refusals, counted as no answer, and 0.6% hit the 3,500-token limit.
The background correction, a PMI-like discount for names the model gives for many papers of the field, adds
almost nothing beyond frequency.

**Paired differences on test** (95% bootstrap over papers):

| comparison | mean HR2 | true / 100 | false / 100 |
|---|---|---|---|
| CoT - default | -0.011 [-0.014, -0.008] | +2.1 [+0.9, +3.2] | -185 [-231, -128] |
| 20 samples + frequency - default | -0.009 [-0.011, -0.007] | +5.2 [+4.1, +6.3] | -361 [-373, -351] |
| 20 samples + frequency - CoT (equal tokens) | +0.002 [-0.001, +0.005] | +3.2 [+1.9, +4.4] | -176 [-233, -131] |

At equal compute, selecting by frequency from 20 ordinary samples ties thinking mode on mean HR2. It names about
20% more true authors and half as many invented names.

**Compute curve** (first k samples, threshold tuned per k):

| k | 1 | 3 | 5 | 10 | 20 | 30 | 50 |
|---|---|---|---|---|---|---|---|
| mean HR2 | 0.978 | 0.977 | 0.970 | 0.963 | 0.960 | 0.958 | 0.959 |

Frequency selection beats the default answer (0.969) from about 10 samples (320 tokens) and flattens after 20-30.

## What this means for the track

1. **Measurement.** The team's "known" label is inflated by option cues.
   - Year-matched real teams and the title-swapped floor (about 16%) are the fair reference.
   - With the model's own wrong answers as distractors, a third of "known" papers drop out.
   - Session 3 (sections 6-7):
     - AUC over the four orders has no false-positive floor, so report it with the count rule.
     - Single cues cost little: topic 5 points, year 3.5, prominence 2.
     - What is hard is the exact team. Known falls to 36% when one co-author is swapped for a real
       collaborator (L4) and to 41% against the model's own wrong lists (L5).
     - Of the 6,179 papers known at L1, 3,019 also pass the catch trials, and 1,568 are known at every level.
     - The release's collaborator-swap design leaks (title-swapped control 0.41). Use a shared slot.
2. **Failure split.** At k = 50, 2,625 of the 6,179 known papers (42%) have a true author that the default
   answer misses but some sample names. Coverage keeps growing with k, so "never generated at k = 50" overstates
   what is unreachable.
3. **Method.** Frequency is the selector to beat.
   - Single-candidate P(True) is worse than frequency.
   - Joint choice among candidates is slightly better (+3 points).
   - A PMI-style background discount adds nothing.
   - Against thinking mode, frequency selection over ordinary samples ties at equal tokens on HR2 and wins on
     true and false names. Self-consistency over thinking answers is the strongest HR2 option at higher budgets.
   - Session 3: scoring each candidate in the authors-to-title direction is the one addition that helps
     frequency (+2.8 AUC points, +4 points top-1). Likelihood PMI and P(True) do not help it.
   - Against its own wrong lists, the model's likelihood fails (AUC 0.57) while its choice does not (0.71).
     Selection carries information beyond generation.

## Caveats

- Coverage is a ceiling ("in the pool"), not a method result. Selection recovers only part of it.
- The topic-matched baseline removes what knowing who works on a topic predicts. It cannot rule out that some
  "reachable" names come from author-topic association rather than memory of the paper.
- Labels are ours, built with the team's rules. They are not Hana's labels; her files were not available.
- One model and one task. Thinking mode was run once per paper at Qwen's recommended settings.

## 5. Deep-dive on the 1,023-paper subset

Up to 10 papers per field x citation bin. This subset over-weights the rare high-citation bins, so its levels
are better than the full sample's; compare rows within this section only.

**Coverage keeps growing past 50 samples.** Share of true authors named by at least one of k answers:

| answers | k | tokens / paper | true | topic baseline | net |
|---|---|---|---|---|---|
| ordinary samples | 20 | 643 | 0.172 | 0.010 | 0.162 |
| ordinary samples | 50 | 1,606 | 0.241 | 0.019 | 0.222 |
| ordinary samples | 100 | 3,213 | 0.299 | 0.029 | 0.270 |
| ordinary samples | 200 | 6,425 | 0.358 | 0.045 | 0.314 |
| thinking (CoT) answers | 1 | 634 | 0.066 | 0.001 | 0.065 |
| thinking (CoT) answers | 5 | 3,169 | 0.135 | 0.002 | 0.133 |

- **"Unreachable" depends on k.** Each doubling of samples adds about six points of net coverage, so many
  authors unreached at 50 samples are improbable rather than absent. Failure splits must state k.
- **Per token, ordinary samples reach about 2.5x more true authors than thinking answers.** Thinking answers
  are individually more accurate but cost about 20 ordinary samples each.
- The 200-sample run reproduces the 50-sample estimate at k = 50 (0.241 vs 0.248).

**Selection at about 3,200 tokens per paper** (716 subset test papers; thresholds from the subset's tune papers):

| method | mean HR2 | HR2 <= 0.5 | true / 100 | false / 100 |
|---|---|---|---|---|
| 5 CoT answers, names in >= 2 | 0.913 | 7.3% | 30.0 | 124 |
| 100 ordinary samples, names in >= 9 | 0.929 | 5.5% | 35.5 | 212 |
| paired difference [95% CI] | -0.016 [-0.028, -0.005] | | -5.4 [-9.2, -1.8] | -88 [-112, -65] |

**At this budget there is a real trade-off.**

- Self-consistency over thinking answers has the better mean HR2 and invents fewer names.
- Frequency over ordinary samples names more true authors.
- At about 650 tokens (section 4) the two are tied on HR2, and ordinary samples win on true and false names.

## 6. Session 3: the whole recognition ladder, catch trials and yes/no (2026-10-28)

**Protocol.** Same model and protocol as before: four cyclic orders, every option shown as "F. Lastname", and
the answer read from the first token's log-probabilities. Every level is asked on all 9,108 papers, with both
controls on the 1,023-paper subset.

**New this session.**
- **Pairwise AUC per level.** The true list's letter probability, averaged over the four orders, against each
  wrong list's.
- **Author data from the Semantic Scholar API.** The sample's paper ids are Semantic Scholar ids, so authors
  resolve exactly (tools/fetch_s2.py). Two things were fetched:
  - each author's h-index, used for team prominence;
  - the co-authors of each first author on up to 20 of their other papers, closest in year.

**The ladder.** Each cell gives the share of papers right in >= 3 of 4 orders, then the AUC. Guessing gives
0.05 and 0.5.

| level | wrong options | standard | title hidden | title swapped |
|---|---|---|---|---|
| L0 | random names from the paper's field (the first test's design) | 0.737 / 0.911 | 0.373 / 0.702 | 0.175 / 0.516 |
| L1 | real teams of the field, same size (the team test) | 0.703 / 0.896 | 0.238 / 0.605 | 0.157 / 0.507 |
| L2 | L1, published within +-2 years | 0.668 / 0.877 | 0.176 / 0.537 | 0.158 / 0.525 |
| L3 | L2, teams of matched prominence (best-known member's h-index) | 0.649 / 0.864 | 0.179 / 0.538 | 0.164 / 0.504 |
| L3t | real teams of the 3 most similar titles, any year | 0.652 / 0.876 | 0.242 / 0.617 | 0.160 / 0.537 |
| L4 | the true list with one co-author replaced by a real collaborator of the first author, the same slot in all three | 0.358 / 0.714 | 0.167 / 0.633 | 0.147 / 0.563 |
| L4r | the same, with a slot drawn per option (the release's design) | 0.646 / 0.875 | 0.510 / 0.843 | 0.406 / 0.765 |
| L5 | the model's own most frequent wrong lists | 0.412 / 0.709 | 0.252 / 0.610 | 0.155 / 0.503 |

- **AUC has no 16% floor.**
  - With another paper's title, AUC is 0.50-0.54 at every level except L4 and L4r.
  - Under the same control, >= 3 of 4 stays at 0.15-0.18.
  - The model prefers some options in every order. That preference inflates the count rule; averaging over the
    four orders cancels it.
- **Each surface cue costs little.** These are the drops in >= 3 of 4:

  | cue | levels compared | points |
  |---|---|---|
  | topic | L1 to L3t | 5.1 |
  | year | L1 to L2 | 3.5 |
  | prominence, on top of the year | L2 to L3 | 1.9 |

  Random names leak the most: with the title hidden, 0.373 of papers still pass (AUC 0.70).
- **The team itself is what is hard.**
  - Swapping one co-author for a real collaborator (L4) cuts "known" to 36%.
  - The model's own wrong lists (L5) cut it to 41%.
  - Even at 4097+ citations, L4 is only 0.72.
- **The release's collaborator swap leaks.**
  - With a slot drawn per option (L4r), the true list is the one whose every name recurs in other options. The
    model can find it without knowing the paper.
  - So the title-swapped control reaches 0.406 (AUC 0.765).
  - Putting all three swaps in one slot (L4) removes this: 0.147.
- **L3 matched prominence but not topic.**
  - Prominence matched well: the gap between the true team's and the donor team's best-known member, in
    log(1 + h-index), has a median of 0.16 for L3 donors and 0.72 for L1 donors.
  - Topic barely matched: donor title similarity (TF-IDF) averages 0.016 against 0.006 for L1.
  - Within the sample, the year and team-size constraints leave few topical neighbours. L3t drops those
    constraints and reaches a similarity of 0.164.
- **Where L4's names come from.** 77.6% of the swapped-in names are real collaborators, and 75.6% of papers have
  all three. The rest are random field names, which may explain L4's slightly raised controls.
- Details are in data/outputs/g4_bf16/analysis/session3_summary.md and session3_items.md.

**Hard-known.** These are papers known at every level: L1, L2, L3, L3t, L4 and L5.
- They number 1,568 (17.2%), a quarter of the 6,179 papers known at L1.
- By citation bin, the share is:

  | citations | 0-2 | 65-128 | 513-1024 | 1025 and up |
  |---|---|---|---|---|
  | hard-known | 0.067 | 0.151 | 0.330 | about 0.41 |

  L4 caps it at the top.

**Reliability check.** Recalled papers (HR2 <= 0.5) should almost all be recognised. Of the 222, the number not
recognised is 1 at L1, 21 at L5 and 33 at L4.

**Catch trials.** These use the L1 distractors, with "None of the above" as one of the four options, asked in
all four orders.

| | true list chosen | None chosen | a wrong list chosen |
|---|---|---|---|
| true list present | 0.581 | 0.367 | 0.051 |
| true list removed | | 0.721 | 0.279 |

- **Offering "None" lowers hits** from 0.756 to 0.581 per question. When the true list is present, the model
  rejects it 37% of the time.
- **Per paper (>= 3 of 4 orders), most known papers fail one of the two tests.** Of the 6,179 papers known at L1:
  - 65.4% pick the true list when it is present;
  - 78.9% pick None when it is removed;
  - 48.9% do both.

  For comparison, 78.4% of recalled papers do both, and 0.2% of unknown ones.
- **Doing both rises with citations,** from 0.13 at 0-2 to 0.84 at 4097+.

**Yes/no, one list at a time.** The answer counts as Yes when P(Yes) > P(No).

| lists | hit rate | false-alarm rate | d' | c | AUC |
|---|---|---|---|---|---|
| L1 | 0.388 | 0.107 | 0.96 | 0.76 | 0.793 |
| L4r | 0.388 | 0.303 | 0.23 | 0.40 | 0.632 |
| L5 | 0.389 | 0.270 | 0.33 | 0.45 | 0.617 |

- **The model is conservative.** It says Yes to only 39% of true lists (c > 0).
- **Discrimination is weaker than in joint multiple choice on the same lists:**

  | lists | yes/no AUC | joint multiple choice AUC |
  |---|---|---|
  | L1 | 0.793 | 0.896 |
  | L5 | 0.617 | 0.709 |

  Seeing the options side by side helps.
- **GPT-4o was not replicated.** The proposal's GPT-4o replication of the first test needs an OpenAI API key,
  which this project does not have.

**Likelihood, the third format.** Each option list is scored as the answer to the open question (teacher-forced
log P(list | prompt), the same "F. Lastname" lists). Each AUC compares the true list with the three wrong ones
within a paper. The PMI subtracts the same list's log-probability with the title hidden.

| lists | log P(list \| title) | per token | PMI | joint multiple choice |
|---|---|---|---|---|
| L1 | 0.815 | 0.814 | 0.877 | 0.896 |
| L5 | 0.566 | 0.584 | 0.574 | 0.709 |

- **Against other papers' teams (L1), the PMI nearly matches multiple choice.**
- **Against the model's own wrong lists (L5), likelihood fails.**
  - Those lists were sampled from the model, so they are likely by construction.
  - At 0-2 citations the PMI AUC is 0.41: below chance.
- **Choosing does better than likelihood here** (0.709 vs 0.574). Recognition carries information that generation
  probability lacks, which is the premise of generate-then-select.

## 7. Session 3: likelihood scores for selection

**Candidates.** The same top-10 sampled candidates as P(True): 90,745 candidates on 9,108 papers.

**Three new scores, all teacher-forced:**
- **log P(a | title):** the candidate, in the form the model writes it most often, as the answer to "Name one
  author of the paper titled ...".
- **PMI:** the same, minus the answer's log-probability without the title (the name's prior).
- **Authors to title:** log P(title | a) after a reference-list entry, "Shi, P. et al. (2014).". Subtracting
  log P(title) after "Anonymous (2014)." is constant within a paper, so it changes no ranking there.

**Results on the test split (6,374 papers).** AUC is pooled within papers. Top-1 is the share of papers with a
true candidate whose top-scored candidate is true.

| score | AUC | top-1 true |
|---|---|---|
| sample count (of 50) | 0.744 | 0.433 |
| P(True) | 0.603 | 0.304 |
| log P(a \| title) | 0.690 | 0.382 |
| log P(a), no title | 0.552 | 0.200 |
| PMI | 0.598 | 0.221 |
| authors to title, log P(title \| a) | 0.640 | 0.383 |
| count + PMI (logistic regression fitted on tune) | 0.749 | 0.434 |
| count + P(True) | 0.755 | 0.433 |
| count + authors to title | 0.773 | 0.473 |
| all four | 0.771 | 0.473 |

**Paired bootstrap over test papers, against the count alone:**

| combination | AUC | top-1 (points) |
|---|---|---|
| count + authors to title | +0.028 [+0.022, +0.035] | +4.1 [+2.3, +5.9] |
| count + P(True) | +0.011 [+0.007, +0.015] | 0.0 [-0.8, +0.8] |
| count + PMI | +0.005 [+0.001, +0.010] | +0.1 [-1.0, +1.2] |

**At a fixed budget.** Every score keeps the same 7,328 test names that the ">= 7 of 50" rule keeps, ranked across
all papers' top-10 candidates.

| score | true / 100 papers | false / 100 papers |
|---|---|---|
| sample count | 17.0 | 97.9 |
| count + authors to title | 18.1 | 96.8 |
| all four | 18.4 | 96.6 |
| P(True) alone | 7.2 | 107.7 |
| PMI alone | 6.0 | 109.0 |

- **Frequency is still the best single score.**
- **The name's prior is signal, not noise.**
  - Even without the title, real authors are likelier names (AUC 0.552).
  - So removing the prior (PMI, 0.598) does worse than keeping it (0.690).
- **The authors-to-title direction is the one score that adds to frequency.**
  - It adds 2.8 AUC points and 4 points of top-1.
  - At the same budget it keeps about 1.1 to 1.4 more true names per 100 papers.
  - This fits the proposal's reversal-curse motivation: a reference list stores "authors (year). title", and the
    model checks the fact more easily in that direction.

## 8. In the team's unit: recall = 1 - HR2 (2026-11-17, no new generation)

Hana's update reports every method as recall = 1 - mean HR2, in points, against the model's own default
answer, on all papers and on known papers. Her split and labels are not available, so these numbers use our
split v1 (rules tuned on tune, scored once on test) and our labels. `tools/team_metric.py` writes
`data/outputs/g4_bf16/analysis/team_metric.md`.

**Test papers** (gain over the default answer on the same papers, 95% paired bootstrap):

| method | all (6,374) | known, L1 (4,271) | false names / 100 papers (all) |
|---|---|---|---|
| default answer | 3.1 | 1.5 | 516 |
| most frequent of 50 sampled lists | +0.5 [+0.2, +0.7] | +1.0 [+0.7, +1.3] | 493 |
| names in >= 7 of 50 samples | +1.0 [+0.8, +1.2] | +1.9 [+1.6, +2.2] | 101 |
| count + authors-to-title, p >= 0.1, top name always kept | +1.6 [+1.3, +1.8] | +2.6 [+2.3, +2.9] | 113 |
| the same probabilities, expected-score rule | +1.9 [+1.6, +2.1] | +2.9 [+2.6, +3.2] | 423 |
| thinking mode (CoT), 1 answer | +1.1 [+0.8, +1.4] | +2.3 [+1.9, +2.7] | 331 |
| best of 50 samples, picked with the answer key | +7.6 | +10.2 | 438 |
| every true name in the 50-sample pool | +16.0 | +20.5 | 0 |

- **On Hana's slides** (her split and labels, not these papers): gen-select +1.3 on all test papers and +2.6 on
  known ones (1.5 to 4.1); BiPO at layer 24 +0.8 and +2.9 on tune; CAA +0.1 and +0.2. Our known baseline is
  also 1.5.
- **Count + authors-to-title matches the best steering result on known papers** (+2.6), with 78% fewer
  invented names than the default answer.
- **The metric rewards listing more names when unsure.** With no true author named, HR2 is 1 whatever else is
  listed, so a rule that keeps more low-probability names gains recall: the expected-score rule adds 0.3 points
  and four times the invented names. Report false names next to recall.
- **Selection is far from its ceiling.** The best single sampled list (picked with the answer key) would reach
  10.8% on all test papers, and choosing exactly the true names in the pool 19.1%; the best rule reaches 4.7-5.0%.
- **Gains rise with citations** (all test papers, count + authors-to-title): +0.5 [+0.3, +0.7] at 0-32
  citations, +1.4 [+1.0, +1.8] at 33-512, +4.2 [+3.3, +5.1] at 513+.
- **Stricter labels give larger gains**: +4.1 on known papers that pass both catch checks (2,108), +6.3 on
  hard-known ones (1,088), +7.5 on hard-known papers that pass both catch checks (739).

**The samples hold no further selection signal** (`tools/selection_features.py`). Six free features of each
candidate, from the same 50 samples (share named first, mean position, consistency of the written form,
co-occurrence with the other frequent names, list length, named by the default answer), add nothing to count +
authors-to-title: pooled AUC 0.774 vs 0.773 (+0.001 [-0.001, +0.004]), end-to-end recall 4.66% vs 4.70%.
What the count does not already capture needs new evidence from another query, as the authors-to-title check is.

## 9. Session 4: how the question is asked (2026-11-18, control subset)

**The worry.** Every number above comes from one prompt, the paper's chat question. If the model names more
true authors when asked another way, the gap between its default answer and its samples may belong to that
prompt rather than to the model's memory.

**What we did.** We asked the same question in other formats on the 1,023-paper control subset (307 tune, 716
test). Each format got one greedy answer and 50 samples at T = 1, on G4 with vLLM 0.32.0 as before
(`colab/session4.py`; `tools/analyze_session4.py` writes `data/outputs/s4/analysis/session4_summary.md`).
- **chat0**: the paper's prompt (sessions 1-2).
- **chat3**: the same chat after three example questions answered with their true authors.
- **list3**: raw text shaped like a publication list. Three "Title / Year / Authors" records come first, then
  the paper's title and year; the model completes the line after "Authors:".
- **bib0**: raw text, one BibTeX entry with the title and year; the model completes `author = {`.
- **bib3**: the same entry after three complete entries for the example papers. We added it after the first
  greedy answers to bib0 came out as `<NAME> and <NAME> and ...`.

The three example papers are tune papers outside the subset and are left out everywhere. The subset
over-weights the rare high-citation strata, so compare formats with each other, not with the levels in
sections 1-8. Two more arms start the listing's answer with one name: the true first author (a cue, a
measurement only) or the selector's top candidate (an anchor, a method). Generation took 51 minutes on G4;
the session cost 12.4 compute units, with setup and idle time.

**One greedy answer per format** (all 1,023 papers; gains paired against chat0):

| format | recall % | gain | true names / 100 | false names / 100 | answers with `<NAME>` |
|---|---|---|---|---|---|
| chat0 | 5.6 | | 21.3 | 498 | 0 |
| chat3 | 6.3 | +0.7 [-0.2, +1.6] | 22.7 | 487 | 0 |
| list3 | 7.9 | +2.3 [+1.2, +3.5] | 24.8 | 307 | 0 |
| bib0 | 8.2 | +2.7 [+1.3, +4.0] | 29.7 | 1,149 | 52% |
| bib3 | 9.2 | +3.6 [+2.3, +4.9] | 34.1 | 420 | 0 |

- **BibTeX with three examples names 60% more true authors than the paper's prompt, in one greedy answer**
  (+12.8 per 100 papers [+7.5, +18.4]), and invents fewer.
- The gain is in well-cited papers. bib3 against chat0: +0.3 [-0.3, +1.0] at 0-32 citations, +1.6 [-0.0, +3.4]
  at 33-512, and +10.1 [+5.9, +14.1] at 513+.
- **Without examples, half the BibTeX answers are `<NAME>` placeholders.** The model has seen anonymized
  BibTeX in training. It still names more true authors than the chat prompt (+8.4 per 100 [+3.2, +14.0]).
- The listing gains mostly by giving shorter answers (2.9 names per answer against 5.2; 307 false names per 100
  papers against 498), not by naming more true authors (+3.5 [-1.0, +7.9]).
- Three examples in the chat change nothing.

**Within each format: one greedy answer vs 50 samples with the best selector** (716 test papers). The selector
is count + authors-to-title, fitted per format on the subset's tune papers, with theta tuned there:

| format | greedy | selected | gain from selection | true / 100, greedy -> selected | false / 100, greedy -> selected |
|---|---|---|---|---|---|
| chat0 | 5.7 | 7.7 | +2.0 [+1.1, +2.9] | 22.9 -> 28.9 | 507 -> 121 |
| chat3 | 6.3 | 7.4 | +1.2 [+0.4, +2.0] | 23.7 -> 31.8 | 495 -> 186 |
| list3 | 8.1 | 8.5 | +0.4 [-0.5, +1.4] | 24.3 -> 23.7 | 313 -> 100 |
| bib3 | 9.3 | 9.4 | +0.1 [-0.8, +0.9] | 35.6 -> 32.4 | 428 -> 104 |

- **In the best format, sampling and selection no longer raise recall.** bib3's single greedy answer beats
  chat0's best selection over 50 samples by +1.6 [+0.1, +3.2], for 1/50 of the sampling cost. In bib3,
  selection still cuts invented names by three quarters at the same recall.
- With selection in both, bib3 beats chat0 by +1.6 [+0.3, +2.9]; with the plain count rule, +1.4 [+0.0, +2.7].
- **bib3's samples also reach more true authors**: coverage@50 is 26.2% (24.8% net of the topic baseline),
  against 24.7% (22.8%) for chat0, with 28% fewer tokens. The listing's shorter samples reach fewer (18.5%).
- The authors-to-title check separates true from false candidates in every format: AUC 0.70-0.73 alone, and
  0.86-0.91 together with the count.
- Mixing formats helps a little: 25 list3 + 25 bib3 samples reach 9.3% with the count rule, against 8.5% for 50
  bib3 samples (count rule only, no interval).

**Cue and anchors:**
- **Given the true first author** (832 papers with two or more authors), the listing's greedy continuation names
  15.2% of the co-authors, against 6.8% without the cue. Any of 50 cued samples names 31.0% of them, against
  20.0%. One true name more than doubles what the greedy answer recalls of the rest of the team, so much of this
  memory is associative.
- **Anchors do not help.**
  - When the selector's top candidate is a true author (126 of 997 papers), the continuations name the other
    authors no more often than unanchored samples (any of 50: 54.8% vs 52.5% for list3, 56.9% vs 60.4% for chat0).
  - When it is not (871 papers), they name them less often (7.3% vs 12.8%; 9.2% vs 15.5%). A wrong first name
    pulls the rest of the list away.
  - Adding 50 anchored samples to 50 chat0 samples beats 100 chat0 samples by 1.0 point, but only because the
    anchor appears in all 50 anchored samples, so the count rule always keeps it. Gated versions gain nothing.

**What it means.**
- The model's memory of authors is easier to reach than the paper's prompt shows. Asked in the shape the
  title-author pairs take in pretraining text, a .bib file, it names 60% more true authors at once.
- Sampling and selection on the chat prompt recover part of the same knowledge. In the BibTeX format the single
  answer already holds it, and selection is left with one job: dropping invented names.
- For the track: a method that beats the chat prompt's default answer should also be compared with the best
  format's default answer, which costs nothing extra.

**On every paper** (greedy answers only, 9,105 papers; 2026-11-18, 18 minutes of G4; `session4_full_greedy()`,
`tools/analyze_session4_full.py`, `data/outputs/s4all/analysis/session4_full.md`). The subset over-weights
well-cited papers, so this is the test that counts. Recall = 1 - HR2 on the test split, in the team's unit,
next to the sampling methods of section 8:

| method | all test (6,374) | known, L1 (4,271) | hard-known (1,088) | true / 100 (all) | false / 100 (all) |
|---|---|---|---|---|---|
| default answer, chat prompt | 3.1 | 1.5 | 2.8 | 13.4 | 516 |
| default answer, BibTeX + 3 examples | +2.5 [+2.0, +2.9] | +4.6 [+4.0, +5.1] | +11.1 [+9.4, +12.8] | 22.4 | 436 |
| default answer, listing + 3 examples | +1.1 [+0.8, +1.4] | +2.2 [+1.8, +2.6] | | 13.8 | 322 |
| default answer, chat + 3 examples | +0.3 [+0.1, +0.6] | +1.2 [+0.8, +1.5] | | 14.6 | 490 |
| default answer, BibTeX, no example | +1.8 [+1.3, +2.2] | +3.5 [+2.9, +4.0] | | 18.3 | 1,212 |
| 50 chat samples, count + authors-to-title | +1.6 [+1.3, +1.8] | +2.6 [+2.3, +2.9] | +6.3 [+5.2, +7.3] | 16.1 | 113 |
| the same, expected-score rule | +1.9 [+1.6, +2.1] | +2.9 [+2.6, +3.2] | | 21.6 | 423 |
| thinking mode, 1 answer | +1.1 [+0.8, +1.4] | +2.3 [+1.9, +2.7] | +6.3 [+5.0, +7.6] | 15.4 | 331 |

- **One BibTeX answer beats every sampling method on the chat prompt.** Paired against count + authors-to-title
  over 50 samples, it is +0.9 [+0.5, +1.3] on all test papers, +2.0 [+1.4, +2.5] on known ones and +4.8 [+3.1,
  +6.5] on hard-known ones. Against the expected-score rule it is +0.6 [+0.2, +1.0], and against thinking mode
  +1.4 [+1.0, +1.8].
- **It quadruples recall on known papers** (1.5% to 6.1%), with 2.4 times as many true names (27.4 against
  11.3 per 100 papers). On hard-known papers recall rises fivefold (2.8% to 13.9%).
- **It invents fewer names than the default answer** (436 against 516 per 100), but more than the threshold
  selector (113), which remains the low-invention option.
- **The gain grows with citations**, as in the subset: +0.3 [+0.1, +0.5] at 0-32 citations, +2.0 [+1.4, +2.6] at
  33-512 and +7.8 [+6.1, +9.6] at 513+. The count + authors-to-title selector gives +0.5, +1.4 and +4.2.
- **By citation bin** (paper Figure `fig:formats`, `tools/paper_figures.py formats`,
  `data/outputs/s4all/analysis/formats_by_bin.csv`): below 65 citations every method recalls at most 2.3% and
  BibTeX does not differ from the selector in any bin. From 1,025 citations up, BibTeX beats the selector in every
  bin: +4.7 [+2.0, +7.6] (1025-2048, 466 test papers), +5.6 [+0.7, +10.3] (2049-4096, 229) and +12.0 [+3.9, +19.9]
  (4097+, 84), where it recalls 51.6% against 39.6% (default answer 33.4%).
- 54% of the plain BibTeX answers are `<NAME>` placeholders, as in the subset.
- On Hana's slides (her split and labels): gen-select +1.3 and +2.6, BiPO +0.8 and +2.9 (tune), CAA +0.1 and +0.2.
  The BibTeX question is a black-box baseline that every track should report.

## 10. Session 5: deeper checks (2026-11-23 to 2026-12-07)

Seven questions, on top of sessions 1-4:
A. Is what the model "knows" memory of the paper, or knowledge of who works on its topic? (fake titles)
B. Since one true name brings back much of the team, does asking for the first author first help? (decomposition)
C. Does the model's hidden state mark which of its sampled names are true? (a linear probe)
D. Do the findings hold on newer open models, and does exposure in pretraining text predict recall better than
   citations?
E. Does bib3's result depend on its three hand-picked example papers? (at the end of this section)
F. Does the BibTeX gain hold when the entry is asked for inside the chat, the only way to ask Gemma 4? (at the end)
G. Does the raw BibTeX gain show on another model family, asked of Gemma 4's pretrained checkpoint, and is it the
   BibTeX form or the checkpoint? (at the end)
And checks that need no new generation (below, and after part C). Code: src/gts/variants.py, src/gts/decompose.py,
colab/session5*.py, tools/analyze_session5*.py, tools/analyze_exposure.py; outputs in data/outputs/s5/.

**Agreement across question formats (no new generation; `tools/analyze_session5_agree.py`,
`data/outputs/s5/analysis/agree.md`).** Every paper already has one greedy answer in five formats (the chat
prompt, chat with examples, listing, BibTeX, BibTeX with examples). The question: when several formats name the
same person, is that person more often a true author? Example: if the chat answer, the listing and the BibTeX
entry all name "X. He" for a paper, that name gets 3 votes.

| names named by ... formats | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| share that are true authors (test) | 1.5% | 7.7% | 17.3% | 47.4% | 64.2% |
| names | 78,561 | 8,257 | 1,785 | 529 | 274 |

- Keeping the names that at least 2 of the 5 formats agree on gives the same recall as the best single answer
  (5.5% against 5.6% for bib3 on the 6,374 test papers; -0.1 [-0.4, +0.3]) with a third of the invented names
  (149 against 436 per 100 papers).
- Against the best selector over 50 chat samples (count + authors-to-title, 4.7%, 113 invented names per 100) it is
  +0.8 [+0.5, +1.2] on all test papers, +1.1 [+0.7, +1.6] on known ones, +3.0 [+1.7, +4.3] on hard-known ones and
  +3.9 [+2.6, +5.1] at 513+ citations, for 5 greedy answers instead of 50 samples plus a scoring pass.
- Adding to bib3's answer the names that 3 or more formats agree on gives a small further gain: +0.4 [+0.2, +0.5]
  over bib3 alone (+1.1 [+0.6, +1.5] at 513+ citations), +1.3 [+0.9, +1.7] over the sampling selector.
- Meaning: different ways of asking make different mistakes, and their agreement is a free, strong selection
  signal. The k of each rule was chosen on the tune split.

**"Never generated" depends on the budget (no new generation; `tools/analyze_session5_reach_k.py`,
`data/outputs/s5/analysis/reach_by_k.md`).** The question: if a true author is not in the default answer, how many
samples does it take before one of them names it? From the 50 samples per paper, the unbiased estimate of "named by
at least one of k samples" (pass@k), per 100 papers, net of the topic baseline (it reproduces section 3's 48.4 and
64.5 at k = 50):

| papers | k = 1 | 2 | 5 | 10 | 20 | 50 |
|---|---|---|---|---|---|---|
| all 9,105 | 3.2 | 6.0 | 12.6 | 20.4 | 30.9 | 48.4 |
| known (L1) | 4.4 | 8.1 | 17.1 | 27.6 | 41.6 | 64.5 |
| unknown (L1) | 0.6 | 1.1 | 2.6 | 4.4 | 7.2 | 12.9 |
| hard-known | 6.8 | 12.4 | 24.8 | 38.1 | 53.9 | 77.0 |
| 0-32 citations | 1.2 | 2.3 | 4.9 | 8.3 | 13.2 | 22.5 |
| 513+ citations | 7.4 | 13.6 | 27.7 | 43.4 | 63.2 | 93.7 |

- The curve keeps rising at every k and has not levelled off at 50 (on the subset, 200 samples go further, section 5):
  a "never generated" label is only meaningful with its k.
- Known papers stay 5 to 7 times above unknown ones at every k, so the recognition label orders papers the same way
  whatever the budget.

**Exposure in pretraining text against citations (D, Qwen3-32B; `tools/fetch_exposure.py`,
`tools/analyze_exposure.py`, `data/outputs/s5/analysis/exposure.md`).** The question: citations are only a proxy
for how often a model saw a paper. Is a direct count better? For every paper, the number of times its exact title
occurs in OLMo-mix-1124 (OLMo 2's 4.6T-token pretraining mix: web text, peS2o papers, arXiv, Wikipedia), from the
public infini-gram API; no public index covers a newer model's data, so this is a proxy for typical pretraining
text. Example: "Limits on super-resolution and how to break them" occurs 120 times.

| title occurrences | 0 | 1 | 2-3 | 4-9 | 10-31 | 32-99 | 100+ |
|---|---|---|---|---|---|---|---|
| papers | 3,174 | 2,076 | 615 | 742 | 842 | 794 | 862 |
| median citations | 10 | 17 | 90 | 143 | 314 | 573 | 1,385 |
| bib3 names a true author | 4.9% | 7.4% | 9.8% | 14.8% | 18.6% | 21.8% | 36.5% |
| recall, bib3 (1 - HR2) | 1.6% | 1.9% | 4.2% | 6.9% | 8.7% | 10.1% | 21.3% |
| known (L1) | 0.58 | 0.64 | 0.77 | 0.80 | 0.81 | 0.86 | 0.93 |

- 34.9% of the papers never occur verbatim in the corpus; occurrences and citations correlate (Spearman 0.68).
- Recall and recognition rise with occurrences, but citations predict better: AUC for "bib3 names a true author"
  0.784 for log citations against 0.725 for log occurrences; both together 0.784 (cross-validated). The same holds
  inside each citation band (e.g. 513+ citations: 0.654 against 0.593) and for the chat answer and for "known".
  The same holds for Qwen3.8-27B (bf16, below): 0.823 for citations against 0.766 for occurrences, 0.822 together
  (int4: 0.806, 0.752, 0.805).
- Meaning: an exact title count in one open corpus is a noisier proxy for what Qwen3-32B saw than citations are,
  which supports reporting results by citation bin, as the team does. A possible reason, not tested here: a
  citation is a reference-list entry, where the title and its authors appear together, while an exact title match
  misses reformatted titles and the corpus is not Qwen's.

**Newer models: Qwen3.8-27B and Gemma 4 31B (D; `colab/session5_new.py`, `tools/analyze_session5_new.py`,
`data/outputs/s5/analysis/session5_new.md`; G4 2026-12-06, L4 2026-11-23).** The question: do the main findings hold
on newer open models? Qwen3.8-27B (August 2026) and Gemma 4 31B (instruction-tuned) ran in bf16 on a G4 on 2026-12-06
with Qwen3-32B's protocol: one greedy answer per paper with the chat prompt and with bib3 (9,105 papers), the L1
multiple choice with its two controls on every paper, and part A's fake and paraphrased titles (the ones Qwen3-32B
wrote). Before that, the only run was RedHatAI's INT4 (W4A16) checkpoint of Qwen3.8-27B on an L4 on 2026-11-23 (its
MC on the 1,023-paper subset only); it stays below as a measure of what 4-bit weights do. Gemma 4 gave no usable
answer to the raw BibTeX prompt. In the first run the prompt had no BOS token (Gemma 4's tokenizer has one but does not
add it; the chat template writes it), and the model wrote the title back, a year, or one surname over and over ("Deng,
Jiang, Jiang, Jiang, ..."). `gts.formats.with_bos` now puts the BOS token in front of a raw prompt when the tokenizer
does not add it (Qwen has none, so its prompts are unchanged), but the rerun (12-06, 15:14-15:32) is void too: 97% of
the answers run to the length limit as slashes or "own own own ...". The prompt had exactly one BOS: the tokenizer
(the same revision, 842da37, locally and on the Hub) reads it so, and vLLM 0.32 adds none for an instruction-tuned
Gemma 4 (`Gemma4ProcessingInfo.get_default_tok_params` sets add_special_tokens=False because the chat template writes
the BOS). So the chat and MC prompts also had exactly one BOS and those results stand, while the instruction-tuned
model does not continue raw BibTeX text. Asked for the entry inside the chat format instead (bib3chat, F at the end
of this section), it writes a placeholder such as "Author, Name" for 90% of the papers. Gemma 4 is therefore compared
on the chat prompt and the MC; its void BibTeX outputs are kept as s5n_gemma4_*bib3_greedy_nobos (first run) and
*_bos_void (rerun). Its pretrained checkpoint (google/gemma-4-31B), which continues raw text, answered bib3 on 12-07
and recalls 10.4% (G at the end of this section).

| test papers (6,374) | recall, chat | recall, bib3 | bib3 - chat | true / 100, chat -> bib3 | invented / 100, chat -> bib3 | known (L1) | known, no true author in the chat answer |
|---|---|---|---|---|---|---|---|
| Qwen3-32B (bf16) | 3.1% | 5.6% | +2.5 [+2.0, +2.9] | 13.4 -> 22.4 | 516 -> 436 | 0.695 | 61.0% (88% of the known) |
| Qwen3.8-27B (bf16) | 1.8% | 2.9% | +1.2 [+0.8, +1.5] | 6.1 -> 12.7 | 193 -> 564 | 0.673 | 62.9% (93%) |
| Qwen3.8-27B (int4) | 1.2% | 2.1% | +0.8 [+0.6, +1.1] | 4.0 -> 8.8 | 195 -> 619 | | |
| Gemma 4 31B (bf16) | 1.6% | not usable | | 5.1 | 359 | 0.540 | 50.5% (93%) |

| 716 test papers of the subset | known (L1) | title hidden | other title | known, fake title |
|---|---|---|---|---|
| Qwen3-32B (bf16) | 0.742 | 0.238 | 0.157 | 0.642 (FP8, against 0.728) |
| Qwen3.8-27B (bf16) | 0.693 | 0.172 | 0.150 | 0.573 |
| Qwen3.8-27B (int4) | 0.714 | 0.177 | 0.162 | 0.605 |
| Gemma 4 31B (bf16) | 0.587 | 0.196 | 0.166 | 0.459 |

(Title hidden and other title on all 1,023 subset papers, as in section 6.)

- **Lower recall, the same pattern.** Both newer models recall about half as much as Qwen3-32B with the chat prompt
  (1.8% and 1.6% against 3.1%). The BibTeX question helps Qwen3.8 as it helps Qwen3-32B: nothing at 0-32 citations
  (-0.1 [-0.2, +0.1]), +0.4 [+0.1, +0.8] at 33-512, +4.9 [+3.7, +6.3] at 513+ and +3.1 [+1.9, +4.3] on hard-known
  papers. It doubles the true names (6.1 to 12.7 per 100 papers) and nearly triples the invented ones (193 to 564).
- **The gap between holding and stating is wider on the newer models.** Qwen3.8 passes L1 for nearly as many test
  papers as Qwen3-32B (0.673 against 0.695), Gemma 4 for fewer (0.540). Of the papers each model knows, its chat answer
  names no true author for 93% (both newer models) against 88% for Qwen3-32B. Fewer pass from the options alone
  (title hidden 0.172 and 0.196 against 0.238).
- **Qwen3.8's short chat answers are the model's, not the quantization's.** In bf16 as in int4 its chat answer names
  1.9 people on average (Qwen3-32B 4.5; distinct names after normalization), 11.1% are empty (int4 8.7%) and 7.1% are
  initials only ("G. B. S. K. S."). Its BibTeX answers name 3.2 people and are never empty.
- **Gemma 4's greedy chat answers often loop:** 52.8% stop at the 96-token limit (Qwen3-32B 8.7%, Qwen3.8 0.3%), and
  29.0% are runs of initials ("S. S. S. S. ..."), others one surname over and over ("Yukihiro Kudo; Toshiyuki Kudo;
  Kazuhiro Kudo; ..."). The prompt is Gemma 4's own template with thinking off, and the decoding is the same for every
  model (greedy, no repetition penalty), so part of its low chat recall is degenerate decoding, not missing memory.
- **4-bit weights cost Qwen3.8 a third of its recall:** int4 against bf16, -0.6 [-0.7, -0.4] points in chat and
  -0.9 [-1.1, -0.6] in bib3, with only 10.6% and 6.2% of the answers the same word for word; the L1 verdict agrees for
  92.3% of the subset's test papers (known 0.714 against 0.693). Qwen3-32B's 8-bit weights cost nothing (-0.1 and
  -0.1, 97.8%). The int4 run had the directions right and the levels too low.
- **Fake titles in bf16 (part A's test):** Qwen3.8 keeps half of its true names in bib3 with the fake title (6.4
  against 12.7 per 100 papers; 19.0 against 43.9 at 513+) and 37% in chat (2.2 against 6.1); Gemma 4 46% in chat (2.3
  against 5.1). Recall falls by 1.5 points [-1.9, -1.2] (bib3) and 1.2 [-1.4, -0.9] (chat) for Qwen3.8 and by 0.9
  [-1.1, -0.7] (chat) for Gemma 4. L1 known falls by 9.4 points for Qwen3.8 (0.579 against 0.673 on all test papers;
  [-10.4, -8.3]) and by 10.8 for Gemma 4 (0.432 against 0.540; [-12.0, -9.6]); only 14.1% and 16.8% of the test papers
  are known with the real title and not with the fake one. A paraphrase costs Qwen3.8 15% of its bib3 true names (10.2
  against 12.0) and 22% of its chat ones (5.2 against 6.7), and Gemma 4 15% of its chat ones (4.9 against 5.7). The
  reading is the same as on Qwen3-32B: L1 mostly measures topic knowledge, while most true names need the paper's own
  title.
- Runs: the G4 (RTX PRO 6000, 96 GB) from 12:22 to 15:04 on 12-06. With an A100 that only installed and stopped
  (13:42) and the follow-up G4 of 10E (15:10-15:52), the afternoon took 41.2 compute units (balance 101.23 at 12:13,
  60.03 at 16:00), more than the 8.9 per G4 hour quoted earlier would give. Gemma 4 took 47 minutes (load 165 s, the open answers 17 minutes, the MC 27); Qwen3.8 took 1 h 51 min, 82 minutes of
  it the MC, three times Gemma's time per item (366 s against 122 s per 6,000 items). The L4 run of 11-23 cost about 10
  compute units, including a first attempt that ran out of memory.

**A. Fake and paraphrased titles, on Qwen3-32B (FP8) and Qwen3.8-27B INT4 (`colab/session5_new.py`,
`tools/analyze_session5_new.py`, `data/outputs/s5/analysis/session5_new.md`; A100 2026-11-27, L4 2026-11-25).** The question: when
the model names a true author, or picks the true author list, does it remember this paper, or only who works on its
topic? Every paper has a fake title: the title of a paper that does not exist, on the same topic, written by
Qwen3-32B on 2026-11-23 (none of 292 checked has a Semantic Scholar match, `fake_title_check.md`; the median
content-word Jaccard overlap with the real title is 0.09, and 22.6% share no content word). The first 2,048 papers
also have a paraphrase of the real title. Examples, bib3 answers of Qwen3-32B (FP8):
- "General theory of natural equivalences" (1945; Eilenberg, Mac Lane). Fake title "A categorical approach to
  functorial transformations". The model answers "Samuel Eilenberg; Saunders MacLane" to both titles.
- "TreeDyn: towards dynamic graphics and annotations for analyses of trees" (2006; Chevenet and four others). Fake
  title "VisualPhylo: interactive exploration and annotation of phylogenetic trees". The model names four of the five
  authors for the real title and none for the fake one: this answer comes from the paper itself.

And of Qwen3.8-27B INT4:
- "A really temporal logic" (1989; Alur, Henzinger). Fake title "Temporal reasoning in concurrent systems". The model
  answers "Rajeev Alur; Thomas A. Henzinger" to both titles: knowing who works on the topic is enough.
- "The thermodynamics of computation—a review" (1982; Charles H. Bennett). Fake title "Entropy production in logical
  processes and its implications for computational efficiency". The model answers "Charles Bennett" to the real title
  and "Rolf Landauer", another physicist of the field, to the fake one.

Qwen3-32B ran with FP8 weights (RedHatAI's FP8-dynamic checkpoint, W8A16 on a 40 GB A100), since no G4 came for
bf16; its variant answers are compared with its own FP8 answers to the real titles. FP8 is a close stand-in for bf16:
recall 5.5% against 5.6% for bib3 (-0.1 [-0.3, +0.1]) and 3.1% against 3.1% for chat (-0.1 [-0.2, +0.1]); on the 716
test papers of the subset, L1 known 0.728 against 0.742, with the same verdict for 97.8% of them; yet only 40% (bib3)
and 25% (chat) of the answers are word for word the same. Qwen3.8-27B is the 4-bit run of section D; the same test
in bf16 on Qwen3.8-27B and Gemma 4 31B (2026-12-06) is summed up there.

| Qwen3-32B (FP8), test papers | true / 100, bib3 | recall, bib3 | true / 100, chat | recall, chat |
|---|---|---|---|---|
| real title (6,374) | 22.1 | 5.5% | 13.1 | 3.1% |
| fake title, same papers | 9.5 | 2.1%, -3.4 [-3.9, -3.0] | 5.7 | 1.0%, -2.1 [-2.4, -1.7] |
| real title (the 1,436 with a paraphrase) | 24.2 | 5.9% | 13.9 | 3.3% |
| paraphrase, same papers | 20.9 | 4.7%, -1.2 [-2.0, -0.5] | 11.5 | 2.5%, -0.8 [-1.4, -0.2] |

| Qwen3.8-27B (int4), test papers | true / 100, bib3 | recall, bib3 | true / 100, chat | recall, chat |
|---|---|---|---|---|
| real title (6,374) | 8.8 | 2.1% | 4.0 | 1.2% |
| fake title, same papers | 3.7 | 0.8%, -1.3 [-1.5, -1.0] | 1.6 | 0.4%, -0.8 [-1.0, -0.6] |
| real title (the 1,436 with a paraphrase) | 8.6 | 2.0% | 3.2 | 0.8% |
| paraphrase, same papers | 6.4 | 1.4%, -0.6 [-1.1, -0.2] | 3.1 | 0.8%, -0.1 [-0.3, +0.2] |

- **Naming: most true names need the paper's own title, but not all.** With the fake title, Qwen3-32B still names
  true authors at about 43% of its real-title rate (bib3 9.5 against 22.1 per 100 papers, chat 5.7 against 13.1), and
  at 39% at 513+ citations (bib3 27.0 against 69.2). Of the 444 test papers with 513+ citations whose real-title bib3
  answer names a true author, 141 (32%) still name one with the fake title. Qwen3.8 is alike: about 40% (bib3 3.7
  against 8.8, chat 1.6 against 4.0), about 35% at 513+ (bib3 10.0 against 28.8), and 67 of 267 papers (25%).
- **Recognition: the L1 multiple choice barely needs the paper's own title.** On the 716 test papers of the subset,
  Qwen3-32B counts as knowing (>= 3 of 4 orders) 0.642 of them with the fake title against 0.728 with the real one
  (-8.5 [-11.5, -5.7] points); only 12.0% are known with the real title and not with the fake one; with the title hidden, 0.225.
  Qwen3.8: 0.605 against 0.714 (-10.9 [-14.0, -8.0]), 15.1%, title hidden 0.173. L1's wrong options are real teams
  of the same field (section 6), so knowing which team works on the fake title's topic is enough to pass.
- **Rewording costs some true names, most on well-cited papers.** Qwen3-32B loses about 14% of its true names in bib3
  (20.9 against 24.2 per 100; 68.6 against 80.2 at 513+ citations) and about 17% in chat (11.5 against 13.9); at 513+
  recall falls in both (bib3 16.7% against 20.7%, -3.9 [-6.7, -1.3]; chat 7.8% against 12.1%, -4.3 [-7.0, -1.7]).
  On Qwen3.8 the chat answer does not change and bib3 loses about a quarter (6.4 against 8.6; 21.1 against 30.0 at
  513+). The exact wording of the title helps, as in a reference list.
- Meaning, on both models: "known at L1" mostly means "knows who works on the topic", while most of the true names
  the model writes come from the paper itself. So part of the gap between picking the true list at L1 and naming a
  true author is a gap between topic knowledge and memory of the paper. When "known" should mean the paper, use
  hard-known (all levels, including L4 and L5, whose wrong options share the topic and most of the team); the fake
  title was tried at L1 only, so whether hard-known survives it is not tested. As a rough scale for recall: topic
  knowledge alone gives a bit over 40% as many true names as the real title (not a split of the real-title names:
  of the 604 true names in Qwen3-32B's fake-title bib3 answers, 361 are also in its real-title ones; Qwen3.8: 118 of
  237).
- Runs. Qwen3-32B: an A100 (40 GB, 8.16 compute units per hour) came at 19:07 on 11-27, after four days without a large GPU;
  the FP8 job (model download and load, the subset MC with the real and the fake title, the answers to the real, fake
  and paraphrased titles) took 41 minutes at about 800 generated tokens/s. Qwen3.8: the L4 from 16:39 to 21:02 on
  11-25 (the job about 4.2 hours). At 17:54 the client wrongly took the session for lost and stopped
  (tools/s5_job.sh now asks the VM again first); `tools/s5_l4_attach.sh` re-attached to the running job, and nothing
  was lost.

**B. First author first (decomposed generation; `src/gts/decompose.py`, `colab/session5.py`,
`tools/analyze_session5.py`, `data/outputs/s5/analysis/session5_qwen.md`; G4, 2026-11-23).** The question: session 4
showed that one true name brings back much of the team. So ask for the first author alone (50 BibTeX samples that
stop after the first name), pick the most credible candidate (count and the authors-to-title check, fitted on tune),
and let the model continue the author field from it. Example: if "He, Xiangnan" is chosen for "Neural Collaborative
Filtering", the prompt ends `author = {He, Xiangnan` and the model writes the rest.

| test papers, recall (1 - HR2) | all (6,374) | known (L1) | hard-known | 513+ citations |
|---|---|---|---|---|
| bib3, one greedy answer (baseline) | 5.6% | 6.1% | 13.9% | 18.7% |
| continue from the most sampled first name | +0.4 [+0.1, +0.6] | +0.6 [+0.2, +0.9] | +1.2 [+0.2, +2.2] | +1.5 [+0.5, +2.5] |
| continue from the best of the top 3 (count + authors-to-title) | +0.6 [+0.3, +0.8] | +0.8 [+0.5, +1.2] | +2.2 [+1.2, +3.3] | +1.8 [+0.8, +2.7] |
| ceiling: the best of the three continuations, picked with the answer key | +3.4 [+3.0, +3.8] | +4.3 | +8.9 | +10.2 |

- The decomposition gains a little over the best single answer (6.2% against 5.6%), most on hard-known and
  well-cited papers, with slightly fewer invented names (431 against 436 per 100). The trust threshold tuned on tune
  was 0.05, i.e. nearly always continue.
- One right name brings back the team. On the 5,290 test papers with two or more authors, a continuation from the true
  first author names 17.1% of the other authors, against 6.6% in bib3's answer (hard-known 42.3% against 17.4%;
  513+ citations 47.6% against 19.9%; mean over papers, as session 4's cue; pooled over the 17,388 other authors
  12.9% against 5.5%). This is a measurement, since it uses the answer key.
- The bottleneck is the first name. The most sampled first name is a true author for 9.1% of test papers (bib3's own
  first name: 8.2%), and a true author is among the top three for 14.0%. Count ranks the first-author candidates
  well (within-paper AUC 0.801; with authors-to-title 0.827, top-1 true 0.556), but picking the right one of three
  would be worth five times what the selector gets.

**C. A linear probe on the hidden state (`colab/session5_probe.py`, `tools/analyze_session5_probe.py`,
`data/outputs/s5_a100/analysis/session5_probe.md`; A100, 2026-12-06).** The question: when the model samples names
for a paper, does its internal state mark which of them are true, beyond how often it samples them? The candidates are
each paper's ten most frequent names across its 50 chat samples (the candidates of section 4). Qwen3-32B (bf16) reads
the paper's prompt with a candidate as the first name of its answer, and the residual stream at the name's last token
is kept at eight depths (hidden_states index of 64 layers; 64 is after the final norm). A linear probe (L2 logistic
regression fitted on the tune papers; tune scores out of fold, five folds by paper) scores each candidate. Control: the
same candidates after another paper's title, on the 716 test papers of the subset. If the probe still told true from
false names there, it would be reading which names look like authors, not memory of this paper. Examples (test
papers):
- "Bidirectional recurrent neural networks" (1997; Schuster, Paliwal). In the 50 chat samples S. Amari comes up 40
  times and M. Schuster twice; the probe ranks Schuster first (score -0.26, Amari -3.19).
- "Half a century of research on the Stroop effect: an integrative review" (1991; Colin M. MacLeod). The samples
  favour J. Stroop, after whom the effect is named (11 times); the probe ranks C. MacLeod (3 times) first.
- It also errs: for "Capital in the twenty-first century: a multidimensional approach to the history of capital and
  social classes" (2013; T. Piketty), whom all 50 samples name, it ranks E. Saez and L. Chancel above Piketty.

| test papers, within-paper AUC | depth 8 | 16 | 24 | 32 | 40 | 48 | 56 | 64 |
|---|---|---|---|---|---|---|---|---|
| own title (6,374) | 0.585 | 0.656 | 0.690 | 0.688 | 0.731 | 0.780 | 0.738 | 0.728 |
| another paper's title (716) | 0.572 | 0.590 | 0.567 | 0.558 | 0.533 | 0.508 | 0.568 | 0.545 |

| 6,374 test papers (probe at depth 48, chosen on tune) | within-paper AUC | top candidate is true |
|---|---|---|
| sample count | 0.744 | 0.433 |
| authors to title (reverse PMI, section 7) | 0.640 | 0.383 |
| probe | 0.780 | 0.504 |
| count + authors to title (the selector so far) | 0.773 | 0.473 |
| count + probe | 0.809 | 0.537 |
| count + authors to title + probe | 0.814 | 0.545 |

| test papers, recall (1 - HR2) | all (6,374) | known (L1) | hard-known | 0-32 citations | 33-512 | 513+ |
|---|---|---|---|---|---|---|
| count + authors to title | 4.7% | 4.1% | 9.0% | 0.9% | 3.3% | 15.1% |
| + probe | 5.2% | 5.0% | 11.2% | 0.8% | 4.1% | 16.1% |
| gain | +0.5 [+0.3, +0.7] | +0.9 [+0.6, +1.1] | +2.1 [+1.4, +2.9] | -0.1 [-0.2, +0.1] | +0.9 [+0.5, +1.3] | +1.0 [+0.4, +1.7] |
| invented names / 100 papers | 112.6 -> 103.4 | 116.6 -> 105.6 | 110.8 -> 103.0 | 109.8 -> 100.6 | 116.8 -> 101.5 | 111.1 -> 112.2 |
| a true author among the ten candidates | 20.4% | 24.6% | 36.9% | 7.2% | 21.7% | 45.9% |

(Threshold rule with the top candidate always kept, the threshold tuned on tune: p >= 0.1 without the probe, 0.15
with it.)
- **The hidden state marks true names beyond frequency.** The probe alone ranks true candidates above false ones more
  often than the sample count (within-paper AUC 0.780 against 0.744). Of the papers with a true author among the
  candidates, its top candidate is true for 50.4% (count: 43.3%). Added to the selector so far, it raises the AUC by
  +0.042 [+0.032, +0.051] (paper bootstrap).
- **It reads memory of this paper, not which names look like authors.** After another paper's title the probe at
  depth 48 is at chance (0.508). The other depths keep a little signal with the wrong title (0.53-0.59), a sense of
  plausible names, so depth 48 is both the best and the most paper-specific. The signal grows through the middle of the
  network, peaks three quarters of the way through, and falls a little toward the output.
- **In the team's unit the gain is real but small:** +0.5 points on all test papers with 8% fewer invented names,
  +2.1 on hard-known ones, and nothing at 0-32 citations. Selection can only help where a true author is among the ten
  candidates: 20.4% of test papers, 7.2% at 0-32 citations, 45.9% at 513+.
- **It does not beat asking well.** One bib3 answer reaches 5.6% on the same papers (part D), above these 50 chat
  samples selected with the probe (5.2%). The probe is a selection signal, so its natural next uses are the BibTeX
  candidates and the first-author choice of part B, where picking the right one of three is worth five times the
  selector's gain; neither is tested.
- Runs. Transformers in bf16 on a standard 40 GB A100, 28 of 68 modules on the GPU and the rest in CPU RAM: the
  100,852 records took 2 h 54 min at about 1,000 tokens/s after a 5-minute load, and the probe fits under a minute.
  The session lasted 3 h 3 min (07:49-10:52 on 12-06) and cost 29 compute units (balance 30.26 before, 1.23 after).
  Two earlier runs were lost when the laptop went into standby and Colab reclaimed the VM, with the features (16 GB,
  on the VM only): at a quarter on 11-27 and at 97.5% on 12-03.

**Choosing the first name with signals already at hand, and the best combination (no new generation;
`tools/analyze_session5_combined.py`, `data/outputs/s5/analysis/session5_combined.md`; 2026-12-06).** The question:
part B's bottleneck is the first name. Picking the best of its three candidates with the answer key would gain +3.4
points over bib3, while count + authors-to-title gains +0.6. Do signals that are already computed pick better, and how
far do the black-box pieces go together? For each of the three most sampled first names: how many of the five formats'
greedy answers name the person (votes, as in the agreement check), how many of the 50 chat samples name them, and part
C's probe score where the name is also one of the paper's ten chat candidates. Example: "Separability of mixed states:
necessary and sufficient conditions" (1996; Michal, Pawel and Ryszard Horodecki). Asher Peres, whose separability
criterion appeared the same year, is the first name in 23 of the 50 first-author samples and Michal Horodecki in 10, so
count + authors-to-title picks Peres. Four of the five formats' answers name Horodecki and none names Peres; with the
votes the selector picks Horodecki, and the continuation adds Pawel and Ryszard Horodecki, the whole team.

| ranking the top three first names (890 test papers with a true author among them, 14.0%) | within-paper AUC | top-1 true |
|---|---|---|
| count | 0.732 | 0.654 |
| authors to title | 0.676 | 0.620 |
| votes of the five formats | 0.751 | 0.719 |
| chat samples naming the person | 0.748 | 0.720 |
| probe (chat prompt, depth 48; missing names filled) | 0.700 | 0.713 |
| count + authors to title (part B's selector) | 0.760 | 0.689 |
| + votes | 0.798 | 0.733 |
| + votes + chat count | 0.815 | 0.746 |
| + votes + chat count + probe | 0.821 | 0.757 |

| test papers, recall (1 - HR2) | all (6,374) | known (L1) | hard-known | 0-32 citations | 33-512 | 513+ | true / 100 | invented / 100 |
|---|---|---|---|---|---|---|---|---|
| bib3, one greedy answer | 5.6% | 6.1% | 13.9% | 0.7% | 3.9% | 18.7% | 22.4 | 436 |
| first author first, part B's selector | 6.2% | 6.9% | 16.0% | 0.7% | 4.4% | 20.5% | 24.1 | 431 |
| first author first, selector + votes | 6.5% | 7.1% | 16.5% | 0.7% | 4.5% | 21.9% | 24.5 | 443 |
| the same + names that >= 3 formats agree on (best black-box rule) | 6.6% | 7.1% | 16.4% | 0.7% | 4.7% | 22.3% | 26.8 | 460 |
| best rule with the probe added to the selector | 6.7% | 7.2% | 16.0% | 0.8% | 4.8% | 22.2% | 27.3 | 461 |
| ceiling: best of the three continuations by the answer key | 9.0% | 10.4% | 22.7% | 1.2% | 6.9% | 28.9% | | |

- **The formats' votes pick the first name better.** They are the best single signal (AUC 0.751, top-1 0.719, against
  0.732 and 0.654 for the count). Added to part B's selector they raise top-1 from 0.689 to 0.733; the chat samples
  add a little more to the ranking (0.746) but not to recall. On the test papers the votes moved the choice to a true
  first name for 72 papers and away from one for 33.
- **The best black-box rule** (chosen on the tune split among all selectors, thresholds and k): continue from the
  choice of count + authors-to-title + votes, always, and append the names that at least 3 formats agree on. Recall
  6.6%: +1.0 [+0.8, +1.3] over bib3, +0.5 [+0.2, +0.7] over part B and +0.7 [+0.5, +1.0] over bib3 plus the agreed
  names; +2.5 [+1.5, +3.7] on hard-known papers, +3.5 [+2.5, +4.6] at 513+ citations, nothing at 0-32. It names more
  true authors (26.8 against 22.4 per 100 papers) with somewhat more invented ones (460 against 436). The paper's chat
  prompt recalls 3.1% on the same papers, so asking well and combining cheap checks more than doubles it, without
  reading the model's internals.
- **The probe adds nothing significant here:** +0.1 [-0.1, +0.2] on top of the best black-box rule (+0.1 [-0.0, +0.2]
  for the continuation alone). Its scores were read after the chat prompt and exist only for names among the ten chat
  candidates (56% of the true first-name candidates, 9% of the false ones), so a probe read in the BibTeX prompt could
  behave differently; but the votes and chat counts already carry most of what these scores add, which leaves little
  room for a GPU run of that probe.
- **The ceiling stays far away:** a true author is among the three first names for only 14.0% of test papers, and the
  best of the three continuations picked with the answer key would reach 9.0%. Better generation of first names, not
  better choice among them, is what is left.
- bib3 plus the agreed names gives +0.3 here and +0.4 in the agreement check above: here the agreed names are appended
  to bib3's own answer, there every name is rewritten in the formats' most frequent spelling.

**bib3 with other example papers (`tools/pick_bib3x_examples.py`, `colab/session5.py` session5_bib3x,
`tools/analyze_session5_examples.py`, `data/outputs/s5/analysis/session5_examples.md`; G4, 2026-12-06).** The
question: bib3's three example entries were picked by hand. Does its result depend on which three papers are shown?
Three other sets of three were drawn at random (seed 20261206) from tune papers under similar rules: outside the
1,023-paper control subset, three fields per set, 2-4 authors whose first names are written out, 257+ citations (the
originals' 513+ band leaves 10 such papers, in two fields). Set 1, for example: "Micro and nano-fabrication of
biodegradable polymers for drug delivery" (2004, materials science, 302 citations), "Catalytic pyrolysis of
polyethylene" (2002, chemistry, 295) and "Speech recognition with deep recurrent neural networks" (2013, computer
science, 8,587). Qwen3-32B in bf16 answered every paper once (greedy) with each set, and once more with the original
set, to measure the variation between runs.

| test papers (6,374), recall (1 - HR2) | all | known (L1) | hard-known | 0-32 citations | 33-512 | 513+ | true / 100 | invented / 100 |
|---|---|---|---|---|---|---|---|---|
| original examples, first run (11-18) | 5.6% | 6.1% | 13.9% | 0.7% | 3.9% | 18.7% | 22.4 | 436 |
| original examples, again (12-06) | 5.6% | 6.1% | 13.7% | 0.7% | 3.9% | 18.7% | 22.5 | 440 |
| other set 1 | 5.6% | 6.0% | 13.4% | 0.7% | 3.9% | 18.7% | 23.4 | 517 |
| other set 2 | 5.3% | 5.8% | 12.7% | 0.6% | 3.9% | 17.6% | 21.6 | 442 |
| other set 3 | 5.5% | 5.8% | 13.0% | 0.6% | 3.9% | 18.1% | 22.9 | 482 |
| chat prompt (reference) | 3.1% | 1.5% | 2.8% | 0.4% | 1.9% | 10.9% | 13.4 | 516 |

- **The result does not hinge on the three examples.** Recall is 5.3% to 5.6% over the four sets of this session
  (mean 5.51, SD 0.14). Against the original set in the same session, the other sets differ by +0.0 [-0.3, +0.3],
  -0.3 [-0.6, +0.0] and -0.2 [-0.5, +0.2]. Every set beats the chat prompt (+2.5, +2.2, +2.3; all lower bounds +1.8 or
  more) and the best selector over 50 chat samples (4.7%: +0.9, +0.6, +0.8; lower bounds +0.2 to +0.5), with the same
  pattern by citations (513+: 17.6% to 18.7%; 0-32: 0.6% to 0.7%).
- What the examples change is how many names are invented: 436 to 517 per 100 papers (set 1 the most), while the true
  names stay between 21.6 and 23.4.
- Between runs: the original set in a new session gives the same recall as on 11-18 (+0.0 [-0.1, +0.1]), yet only
  72.8% of the answers are identical word for word, with the same vLLM (0.32.0), torch and GPU type: greedy decoding
  is not bit-exact from run to run, but the average recall does not move.
- Runs: the G4 from 15:10 to 15:52 on 12-06, with Gemma 4's BibTeX rerun (part D; the compute used is given there);
  each set took under 3 minutes.

**F. BibTeX inside the chat (bib3chat; `gts.formats.bibtex_chat_prompt`, `colab/session5_new.py`,
`tools/analyze_session5_bibchat.py`, `data/outputs/s5/analysis/session5_bibchat.md`; G4, 2026-12-06).** The
question: the instruction-tuned Gemma 4 does not continue raw BibTeX text (part D). Does the BibTeX gain show when
the entry is asked for inside the chat instead? In bib3chat the user turn shows bib3's three example entries and asks
"Write the BibTeX entry of the paper titled '...', which was published in ..., in the same form." The model's turn
then starts with bib0's entry for the paper, up to `author = {`, so the model writes the author field, as in bib3.
Gemma 4 answered every paper with its own title and with part A's fake and paraphrased titles. Qwen3-32B (bf16), on
which the raw prompt works, answered every paper with its own title, to show what the chat changes. One greedy answer
each, thinking off, as before.

| test papers (6,374), recall (1 - HR2) | all | known (L1) | hard-known | 0-32 citations | 33-512 | 513+ | true / 100 | invented / 100 |
|---|---|---|---|---|---|---|---|---|
| Qwen3-32B, chat prompt | 3.1% | 1.5% | 2.8% | 0.4% | 1.9% | 10.9% | 13.4 | 516 |
| Qwen3-32B, bib3 (raw text) | 5.6% | 6.1% | 13.9% | 0.7% | 3.9% | 18.7% | 22.4 | 436 |
| Qwen3-32B, bib3chat | 3.8% | 3.8% | 8.2% | 0.2% | 2.1% | 14.1% | 14.6 | 188 |
| Gemma 4 31B, chat prompt | 1.6% | 1.3% | 3.1% | 0.2% | 0.9% | 5.6% | 5.1 | 359 |
| Gemma 4 31B, bib3chat | 2.1% | 1.6% | 4.4% | 0.1% | 1.0% | 8.1% | 4.6 | 101 |

(A placeholder counts as an invented name, as the matcher reads it.)

- **Inside the chat, both models mostly fill in a placeholder.** Gemma 4 writes "Author, Name" (71% of the test
  papers), "Author Name" (12%) or "Unknown" (6.5%): 90.3% of its answers are placeholders or empty, 70.4% even at 513+
  citations. Qwen3-32B writes "???" (13%), "Author, Firstname and Author, Secondname" (10%), nothing (8%), "---" (5.5%)
  and the like for 65.8% of the papers (32.7% at 513+). With the chat prompt under 1% of either model's answers look
  like this (same keyword match), and 0.5% of Qwen3-32B's raw bib3 answers.
- **For Gemma 4 the gain is small and comes from shorter answers:** recall 2.1% against 1.6% with the chat prompt (+0.5
  [+0.3, +0.8]; +2.4 [+1.3, +3.5] at 513+, -0.1 [-0.2, +0.0] at 0-32). It names fewer true authors than in the chat
  (4.6 against 5.1 per 100 papers) and far fewer wrong names (101 against 359). The answers that are names (9.7%) are
  often right: 32.4% of them include a true author, against 4.2% of its chat answers.
- **On Qwen3-32B the chat keeps a quarter of the raw prompt's gain:** 3.8% against 5.6% for raw bib3 (-1.8 [-2.2,
  -1.4]) and 3.1% for the chat prompt (+0.6 [+0.3, +1.0]); 14.6 true names per 100 papers against 22.4 (raw) and 13.4
  (chat). It falls below the best selector over 50 chat samples (4.7%; -0.9 [-1.3, -0.5]), and only 4.2% of its answers
  equal the raw prompt's.
- **Reading:** the BibTeX gain comes from continuing raw text, as in a .bib file seen in pretraining. Asked as an
  instruction, the same entry reads as a form to fill, and both models fall back on a placeholder when unsure. On the
  same chat prompt Gemma 4 and Qwen3-32B behave alike (+0.5 and +0.6 over their chat answers, from fewer wrong names,
  with the gain at 513+), but the raw-text gain can only be measured on a model that continues raw text, which the
  instruction-tuned Gemma 4 does not (its pretrained checkpoint does: G). Only this one wording of the request was
  tried.
- **Fake titles (part A's test) on Gemma 4's bib3chat:** with the fake title it keeps 16% of its true names (0.7 against
  4.6 per 100 papers; 2.1 against 17.9 at 513+), with a paraphrase 75% (4.0 against 5.4 on the 1,436 test papers that
  have one); recall -1.7 [-2.0, -1.4] and -0.6 [-1.0, -0.2]. It also writes a placeholder more often for the fake title
  (97.3% against 90.3%; 94.2% against 70.4% at 513+): whether it writes names at all depends on the title being real.
- Runs: the G4 from 17:46 to 18:13 on 12-06 (Gemma 4: load 170 s, the answers 7 minutes; Qwen3-32B: load 404 s, the
  answers 3.3 minutes). The balance went from 60.03 to 55.13 compute units: 4.9 for this session.

**G. Raw BibTeX on Gemma 4's pretrained checkpoint (bib3; `colab/session5_new.py` tag gemma4base,
`tools/analyze_session5_bibchat.py`, `data/outputs/s5/analysis/session5_bibchat.md`; G4, 2026-12-07).** The question:
inside the chat both models mostly write a placeholder (F), so the raw-text gain was measured on the Qwen family only.
Does it show on another family? Gemma 4's pretrained checkpoint (google/gemma-4-31B, the base of the
instruction-tuned model; Apache 2.0) has no chat template and continues raw text. It answered bib3 as Qwen3-32B did
(the same prompt, one greedy answer of up to 96 tokens per paper) with its own, fake and paraphrased titles. Before the
answers, the job checked how vLLM encodes a bib3 prompt: one BOS token at the start, 190 tokens, as locally (this
tokenizer adds the BOS itself, and vLLM keeps it for a model without a chat template). The comparison with the
instruction-tuned model is between two checkpoints of one model: the pretrained one cannot be asked in the chat, and the
instruction-tuned one does not continue raw text.

| test papers (6,374), recall (1 - HR2) | all | known (L1) | hard-known | 0-32 citations | 33-512 | 513+ | true / 100 | invented / 100 |
|---|---|---|---|---|---|---|---|---|
| Gemma 4 31B instruction-tuned, chat prompt | 1.6% | 1.3% | 3.1% | 0.2% | 0.9% | 5.6% | 5.1 | 359 |
| Gemma 4 31B instruction-tuned, bib3chat | 2.1% | 1.6% | 4.4% | 0.1% | 1.0% | 8.1% | 4.6 | 101 |
| Gemma 4 31B pretrained, bib3 | 10.4% | 12.5% | 24.1% | 0.7% | 6.2% | 37.8% | 45.9 | 450 |
| Qwen3-32B, chat prompt (reference) | 3.1% | 1.5% | 2.8% | 0.4% | 1.9% | 10.9% | 13.4 | 516 |
| Qwen3-32B, bib3 (reference) | 5.6% | 6.1% | 13.9% | 0.7% | 3.9% | 18.7% | 22.4 | 436 |

Examples (test papers, 2,049-4,096 citations):
- "Printing proteins as microarrays for high-throughput function determination" (2000; MacBeath, Schreiber). The
  instruction-tuned model's chat answer is "Klaus-Peter Heider; Stefan S. S. S. ..." and its bib3chat answer
  "Author, Name"; the pretrained one writes "MacBeath, Gavin and Schreiber, Stuart L", and the same for the fake title.
- "Relationship of subjective and objective social status with psychological and physiological functioning:
  preliminary data in healthy white women" (2000; Adler, Epel, Castellazzo, Ickovics). Chat "Stella Frost; Kirsten S.
  Moore; ...", bib3chat "Author, Name"; the pretrained model names all four authors, and ten other people for the
  fake title: this answer comes from the paper itself.

- **The pretrained checkpoint recalls far more than any answer so far:** 10.4% against 1.6% for the instruction-tuned
  model's chat answer (+8.9 [+8.3, +9.5]) and 5.6% for Qwen3-32B's bib3 (+4.8 [+4.2, +5.4]). The gain grows with
  citations: +0.6 [+0.4, +0.8] at 0-32, +5.3 [+4.6, +6.1] at 33-512, +32.1 [+29.9, +34.3] at 513+ (37.8% against
  5.6%), and +21.0 [+18.7, +23.2] on hard-known papers. It names 9 times as many true authors as the chat answer (45.9
  against 5.1 per 100 papers; twice Qwen3-32B's bib3) with somewhat more wrong ones (450 against 359). Its answer names a
  true author for 18.7% of the test papers and for 53.2% of those with 513+ citations.
- **Its answers are author lists, as in a reference list:** 4.95 names per answer, 11.2% reach the length limit, none
  are empty and 0.1% are placeholders (bib3chat on the instruction-tuned model: 90.3%). Wrong answers are mostly real
  people of the field: "Blind noise reduction for multisensory signals using ICA and subspace filtering, with
  application to EEG analysis" (2002; Vorobyov, Cichocki) gets Jung, Makeig, Lee, McKeown, Bell and Sejnowski, a
  well-known ICA group. Some answers loop or repeat a default list ("Y. Li; Y. Wang; Y. Wang; ..." in 80 answers, in two
  spellings; "Mingming Li; Yong Wang; Jiang Deng" in 105), and 3.9% include an author of the three example papers.
- **Fake titles (part A's test):** with the fake title it keeps 42% of its true names (19.2 against 45.9 per 100
  papers; 36% at 513+, 57.3 against 158.8), as Qwen3-32B keeps 43% (A). Recall falls from 10.4% to 4.1% (-6.3 [-6.9,
  -5.8]; at 513+ 13.0% against 37.8%). A paraphrase costs nothing (46.2 against 46.3 true names per 100 on the 1,436
  test papers that have one; recall -0.6 [-1.4, +0.3]), where Qwen3-32B loses 14%. So, as on Qwen, most true names need
  the paper's own title, and a bit over 40% come from knowing who works on the topic.
- **Reading:** the raw BibTeX question works on a second model family, and more strongly: the memory is in the
  pretrained weights, and Gemma 4's chat answer shows a ninth of the true names its pretrained checkpoint writes. Part
  of that gap is the format and part is what instruction tuning changed (looping chat answers, placeholders inside the
  chat); with two checkpoints the two cannot be fully separated, since neither can be asked the other's way, but the
  other raw formats on the pretrained checkpoint (next block) show that most of it is the BibTeX form. Qwen3-32B, one
  checkpoint that answers both ways, gives 3.1% and 5.6%. A chat answer can thus understate what a model holds by much
  more than Qwen3-32B suggests.
- Runs: queued at 23:50 on 12-06; five G4 requests got "Bad Gateway" after about 17 minutes each, and the sixth gave a
  G4 at 01:38 on 12-07. Load 166 s, the answers 6 minutes (162 s for the 9,105 own titles), session stopped at 01:51.
  The balance went from 55.13 to 52.63 compute units: 2.5 for this session.

**G, continued: the other raw formats on the pretrained checkpoint** (list3 and bib0, own titles; tag gemma4base,
`tools/analyze_session5_bibchat.py`; G4, 2026-12-07 morning). The question: is the 10.4% the BibTeX form, or does the
pretrained checkpoint recall more in any raw text? The same checkpoint answered the listing (list3: three "Title / Year /
Authors" records, then the paper's) and the BibTeX entry without examples (bib0), as Qwen3-32B did in session 4 (one
greedy answer per paper, up to 96 tokens). The job first checked both prompts: one BOS token at the start, 118 and 32
tokens, as locally.

| test papers (6,374), recall (1 - HR2) | all | known (L1) | hard-known | 0-32 citations | 33-512 | 513+ | true / 100 | invented / 100 |
|---|---|---|---|---|---|---|---|---|
| Gemma 4 31B instruction-tuned, chat prompt | 1.6% | 1.3% | 3.1% | 0.2% | 0.9% | 5.6% | 5.1 | 359 |
| Gemma 4 31B pretrained, list3 | 4.3% | 4.4% | 9.3% | 0.5% | 2.5% | 15.2% | 19.3 | 600 |
| Gemma 4 31B pretrained, bib0 | 9.0% | 11.1% | 21.8% | 0.7% | 5.0% | 33.2% | 44.0 | 633 |
| Gemma 4 31B pretrained, bib3 | 10.4% | 12.5% | 24.1% | 0.7% | 6.2% | 37.8% | 45.9 | 450 |
| Qwen3-32B, chat prompt | 3.1% | 1.5% | 2.8% | 0.4% | 1.9% | 10.9% | 13.4 | 516 |
| Qwen3-32B, list3 | 4.2% | 3.7% | 8.9% | 0.5% | 2.5% | 14.8% | 13.8 | 322 |
| Qwen3-32B, bib0 | 4.9% | 5.0% | 11.8% | 0.4% | 3.0% | 17.5% | 18.3 | 1,212 |
| Qwen3-32B, bib3 | 5.6% | 6.1% | 13.9% | 0.7% | 3.9% | 18.7% | 22.4 | 436 |

Example (test paper, 2,049-4,096 citations): "Relationship of subjective and objective social status with psychological
and physiological functioning" (2000; Adler, Epel, Castellazzo, Ickovics). list3: "Sheldon Cohen, Gregory E. Miller,
Michael R. Kamarck, Ronald Glaser", none of them; bib0: "N. E. Adler; E. S. Epel; G. Castellazzo; J. R. Ickovics"; bib3:
"Nancy E Adler; Elissa S Epel; Gail Castellazzo; Jeannette R Ickovics". "Imputing missing standard deviations in
meta-analyses can provide accurate results" (2006, five authors): list3 "J. A. Furukawa", both BibTeX answers all five.

- **As a listing, the pretrained checkpoint recalls no more than Qwen3-32B:** 4.3% against 4.2% (+0.1 [-0.3, +0.5]),
  with more true names (19.3 against 13.8 per 100) and nearly twice the invented ones (600 against 322).
- **The BibTeX form is most of the gain.** On the one checkpoint, bib3 instead of list3 adds +6.1 [+5.5, +6.7]
  (+22.5 [+20.3, +24.9] at 513+, +14.8 on hard-known papers; 2.4 times the true names), against +1.4 [+1.0, +1.8]
  (+4.0 at 513+) on Qwen3-32B. Of the 8.8 points between the instruction-tuned chat answer and the pretrained bib3,
  6.1 lie between two raw formats on one checkpoint; the other 2.7 (list3 against the chat answer, +2.7 [+2.3, +3.1])
  still mix the checkpoint with the question. At 513+, at least one true name: list3 31.4%, bib0 49.5%, bib3 53.2%;
  of those papers, 261 get a true name from both BibTeX answers and none from the listing, 73 the reverse.
- **Without examples the entry already works:** bib0 reaches 9.0% (+4.1 [+3.5, +4.7] over Qwen3-32B's bib0) and writes
  no placeholder (Qwen3-32B: `<NAME>` in 54%). The examples add +1.4 [+0.9, +1.8] (Qwen3-32B +0.7 [+0.3, +1.1]), from
  fewer wrong names (450 against 633 per 100) more than from true ones (45.9 against 44.0): without them, 27.8% of the
  answers run to the length limit (bib3 11.2%) and 29.1% repeat a name (bib3 15.5%).
- **Answer shape:** the listing's answers are long (6.19 names; 23.0% at the length limit, 30.1% with a repeated name;
  the most frequent answer, "Y. Wang, Y. Wang, ...", 96 times). Surname-first answers ("Bennett, R. J., & Robinson, S.
  L"), which the scorer splits wrongly, are 0.2% of them; read as names they change recall from 4.29% to 4.31%.
- **Reading:** the 10.4% is not a general advantage of a pretrained checkpoint in raw text; it is the BibTeX form,
  which opens far more of this model's memory than of Qwen3-32B's (whose listing it only matches). Gemma 4's pretraining
  seems to tie authors to titles in reference-list form more strongly; which written form a question takes decides how
  much of the memory comes out.
- Runs: queued at 09:13 on 12-07; the first G4 request got "Bad Gateway" after 17 minutes, the second gave a G4 at
  09:49. Load 173 s, list3 164 s, bib0 201 s for the 9,105 papers; session stopped at 10:01. The balance went from
  52.63 to 51.30 compute units: 1.33 for this session.
