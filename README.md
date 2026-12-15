# Generate-then-Select

Minyan Xu's track of the CS 7980 research capstone "Enhancing Memory of LLMs" (Northeastern University, fall 2026).

Ask a language model who wrote a paper, and it mostly invents names. Asked who wrote "Bidirectional recurrent neural
networks" (1997), Qwen3-32B answers "Shun-ichi Amari; Shunji Kurita"; the authors are Mike Schuster and Kuldip
Paliwal. Yet in a four-way multiple choice the same model often picks the true author list. This track measures how
much of a model's memory of who wrote a paper its chat answer leaves out, and compares ways to get more of it out:
sampling many answers and then selecting names among them (generate-then-select), asking in other written forms,
and reading the model's hidden state.

The data are the 9,108 papers with known authors from Dreaming Up Authors (Zhong et al., EMNLP 2026). Rules are
tuned on 30% of them, and results are on the other 6,374 papers. Recall is the team's measure, 1 − HR2: true ÷
(true + invented + missed) names.

## Final deliverables

- **Report:** [docs/paper/Enhancing_Memory_of_LLMs_final.pdf](docs/paper/Enhancing_Memory_of_LLMs_final.pdf), the
  team's final report (17 pages), from `docs/paper/final_report.tex`. Its steering, lens-readout and forced-start
  sections summarize the other tracks' results as the team presented them on 12/14. `docs/paper/sigconf.tex` is the
  shared team paper with this track's sections only.
- **Poster:** [docs/poster/poster.pdf](docs/poster/poster.pdf) (48 × 36 in), with a one-minute pitch in
  [docs/poster/pitch.md](docs/poster/pitch.md).
- **Final talk (2026-12-14):** the team presented one deck. This track's two added slides (fake titles, asking
  differently) are [docs/slides/Team_final_Minyan_slides.pdf](docs/slides/Team_final_Minyan_slides.pdf), with their
  script in [docs/slides/Team_final_Minyan_script.md](docs/slides/Team_final_Minyan_script.md). The track's own
  9-slide talk is [docs/slides/Generate_then_Select_Update5.pdf](docs/slides/Generate_then_Select_Update5.pdf), with
  its script in [docs/slides/Generate_then_Select_Update5_script.md](docs/slides/Generate_then_Select_Update5_script.md).
- **Video (3:33):** [docs/video/Generate_then_Select_video.mp4](docs/video/Generate_then_Select_video.mp4), with its
  script in [docs/video/Generate_then_Select_video_script.md](docs/video/Generate_then_Select_video_script.md). A
  2:22 cut from the same takes (scenes 1, 4, 5, 6 and 8) is
  [docs/video/Generate_then_Select_video_short.mp4](docs/video/Generate_then_Select_video_short.mp4).
- **All results:** [RESULTS.md](RESULTS.md), sections 1 to 10.

## What the track found

1. **Chat answers understate what models remember.** Qwen3-32B's chat answers recall 3.1% of the true authors. It
   picks the true author list in a four-way multiple choice for 69.5% of the papers, and for 88% of those its chat
   answer names no true author.
2. **Asking beats selecting.** One BibTeX answer after three example entries (5.6%) beats every method that selects
   among 50 sampled answers (at most 5.2%), from one answer instead of 50. Gemma 4 31B's base version (before chat
   tuning) recalls 10.4% this way, against 1.6% for its chat version's chat answer. Most of that gap is the BibTeX
   form: asked for a publication list, the same base version recalls 4.3%.
3. **Multiple-choice "knowing" is mostly topic knowledge.** Given a fake title on the same topic, Qwen3-32B (8-bit
   weights) still picks the true author list for 64.2% of the papers (72.8% with the real title), but the true names
   in its BibTeX answer fall from 22.1 to 9.5 per 100 papers.
4. **Choosing is not the bottleneck; generating true names is.** Selection cuts invented names by 78% (516 → 113 per
   100 papers) but raises recall only to 4.7%. A linear probe on the hidden state ranks true candidates above false
   ones better than counting does (ranking AUC 0.780 against 0.744, and 0.508 with another paper's title), yet lifts
   recall only to 5.2%: a true author is among the ten candidates for just one paper in five. The best combination
   of signals reaches 6.6%, twice the chat answer.
5. **The gains are on well-cited papers.** For papers cited 32 times or fewer (44% of the test papers), every method
   stays under 1%. Newer models are weaker but show the same pattern (Qwen3.8-27B: 1.8% chat, 2.9% BibTeX).

## Repository layout

- `src/gts/`: prompts and question formats, name matching (with the release's matcher), multiple-choice items,
  fake-title variants, selection, and the vLLM generation code.
- `colab/`: the scripts that ran on Colab GPUs through vLLM.
- `tools/`: item builders, analysis scripts (`analyze_*.py`), the Colab job scripts (`s5_*.sh`), and the builders
  of the slides (`tools/slides/`), the poster (`tools/poster/`) and the video (`tools/video/`).
- `data/`: the benchmark copy (`release/`), multiple-choice items, the split, and every model output (`outputs/`,
  described in its README).
- `docs/`: the paper (LaTeX source and dated PDFs), poster, slides and talk scripts, video, plans, and the project's
  chat history (`docs/chat/`).
- `third_party/dua/`: the release's matcher and multiple-choice prompt (MIT); the data terms are in `DATA_LICENSE.md`.
- `tests/`: unit tests.

## Reproducing

- Python 3.10+ with the dependencies in `pyproject.toml`; nameparser and Unidecode are pinned so that scores match
  the release. The analysis scripts also use scikit-learn, and the figures matplotlib. Run the tests with
  `python -m pytest -q`.
- Generation needs a GPU: the scripts in `colab/` ran Qwen3-32B, Qwen3.8-27B and Gemma 4 31B through vLLM on Colab
  (in session 5 driven by `tools/s5_pipeline.sh`). All their outputs are in `data/outputs/`, so the analysis
  scripts run on a CPU. They rebuild the cache `data/outputs/g4_bf16/analysis/pools.pkl` (173 MB), which is not in
  the repository.
- Paper: `tectonic -X compile final_report.tex --outdir build` in `docs/paper/` (`sigconf.tex` builds the same way).
- Slides: `npm install` in `tools/slides/`, then `node tools/slides/build_update5.js` (pptxgenjs);
  `node tools/slides/build_team_final.js` builds the two slides for the team deck.
- Poster: `python tools/poster/build_poster.py` (matplotlib draws the charts; Microsoft Edge prints the HTML to PDF).
- Video: `python tools/video/build_video.py --audio docs/video/audio` (pymupdf, Pillow, numpy and imageio-ffmpeg;
  faster-whisper, if installed, times the captions). Add
  `--scenes 1,4,5,6,8 --out docs/video/Generate_then_Select_video_short.mp4` for the 2:22 cut.
