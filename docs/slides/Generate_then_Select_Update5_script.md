# Talk outline and script: Generate-then-Select, results since November 24 (Minyan Xu)

Nine parts, one slide each if you make slides. The script runs about 1,480 words, about 10.5 minutes at 140 words a
minute. Every number comes from RESULTS.md section 10 and the analysis files under data/outputs/. The figures named
under "Show" already exist, in docs/poster/figs/ unless noted.

Short version (about 6.5 minutes): parts 1, 2, 3, 8 and 9. At the end of part 3, add: "Combining cheap signals, such
as votes across the question formats, reaches 6.6 percent, and the probe adds only 0.1 on top."

## Outline

**1. Where we were on November 24**
- Task: title and year in, author list out. Recall = right ÷ (right + invented + missed) names.
- Qwen3-32B: chat 3.1%. One BibTeX answer: 5.6%, above 50 samples with the best selector (4.7%).
- Votes of 5 question formats: same recall with a third of the invented names. First author first: +0.6 points.
- Waiting for a GPU then: fake titles and the probe. Both are done, plus newer models, two BibTeX checks and Gemma 4's
  pretrained model.
- Show: the BRNN example (chat answer against BibTeX answer).

*Part 1: Does the model remember the paper?*

**2. Multiple-choice "knowing" is mostly knowing the field**
- Question: is it memory of this paper, or of who works on its topic? Each paper gets a fake title on the same topic.
  We checked 292 on Semantic Scholar and none matched a real paper.
- Examples: Eilenberg and Mac Lane come back for both the real and the fake title (topic knowledge). For TreeDyn, the
  model names 4 of the 5 authors for the real title and none for the fake one (memory of the paper).
- Qwen3-32B: multiple choice 73% → 64% of papers (88% kept). True names in its BibTeX answers: 22.1 → 9.5 per 100
  papers (43% kept).
- The same on Qwen3.8 (half kept) and Gemma 4's pretrained model (42%). A reworded title costs Qwen3-32B 14% and Gemma
  4's pretrained model nothing.
- Meaning: claim memory of a paper only with the strict "hard-known" label.
- Show: fake_titles.svg.

*Part 2: Is choosing the bottleneck?*

**3. The hidden state marks true names, but selection gains little**
- Question: does the model's internal state know which of its sampled names are true?
- Setup: the 10 most frequent names in 50 chat samples. A linear probe reads the hidden state at each name.
- Examples: in BRNN's samples Amari comes up 40 times and Schuster twice, and the probe ranks Schuster first. For the
  Stroop review it ranks MacLeod above Stroop.
- Ranking AUC: 0.78 for the probe against 0.74 for counting. With another paper's title it falls to 0.51 (chance), so
  it reads memory of this paper.
- Recall: 4.7% → 5.2% (+0.5 [+0.3, +0.7]), still below one BibTeX answer (5.6%).
- Why so little: a true author is among the 10 candidates for only 20% of papers (7% of papers cited ≤ 32 times).
- Show: probe.svg.

**4. Combining cheap signals gives 6.6%; the probe adds 0.1**
- First author first works when the first name is right. The best single signal for picking it is the votes of the
  five formats.
- Example: the Horodecki paper. Peres comes first in 23 of 50 first-author samples, but 4 of 5 formats name Horodecki.
  Starting from Horodecki, the model writes the whole team.
- Best combination: 6.6% (+1.0 [+0.8, +1.3] over BibTeX, more than twice the chat answer). The probe adds
  +0.1 [−0.1, +0.2].
- Ceiling, picking with the answer key: 9.0%. A true author is among the top 3 first names for only 14% of papers.
- Meaning: the bottleneck is generating true names.
- Show: hero_qwen.svg (the "Combine signals" rows).

*Part 3: How general is "ask well"?*

**5. The BibTeX result is not an accident**
- 3 random example sets: 5.6 / 5.3 / 5.5% against 5.6%. All of them beat chat and the 50-sample selector.
- The same run repeated: same recall, though only 73% of answers are identical. 8-bit weights match 16-bit (5.5% against 5.6%).
- Show: a 4-row table.

**6. Newer models: weaker, same pattern**
- Qwen3.8-27B and Gemma 4 31B (chat version), in 16-bit. Chat: 1.8% and 1.6%, against 3.1%.
- Multiple choice: still 67% and 54% (Qwen3-32B 70%). Of the papers they "know", the chat answer names no true author
  for 93% (Qwen3-32B 88%).
- Qwen3.8 with BibTeX: 2.9% (+1.2), with the gain on well-cited papers. 4-bit weights had cost it a third of its recall.
- Gemma 4's chat version: half of its chat answers loop ("S. S. S."). It does not continue raw BibTeX; we fixed a
  missing start token, and the answers were still unusable.
- Show: the models table (poster, card 8).

