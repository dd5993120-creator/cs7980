# Minyan's slides in the team's final talk (2026-12-14)

Two new slides for the team deck (Hana's "Capstone-ELM" deck), right after slide 03 (multiple choice), so that
Minyan presents 03, 04 and 05 in one block before Zhiqi. Hana's slides from 04 on move down by two (04 → 06, ...,
16 → 18). The slides are docs/slides/Team_final_Minyan_slides.pptx, built by tools/slides/build_team_final.js in the
team deck's layout; their speaker notes come from the "## Script" part below. Numbers come from RESULTS.md and
data/outputs/*/analysis.

Minyan speaks for almost 4 minutes at 140 words a minute: slide 03 as the team wrote it (about 200 words), then
the two slides below (330 words).

## Slide 03: a new last sentence

The team's script for slide 03 ends: "So next, we skip the options and look inside the model directly." Replace that
sentence with:

"But when the model picks the right list, does it remember the paper, or only who works in its field? We tested
that with fake titles."

The handover to Zhiqi moves to the end of slide 05.

## Summary slide: one line to add

For Hana's summary slide (15, then 17), a fifth point:

"Asking in another form gets more out: one BibTeX answer gives 5.6% on Qwen3-32B (chat answer 3.1%), and 10.4% on
Gemma 4's base version."

## Script

### 04 Fake titles

*About 1 min*

For every paper we also wrote a fake title on the same topic, a paper that does not exist. We checked 292 of them
on Semantic Scholar, and none of them is a real paper.

If the model remembers the paper, a fake title should break its answer. Two examples. For "General theory of
natural equivalences", the model names Eilenberg and MacLane for the real title and for the fake one, so knowing the
field is enough. For TreeDyn, it names four of the five authors for the real title and none for the fake one. That
answer comes from the paper itself.

Over all papers, the fake title keeps 88 percent of the multiple-choice score, but only 43 percent of the true names
the model writes. A reworded title keeps 86 percent, so it is not just the wording, and the other models behave
the same way.

So most multiple-choice "knowing" is knowing the field. But for some papers the memory is real. Can we get more of
it out?

### 05 Asking differently

*About 1.25 min*

Here is one way. Instead of the chat question, we write the start of a BibTeX entry, the format of a bibliography
file, after three complete example entries, and the model fills in the authors.

For "Bidirectional recurrent neural networks", the chat answer invents two names. The BibTeX answer names both
true authors, Schuster and Paliwal.

On 6,374 test papers, one BibTeX answer from Qwen3-32B reaches a recall of 5.6 percent, against 3.1 for the chat
question. That is above every way we tried of picking among fifty sampled answers; the best reached 5.2. Gemma 4's
base version, the model before chat tuning, reaches 10.4 percent with one BibTeX answer, while its chat version's
chat answer gets 1.6. A plain publication list gives the same base model only 4.3, so most of the gain comes from
the BibTeX form.

So the chat answer understates what the model remembers. Next, Zhiqi skips the options and looks inside the model
directly.
