# Recognition test follow-up: the full distractor ladder, catch trials and formats

Generate-then-select track (Minyan Xu), CS 7980. Runs of 2026-10-28, after the last update. Full tables are in
RESULTS.md sections 6-7 and data/outputs/g4_bf16/analysis/session3_summary.md.

## Summary for the report

**What we ran.**
- **Model and items.** Qwen3-32B in bf16, on all 9,108 papers.
  - Each question shows the title, the year and four author lists.
  - Every question is asked in the four cyclic option orders, with every name shown as "F. Lastname".
  - The answer is read from the first token's log-probabilities.
- **The distractor ladder.** All six levels from the proposal (L0-L5), plus two variants (L3t, L4r).
- **Two controls** on a stratified subset of 1,023 papers: the title hidden, and the title replaced by another
  paper's.
- **Catch trials.** "None of the above" is offered as one of the four options. In half of the questions the true
  list is removed.
- **Two more formats on the same lists.** A yes/no question for one list at a time, and the likelihood of each
  list as the answer to the open question, with a PMI correction.
- **A new metric: pairwise AUC.** The true list against each wrong list, using letter probabilities averaged over
  the four orders.
- **Author data from the Semantic Scholar API.** The h-index of every author, for team prominence, and the real
  co-authors of each first author, for L4.
- **Selection side.** Likelihood scores for each paper's ten most frequent sampled candidates.

**The ladder** (share of papers right in at least 3 of 4 orders, and AUC; guessing gives 5% and 0.5):