**7. Asked inside the chat, the BibTeX form fails**
- The example entries go in the user's message. The reply starts at `author = {`.
- Placeholders: Gemma 90% ("Author, Name"), Qwen3-32B 66% ("???", empty).
- Gemma: 1.6% → 2.1%. Qwen3-32B: 3.8% inside the chat against 5.6% as raw text.
- Meaning: the gain needs raw-text continuation, as in a .bib file.
- Show: the placeholder examples.

**8. Gemma 4's pretrained model gives 10.4%, the best single answer**
- Example, Adler et al. (2000):

  | How it was asked | Answer |
  |---|---|
  | Chat version, chat question | "Stella Frost; Kirsten S. Moore; …" |
  | Chat version, BibTeX inside the chat | "Author, Name" |
  | Pretrained model, BibTeX | all four authors |
  | Pretrained model, fake title | ten other people |

- 10.4%, against 1.6% (chat version) and 5.6% (Qwen3-32B). 37.8% for papers cited 513+ times, and 9 times the true
  names of the chat version.
- Same model, by format: list 4.3% (Qwen3-32B: 4.2%), BibTeX without examples 9.0%, with examples 10.4%. So 6.1 of the
  8.8 points come from the BibTeX form. The other 2.7 cannot be split between model version and format.
- The fake title keeps 42% of the true names; a reworded title keeps all of them.
- Show: gemma.svg and the Adler table (poster, card 6).

**9. Takeaways and what's left**
- Chat answers understate memory: Gemma's shows about a ninth of what its pretrained model writes. One BibTeX answer is
  a free baseline.
- Multiple-choice knowing is mostly topic knowledge, so use hard-known.
- Selection signals are real but small. Generation is the bottleneck.
- Done: all of it is in the draft paper (14 pages) and the main results are on the poster. Left: the probe inside the
  BibTeX prompt (an optional GPU run), fake titles on the hardest multiple choice, more pretrained models.

## Script

### 01 Where we were on November 24

*About 1.25 min*

A quick reminder first. We give a model a paper's title and year and ask who wrote it. Our measure is recall: the
right names divided by the right, invented and missed names together.

Asked in chat, Qwen3-32B scores 3.1 percent. On November 24, our best finding was a different way of asking. We ask
for a BibTeX entry, the format of a bibliography file, after three examples. One such answer scores 5.6 percent. That
beats fifty sampled chat answers with our best selector, at 4.7. Letting five question formats vote kept that recall
with a third of the invented names. Asking for the first author first added 0.6 points.

Two experiments were still waiting for a GPU: fake titles, and a probe on the hidden state. Both are done now. I also
ran several new checks on how general the BibTeX finding is. I'll go through it all in three parts. Does the model
remember the paper? Is choosing the bottleneck? And how general is asking well?

### 02 Multiple-choice "knowing" is mostly knowing the field

*About 1.75 min*

Part one. When the model picks the true author list in multiple choice, does it remember this paper? Or does it only
know who works on the topic? To find out, we gave every paper a fake title: a paper on the same topic that does not
exist. We checked 292 of them on Semantic Scholar and found no match.

Two examples. For General Theory of Natural Equivalences, from 1945, the fake title is A Categorical Approach to
Functorial Transformations. The model answers Eilenberg and Mac Lane to both, so knowing the field is enough. TreeDyn is
a 2006 paper on drawing and annotating trees. For the real title the model names four of its five authors, and for the
fake one it names none. That answer comes from the paper itself.

Over all test papers, the fake title barely changes multiple choice. Qwen3-32B still picks the true list for 64
percent of papers, against 73. But it names true authors less than half as often: 9.5 per hundred papers, against
22.1. The other models are alike. Qwen3.8 keeps half of its true names, and Gemma's pretrained model keeps 42 percent.
A reworded title, by contrast, costs Qwen3-32B 14 percent and Gemma's pretrained model nothing.

So multiple-choice knowing is mostly knowing the field. To claim memory of a paper, we use the strict hard-known label.
There, the wrong options also share the topic and most of the team.

### 03 The hidden state marks true names, but selection gains little

*About 1.25 min*

Part two: is choosing among the model's answers the bottleneck? We take the ten most frequent names in fifty chat
samples. Then we read the model's hidden state at each name and train a linear probe to say which names are true
authors.

Take Bidirectional Recurrent Neural Networks. In fifty samples, Amari comes up forty times, and Schuster, the true
first author, comes up twice. The probe ranks Schuster first. For a review of the Stroop effect, the samples prefer
Stroop himself, and the probe picks MacLeod, the real author.

Over all test papers, the probe ranks true names above false ones better than counting does: 0.78 against 0.74, where
0.5 is chance. And it reads memory of this paper. With another paper's title in the prompt, it falls to chance.

But recall goes only from 4.7 to 5.2 percent. That is still below one BibTeX answer. The reason is that a true author
is among the ten candidates for only 20 percent of papers, and for 7 percent of rarely cited ones. A name that was
never generated cannot be selected.

### 04 Combining cheap signals gives 6.6%; the probe adds 0.1

