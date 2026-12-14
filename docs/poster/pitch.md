# One-minute pitch (about 160 words)

Ask a language model who wrote a paper, and it mostly makes up names. Qwen3-32B's chat answers score
3% recall. Yet in a four-way multiple choice, it picks the true author list for nearly 70% of papers.
So is the memory there, just not coming out?

We tried four ways to get it out, on 6,374 test papers. One: ask in chat. Two: sample 50 answers and
keep the credible names, using counts, a reverse check, and a probe on the model's hidden states.
Three: ask for raw text, such as a BibTeX entry. Four: combine those signals.

The surprise is that one BibTeX answer beats every sampling method. With Gemma 4, the base version's
BibTeX answer reaches 10.4%. That is more than six times what the chat version's answer gets.

We also found that multiple-choice "knowing" is mostly knowing the field. Give the model a fake title
and it still picks the real authors almost as often, but it names them less than half as often.

Takeaway: chat answers understate what models remember. The hard part is generating true names, not
choosing among them.

# Likely questions

- **What is recall here?** The team's measure, 1 − HR2: true names ÷ (true + invented + missed). It is
  0 when no true author is named.
- **Why does BibTeX help?** Our reading is that bibliography files pair titles with author lists in
  pretraining text, so the model continues them from memory. Within one model, the form alone gives
  +6.1 points over a publication list (Gemma 4 base). Gemma's chat and base versions differ too, and 2.7
  of its 8.8 points cannot be split between the version and the question form.
- **The probe ranks names well. Why not use it?** It ranks better than counting (AUC 0.78 vs 0.744),
  but it lifts recall only from 4.7% to 5.2%. A true author is among the top three first names for only
  14% of papers, so there is little to pick from.
- **Recall is still low. Why?** Most papers are rarely cited. On papers cited 32 times or fewer, every
  method stays under 1%. On papers cited 513+ times, the best combination reaches 22.3% on Qwen3-32B,
  and Gemma 4 base's BibTeX answer reaches 37.8%.
- **Are the fake titles really fake?** None of the 292 we checked is on Semantic Scholar.
- **Does it generalize?** We tested 3 models from 2 families. The newer Qwen3.8-27B is weaker but shows
  the same pattern: 1.8% in chat and 2.9% with BibTeX.
- **What's next?** Read the probe inside the BibTeX prompt to pick the first author, run fake titles on
  the hardest multiple choice, and test more base models.