| Level | Wrong options | Paper's own title | Another paper's title |
|---|---|---|---|
| L0 | random names from the paper's field (the first test's design) | 73.7%, AUC 0.911 | 17.5%, AUC 0.516 |
| L1 | real author teams of other papers, same field and size (the team test) | 70.3%, AUC 0.896 | 15.7%, AUC 0.507 |
| L2 | L1, published within two years | 66.8%, AUC 0.877 | 15.8%, AUC 0.525 |
| L3 | L2, teams of matched prominence | 64.9%, AUC 0.864 | 16.4%, AUC 0.504 |
| L3t | real teams of the most similar titles | 65.2%, AUC 0.876 | 16.0%, AUC 0.537 |
| L4 | the true list with one co-author swapped for a real collaborator, same slot in all three | 35.8%, AUC 0.714 | 14.7%, AUC 0.563 |
| L4r | the same with a slot drawn per option (the original paper's design) | 64.6%, AUC 0.875 | 40.6%, AUC 0.765 |
| L5 | the model's own most frequent wrong lists | 41.2%, AUC 0.709 | 15.5%, AUC 0.503 |

**Findings.**
1. **AUC has no false-positive floor.**
   - With another paper's title, about 16% of papers still pass the 3-of-4 rule at every level, because the model
     prefers some lists in every order.
   - Under the same control, AUC stays at 0.50-0.54, except at L4 (0.56) and L4r.
2. **Single cues cost little.**
   - Matching the topic lowers recognition by 5.1 points (L1 to L3t).
   - Matching the publication year lowers it by 3.5 points (L1 to L2).
   - Matching prominence lowers it by 1.9 points more (L2 to L3).
   - Random names leak the most: 37% of papers still pass with the title hidden.
3. **What is hard is the exact team.**
   - Swapping one co-author for a real collaborator cuts recognition to 36%.
   - The model's own wrong lists cut it to 41%.
   - Even at 4097+ citations, only 72% of papers pass L4.
4. **The original paper's collaborator swap leaks.**
   - When each wrong list swaps a different position, the true list is the one whose names all recur in the other
     options.
   - So 41% of papers pass even with another paper's title.
   - One shared slot fixes this: the control falls to 14.7%.
5. **Labels shrink.**
   - 6,179 papers are known on the team test, but only 1,568 are known at every level.
   - With "None of the above" offered, only 48.9% of the known papers both pick the true list when it is present
     and pick "None" when it is removed.
6. **The format matters.**
   - **Yes/no.** One list at a time, the model is conservative: it says yes to 39% of true lists. It also
     separates true from wrong lists less well than joint choice (AUC 0.793 vs 0.896 at L1).
   - **Likelihood with the PMI correction.** Against other papers' teams it nearly matches multiple choice (0.877).
     Against the model's own wrong lists it fails (0.574 vs 0.709 for choice), and falls below chance at 0-2
     citations (0.41).
7. **Reliability check.** Of the 222 recalled papers, 1 is not recognized at L1, 21 at L5 and 33 at L4.

**Selection scores** (test split, 6,374 papers; within-paper AUC, true vs false candidates, and top-1 hit rate):

| Score | AUC | Top-1 |
|---|---|---|
| Sample count (of 50) | 0.744 | 0.433 |
| P(True) | 0.603 | 0.304 |
| log P(author \| title) | 0.690 | 0.382 |
| PMI-corrected likelihood | 0.598 | 0.221 |
| Authors to title, log P(title \| author) | 0.640 | 0.383 |
| Count + authors to title (fitted on tune) | 0.773 | 0.473 |

Adding the authors-to-title score to the count raises the AUC by 0.028 [0.022, 0.035] and top-1 by 4.1 points
[2.3, 5.9].

**What this means for the team.**
- **Labels.** Report AUC next to the 3-of-4 rule, and read every label against the title-swapped control.
- **The cleanest set.** Papers known at every level that also pass the catch trials are the cleanest cases of
  knowledge held but not recalled.
- **Recognition carries information that generation probability lacks.** This is the premise of
  generate-then-select.
- **The black-box bar.** Counting plus authors-to-title scoring is the bar that white-box methods should beat at
  equal compute.

**Not done.** The GPT-4o replication of the first test needs an OpenAI API key, which this project does not have.

## Talk script (about 4 minutes)

Since the last update I finished the recognition test we proposed: every distractor level, two controls, catch
trials, and two other question formats, on all 9,108 papers.

First, the ladder.
- At L0 the wrong options are random names from the paper's field, the design of the first team test.
- L1 uses the real author teams of other papers, which is the team test today.
- L2 also matches the publication year.
- L3 matches how famous the team is.
- L3t takes the teams of the most similar titles.
- L4 swaps one co-author for a real collaborator of the first author.
- L5 uses the model's own most frequent wrong answers.

For each level there are two numbers. One is the share of papers the model gets right in at least three of four
option orders. The other is the AUC of the true list against the wrong ones.

The first lesson is about measurement. With another paper's title, about 16 percent of papers still pass the
three-of-four rule at every level. The AUC does not have this floor: it stays near 0.5. So we should report AUC next
to the count.

Second, surface cues matter, but each one only a little. Random names leak the most: with the title hidden, 37
percent of papers still pass. Matching the topic costs 5 points, the year 3.5, and fame about 2.

Third, what is really hard is the exact team. When one co-author is swapped for a real collaborator, recognition
falls from 70 to 36 percent. With the model's own wrong lists it falls to 41. Even for papers with more than four
thousand citations, only 72 percent pass L4.

Along the way we found that the collaborator swap in the original paper leaks. If each wrong list swaps a different
position, the true list is simply the one whose names all appear in the other options. Then 41 percent of papers
pass even with the wrong title. Swapping the same position in all three lists fixes this.

Fourth, the labels shrink. 6,179 papers are known on the team test, but only 1,568 are known at every level. And
when we add "None of the above", only half of the known papers pick the true list when it is there and "None" when
it is not.

Fifth, the format matters.
- Asked about one list at a time, the model is conservative, and it discriminates worse than when it compares four
  lists.
- The likelihood of a list works almost as well as multiple choice against other papers' teams.
- But likelihood fails against the model's own wrong answers, which the model finds just as likely. At the lowest
  citation bin it is below chance.
- Choosing still works there. This is the core assumption of generate-then-select: recognition knows something that
  generation probability does not.

Finally, selection. For each paper's top ten sampled names, counting how often a name appears is still the best
single score. Asking the model with P(True) does worse, and so does its likelihood for the name. The one score that
adds to counting is the reverse direction: how likely the title is after the author's name in a reference list.
Together they raise the AUC from 0.74 to 0.77, and the top-1 hit rate by four points.

So for the team: report AUC, use a hard label, and treat counting plus reverse scoring as the black-box bar that
white-box methods should beat.