*About 1.25 min*

Next, we combined the signals we already had, with no new generation. Asking for the first author first works when the
first name is right, so how do we pick that name? The best single signal is the formats' votes: how many of the five
question formats name the person.

Take the 1996 paper on separability of mixed states, by three Horodeckis. In fifty first-author samples, Asher Peres
comes first twenty-three times, and Michal Horodecki ten times. But four of the five formats name Horodecki, and none
names Peres. With the votes, we start from Horodecki, and the model continues with the other two Horodeckis: the whole
team.

The best combination reaches 6.6 percent. That is one point above the BibTeX answer and more than twice the chat
answer, without the model's internals. The probe adds only 0.1 on top. Even picking the first name with the answer key
would reach only 9 percent. So the bottleneck is generating true names, not choosing among them.

### 05 The BibTeX result is not an accident

*About 0.75 min*

Part three: how general is asking well? First, was the BibTeX result an accident of the three examples I picked by
hand? I drew three other sets at random. Recall was 5.6, 5.3 and 5.5 percent, against 5.6 for the original. Every set
beat both the chat question and the fifty-sample selector. When I ran the original set again, recall was the same,
though only 73 percent of the answers were identical word for word. Greedy decoding is not exactly repeatable, but the
average is stable. We also ran Qwen3-32B with 8-bit weights when no large GPU was free. It recalls the same as with
16-bit weights: 5.5 against 5.6.

### 06 Newer models: weaker, same pattern

*About 1.25 min*

Second, newer models. We ran Qwen3.8-27B, released in August, and the chat version of Gemma 4 31B, both in 16-bit. In
chat, both recall about half as much as Qwen3-32B: 1.8 and 1.6 percent, against 3.1. Yet in multiple choice they still
pick the true list for 67 and 54 percent of papers. Of the papers they know, their chat answer names no true author
for 93 percent, against 88 for Qwen3-32B. On the newer models, the gap between knowing and saying is wider.

The BibTeX question helps Qwen3.8 as it helps Qwen3-32B: 2.9 percent, with the gain on well-cited papers. Our earlier
4-bit run had cost it a third of its recall.

Gemma's chat version has two problems. Half of its chat answers loop until the length limit, like "S. S. S.". And it
does not continue raw BibTeX text. We found and fixed a missing start token, but the rerun was still junk. So for that
version, we report only the chat answer and multiple choice.

### 07 Asked inside the chat, the BibTeX form fails

*About 1 min*

Third: can we ask for BibTeX inside the chat? That is the only way to ask Gemma's chat version. We put the three
example entries in the user's message and started the model's reply at the author field.

Both models mostly wrote a placeholder. Gemma wrote "Author, Name" or similar for 90 percent of papers. Qwen3-32B wrote
something like three question marks, or nothing, for 66 percent. Gemma's recall rose only from 1.6 to 2.1 percent.
Qwen3-32B can be asked both ways: it got 3.8 percent inside the chat, against 5.6 as raw text.

So the BibTeX gain comes from continuing raw text, the way bibliography files appear in pretraining data. Asked as an
instruction, the entry reads like a form, and the model leaves the field blank when unsure.

### 08 Gemma 4's pretrained model gives 10.4%, the best single answer

*About 1.5 min*

Finally, the biggest result. Gemma 4's pretrained model, the version before chat tuning, does continue raw text. So we
asked it the BibTeX question.

Take a well-cited paper from 2000 on subjective social status, by Adler, Epel, Castellazzo and Ickovics. The chat
version answers Stella Frost, Kirsten Moore, and more. Asked for BibTeX inside the chat, it writes "Author, Name". The
pretrained model writes all four authors. For the fake title, it names ten other people, so this answer comes from the
paper.

Over all test papers, the pretrained model recalls 10.4 percent, the best single answer of the project. The chat
version gets 1.6, and Qwen3-32B gets 5.6. On papers cited more than 512 times, it reaches 38 percent.

Is that the model or the BibTeX form? On the same pretrained model, a plain publication list gives 4.3 percent, about
the same as Qwen's list. So 6.1 of the 8.8 points come from the BibTeX form. We cannot split the other 2.7, because
neither version can be asked the other's way.

So the memory is in the weights. Gemma's chat answer shows only about a ninth of the true names its pretrained model
writes.

### 09 Takeaways and what's left

*About 1 min*

To sum up. One: chat answers understate what models remember, sometimes by a lot. Compare every method with one BibTeX
answer, because it is a free baseline. Two: multiple-choice knowing is mostly knowing the field, so use the strict
label to claim memory of a paper. Three: selection signals are real, the probe included, but they are small. The
bottleneck is generating true names, not choosing among them.

All of this is in the draft paper, and the main results are on the poster. Three things are left. One is an optional
GPU run that reads the probe inside the BibTeX prompt, though the combined analysis leaves it little room. The others
are fake titles on the hardest multiple choice, and more pretrained models. Thank you.
