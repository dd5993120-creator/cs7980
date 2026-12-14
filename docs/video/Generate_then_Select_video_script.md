# Video script: Language models remember more authors than they say (Minyan Xu)

The video is docs/video/Generate_then_Select_video.mp4: 3:33, 431 words of narration, my track only, as on the
poster. Every number is on the poster (docs/poster/poster.pdf) and comes from RESULTS.md.

**How it is made.** One recorded take per scene (docs/video/audio/1.m4a to 8.m4a, recorded 2026-12-13) over crops of
the poster's cards, with the narration below burned in as captions; tools/video/build_video.py builds it. The
narration below is what the takes say, so the captions match the voice; where a take was worded differently from
the plan, the plan is kept above the narration as "Planned wording". Times are those of the built video.

**Slides instead of the poster.** Where noted, a slide of the 12/14 deck (docs/slides/Generate_then_Select_Update5.pptx)
shows the same thing.

## 1. The problem (0:01–0:31, 52 words)

**On screen:** the poster's header, then card 1: the question, Qwen3-32B's answer and the true authors.
(Slides: 01, left card.)

**Planned wording (the take says it differently):** Hi, I'm Minyan Xu. This is my part of our CS 7980 capstone,
Enhancing Memory of LLMs. Ask a language model who wrote a famous paper, and it often invents the names. Asked about
"Bidirectional Recurrent Neural Networks", from 1997, Qwen3-32B answers Shun-ichi Amari and Shunji Kurita. The real
authors are Mike Schuster and Kuldip Paliwal.

**Narration:**
This is my part of our capstone, Enhancing Memory of LLMs. If you ask a language model who wrote a famous paper,
it often invents names. If we ask about "Bidirectional Recurrent Neural Networks", from 1997, Qwen3 will give you
a false answer. The real authors are Mike Schuster and Kuldip Paliwal.

## 2. The puzzle (0:32–0:58, 52 words)

**On screen:** card 1's three numbers: 3.1%, 69.5%, 88%.

**Narration:**
On 6,374 test papers, its chat answers score just 3.1 percent recall. Recall counts the right names against the
right, invented and missed ones. Yet in a four-way multiple choice, the model picks the true author list for about
70 percent of papers. So is the memory there, just not coming out?

## 3. Four ways to get it out (0:58–1:15, 34 words)

**On screen:** card 4, the four ways A to D.

**Narration:**
We tried four ways to get it out. Ask in chat. Sample fifty answers, keep the credible names. Ask for raw text,
like a BibTeX entry in a bibliography file. And combine these signals.

## 4. Asking beats selecting (1:15–1:44, 63 words)

**On screen:** card 5's chart, from the top: the chat question, count + reverse check, BibTeX with 3 examples, best
combination. (Slides: 01 and 04, right.)

**Narration:**
The surprise is that how we ask matters more than how we select. Selecting from fifty samples lifts recall from 3.1
to 4.7 percent and cuts the invented names by more than three quarters. But one BibTeX answer reaches 5.6.
Combining cheap signals, such as votes across the five question forms we tried, reaches 6.6. This is more than
twice the chat answer.

## 5. Gemma 4's base version (1:44–2:18, 69 words)

**On screen:** card 6: the Gemma chart, then the example table. (Slides: 08.)

**Narration:**
On Gemma 4, the gap is bigger. Its chat version recalls 1.6 percent. Its base version, before chat tuning, gives one
BibTeX answer with about 10.4 percent, our best single answer. For this paper, the chat version invents names, and
the base version writes all four authors. A plain publication list gives the same base model only 4.3 percent. So
most of the gain comes from the BibTeX form.

## 6. Knowing is not remembering (2:19–2:42, 57 words)

**On screen:** card 7: the two "kept" bars, 88% and 43%. (Slides: 02.)

**Narration:**
But what does "knowing" a paper mean? We gave every paper a fake title on the same topic. In multiple choice,
Qwen3 still picks the true list for 64 percent of papers, against 73 percent for the real title. Yet it names true
authors less than half as often. So multiple-choice knowing is mostly knowing the field.

## 7. Choosing is not the bottleneck (2:43–3:09, 64 words)

**On screen:** card 9's probe chart. (Slides: 03.)

**Narration:**
Is choosing among the answers the bottleneck? A probe on the model's hidden state tells true names from false ones
better than counting, and only for the paper's own title. But it lifts recall only from 4.7 to 5.2 percent, because
a true author is among the ten candidates for just one paper in five. A name the model never writes cannot be
selected.

## 8. Takeaways (3:10–3:30, 40 words)

**On screen:** the takeaways strip at the bottom of the poster. (Slides: 09.)

**Narration:**
Three takeaways. Chat answers understate what the model remembers, so compare every method with one BibTeX answer.
Multiple-choice knowing is mostly knowing the topic. And the hard part is generating true names, not choosing among
them. Thank you for watching.
