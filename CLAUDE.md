# CLAUDE.md: Generate-then-Select track (Minyan Xu)

CS 7980 Research Capstone (Northeastern), team project "Enhancing Memory of LLMs".
Instructor and advisor: Yifan Hu. Teammates: Hana Feng (activation steering), Zhiqi Zhang (J-Lens).
The claude.ai history behind this project is in docs/chat/ (part 1 verbatim, part 2 summarised).

## How to work
- Reply to the user in Chinese. Write code, comments, slides and paper text in English.
- Never invent or estimate results. If a run is unfinished, say so.
- Check every new reference before adding it; the course penalises hallucinated citations.
- Shared LaTeX (docs/paper/sigconf.tex): never change teammates' text; append BibTeX at the end of references.bib.
- Never ask for or use the user's Google password. Colab runs go through the official Colab CLI after the user signs in.

## Decisions (2026-10-25)
- Work independently of Hana for now: no team labels, splits or Step 1 outputs. We rebuild the labels with the team's rules.
- Data and code come from the Dreaming Up Authors release (local copy: C:\Users\asc\Downloads\dreaming-up-authors-code-v0 1).
  Copied here: data/release/eval_sample_9108.csv.gz (9,108 papers) and qwen3_32b_greedy_scored.tsv.gz
  (the paper's own Qwen3-32B run: bf16, thinking off, greedy, max 96 new tokens).
- Model: Qwen3-32B through vLLM on a Colab A100. bf16 when the GPU has 80 GB and the disk has room for 61 GiB of
  weights; otherwise the official FP8 checkpoint (weight-only on Ampere). The run metadata records which.
- Open question: the paper's Section 7 Qwen prompt, verbatim (gts/prompts.py): zero-shot system + user message,
  semicolon-separated names, thinking off. So the shipped greedy run is a ready-made default-answer baseline.
- Sampling: 50 lists per paper, T=1.0, top_p=1.0, no top_k, max 96 new tokens, a fixed seed per paper.
  No truncation, so rare true authors are not cut from the distribution.
- Matching: the vendored matcher (gts/dua_matcher.py = the release's scholar_utils.py) with nameparser==1.1.3 and
  Unidecode==1.3.8. tests/test_reproduce_shipped.py reproduces all 9,108 shipped (M, H, U) rows exactly; newer
  nameparser changes 2 of them.
- Multiple choice: the paper's mc_recognition prompt; 4 cyclic option orders; every name rendered "F. Lastname" in ASCII;
  the answer is read from the first token's log-probabilities over A-D.
  - real_team: three teams of other papers, same field and author count (built: data/mc_items/real_team.jsonl.gz).
  - own_sample: wrong lists the model sampled for the paper (to build after the sampling run).
  - Controls on a stratified subset (up to 10 papers per field x bin, 1,023 papers): title hidden, title swapped.
- Labels (team rules, our data): recalled = greedy HR2 <= 0.5; otherwise known = right in >= 3 of 4 orders,
  notsure = 2, unknown = 0-1. Pure guessing reaches >= 3 of 4 for about 5% of papers.
- Unit for comparison with steering: true authors named per 100 known papers.

## Layout
- src/gts/: data, prompts, matching, mc (items), generate (vLLM runners), dua_matcher (vendored).
- tests/: pytest; run `.venv/Scripts/python -m pytest -q` (venv uses system site-packages plus the pins above).
- tools/: build_real_team_items.py, make_colab_bundle.py (writes colab/gts_bundle.zip and the notebook).
- colab/: gts_bundle.zip, 01_generate_and_mc.ipynb (manual route), remote_steps.py (CLI route).
- data/outputs/: results downloaded from Colab (greedy/, samples/, mc_real_team/, run_meta.json).
- docs/: chat history, paper drafts, plans, slides from the claude.ai phase.
- tools/slides/build_update2.js: Minyan's Update 2 slides and talk script (docs/slides/Generate_then_Select_Update2.*).
- Update 3 slides (2026-11-16):
  - tools/slides/build_update3.js builds docs/slides/Generate_then_Select_Update3.pptx and its talk script.
  - The deck covers session 3 (catch trials, the L4r leak, the strict label, the three formats, selection scores).
    Each slide starts from the question its check answers, in plain words; the user asked for that.
  - tools/slides/render_wps.ps1 renders a deck to PNG through WPS and saves the PDF.
- Update 4 slides (2026-11-30, the work since 11/16; the user asked for a few slides in the old format):
  - tools/slides/build_update4.js builds docs/slides/Generate_then_Select_Update4.pptx, its PDF (through WPS) and
    _script.md (English talk script, also in the speaker notes; 1,197 words, about 9 minutes).
  - Seven slides: recap with the recall definition; how we ask (BibTeX beats 50 samples); votes across formats;
    first author first; invented titles (Qwen3-32B FP8 and Qwen3.8); exposure counts and the newer model; summary
    and plan (the probe and the bf16 new models marked WAIT).
  - It reads its numbers from the analysis files (tables and regexes that fail loudly when the text changes) and
    RESULTS.md's part A tables; its examples (BiRNN, the ADD extra-dimensions paper, place cells, Eilenberg and
    Mac Lane) were checked against the answers on 11-30.
- Poster (2026-12-07; the course asks for a PDF or a link, graded on story, technical content, results and a 1-minute
  pitch): docs/poster/poster.html, 48 x 36 in landscape, printed to docs/poster/poster.pdf by headless Edge through
  `python tools/poster/build_poster.py [--preview DIR]`; charts from real numbers in tools/poster/poster_figures.py
  (docs/poster/figs/*.svg; each source file is named next to its numbers). docs/poster/pitch.md: the 1-minute
  pitch and likely questions. The user's track only, their name only; no generated images.
- Talk outline and script (2026-12-10; the user asked for every new result since 11/24, in English, no slides):
  docs/slides/Generate_then_Select_Update5_script.md, nine parts (fake titles, the probe, the combined rule, bib3x,
  newer models in bf16, bib3chat, Gemma 4's pretrained checkpoint), about 10.5 minutes, with a 6.5-minute cut.
- Final-talk slides (2026-12-13, for the 12/14 talk): tools/slides/build_update5.js builds
  docs/slides/Generate_then_Select_Update5.pptx (then render_wps.ps1 for the PDF), nine slides in the Update 4
  template, one per script part. Its speaker notes are read from the script above, so edit the script and rebuild;
  it writes no _script.md. Numbers come from the analysis files and RESULTS.md section 10 (fail loudly). pptxgenjs
  styles all line series alike, so writeDeck() makes the probe chart's "Counting" series dashed; a value axis must
  start at a multiple of its major unit (from 0.45 the ticks read 0.5, 0.6, ... one step off).
- Video script (2026-12-13; the user gave no length, so about 3 minutes): docs/video/Generate_then_Select_video_script.md,
  eight scenes that walk through the poster's cards (the 12/14 slides named as stand-ins), the user's track only.
  Its narration (431 words, 3:33) is what the takes recorded on 2026-12-13 say.
- Video build: the user records the narration only (one take per scene); the pictures come from
  tools/video/build_video.py (poster crops via pymupdf, captions burned in, ffmpeg from imageio_ffmpeg; no system
  ffmpeg). Without --audio it writes docs/video/preview_silent.mp4 timed at 140 wpm; with --audio docs/video/audio
  (1.m4a to 8.m4a: copies of the Sound Recorder files in Documents/录音, mapped by recording order and length),
  docs/video/Generate_then_Select_video.mp4. Captions are the script's narration, so the narration must say what the
  takes say: check a new take with faster-whisper small.en (installed, model cached under ~/.cache/huggingface; run
  offline) and fix the narration, keeping the plan as "Planned wording". Caption changes come from Whisper's word
  timestamps snapped to energy pauses (Whisper stretches word edges over pauses, so its word times alone mislead),
  else a pause-fitting dynamic programme (--no-whisper). Shot list and crop rectangles are at the top of the script.
- Team report (2026-11-01):
  - docs/paper/sigconf.tex is the team paper. Our additions are the Data and Setup section, the
    generate-then-select parts of Methods, Results and Discussion, and the timeline. Teammates have bracketed
    placeholders.
  - docs/paper/generate_then_select_update.tex holds the same additions, with instructions for pasting them
    into the team's Overleaf.
  - The figures come from tools/paper_figures.py (docs/paper/figures/); `python tools/paper_figures.py formats`
    rebuilds one figure only.
  - references.bib is complete (2026-11-18): the 27 teammates' entries it lacked were rebuilt and checked against
    arXiv and the venue pages. yang2026rl's identity is inferred from the citing sentence; ask the teammate.
  - docs/paper/final_report.tex (2026-12-14) is the course hand-in, built to docs/paper/Enhancing_Memory_of_LLMs_final.pdf
    (17 pages). The user asked for it because the team's Overleaf would not be ready by the deadline. It is a copy of
    sigconf.tex. The abstract, the contributions, a conclusion and the comparison of the three families (Table
    tab:methods) are new. The steering, J-Lens and forced-start/PopQA sections are written from the teammates' 12/14
    final-talk slides (Downloads\Capstone-ELM-Update 3 (1).pdf), and figures/team_*.jpg are cut from those slides. Slide
    cells marked "running" are dashes; ITI and the random/label-shuffled controls are stated as not run. sigconf.tex is
    unchanged. Edit final_report.tex directly; the script that first generated it is not kept.
  - Compile locally: `C:\Users\asc\tools\tectonic\tectonic.exe -X compile sigconf.tex --outdir build` in docs/paper.
    The version prepared for Deliverable 5 (current report PDF) is docs/paper/Enhancing_Memory_of_LLMs_2026-11-18.pdf
    (11 pages; adds question formats, Figure fig:formats, a related-work paragraph on question format, the 11/18
    timeline).
  - 2026-11-24 (for the 11/30 draft; the user: if no GPU by midnight, write up the finished parts): session 5's
    finished parts are in (agreement across formats, first author first with Table tab:firstauthor, exposure,
    Qwen3.8-27B int4; Methods paragraphs, Discussion, Limitations, the timeline and Gantt at 11/25), 12 pages. Parts
    A and C are described as prepared and waiting for a GPU. New refs, checked: liu2024infinigram (arXiv, COLM 2024),
    olmo2 (arXiv 2501.00656), qwen38 (the blog post the Qwen3.8-27B model card asks to cite; the page itself is
    rendered by JavaScript). generate_then_select_update.tex BLOCK 2 is regenerated from sigconf.tex. Still no GPU
    at midnight, so this version is saved as docs/paper/Enhancing_Memory_of_LLMs_2026-11-25.pdf (12 pages; the build
    has no undefined references; the only overfull box is an empty 4 pt one acmart sets at \end{document}). Add A
    and C to the paper when their results come.
- Session 3 (2026-10-28):
  - tools/fetch_s2.py: Semantic Scholar authors, h-indexes and collaborators, written to data/external/.
  - tools/build_session3_items.py: the session's items.
  - tools/describe_session3_items.py: how the distractors came out.
  - tools/analyze_session3.py: the session's tables.
  - colab/session3.py: the steps run on Colab.

## Slides
- Font: Arial, the user's choice (as in their 2026-10-05 Generate_then_Select_Slides.pptx). The team's Google Slides
  deck uses Noto Sans KR, which this PC lacks: WPS then draws a handwriting font, and PDF export goes wrong too.
- The user opens decks in WPS. Check the real file, not a copy in another font: render it with WPS COM
  (KWPP.Application, Slides.Item(i).Export to PNG), save a PDF with SaveAs(path, 32), and list the PDF's fonts with
  PyMuPDF. Only ArialMT and Arial-BoldMT should appear.
- pptxgenjs gives chart text a Latin font only, so WPS draws ± and ’ in chart labels in DengXian; writeDeck() in the
  build adds the East Asian and complex-script fonts to the chart XML.

## Colab CLI
- Installed in .venv-colab (`.venv-colab/Scripts/colab.exe`); officially Linux/macOS only, but works on Windows here.
- Auth is oauth2 with a pasted code; the token is cached under ~/.config/colab-cli/. `colab skill` prints the agent guide.
- In Git Bash set `MSYS_NO_PATHCONV=1`, or remote paths like /content get rewritten to Windows paths.
- `colab exec` waits 30 s by default (`--timeout`); on timeout the kernel keeps running, BUT Colab deletes the runtime
  about 10 minutes after the last client disconnects, even mid-execution (lost two VMs this way on 2026-10-26; see
  github.com/googlecolab/colabtools/issues/5950). So run every long step with a client that stays connected:
  `echo 'step()' | colab exec -s gts --timeout 7000` as a background task (steps print an "alive" line every minute),
  and run tools/mirror_remote.sh <run_dir> alongside, which downloads each finished chunk, so a lost VM costs one chunk.
  To resume on a new VM, upload the mirrored chunks to /content/outputs/<dir>/ first; the runners skip existing chunks.
- GPUs on this account: A100 (40 GB standard; the 80 GB high-mem shape returned 503 on 2026-10-26), L4, T4, and
  G4 = RTX PRO 6000 Blackwell, 96 GB, 8.9 CU/h. H100 is not entitled. Use G4: bf16 fits, with HF_HOME on /dev/shm
  (87 GB) because the 113 GB disk is too small next to vLLM. vLLM 0.32.0, torch 2.13 (CUDA 13.0) installed fine.
- When no G4 is free: `bash tools/get_gpu.sh gts 115 1500` alternates G4 and A100 high-mem and logs every attempt to
  data/outputs/gpu_attempts.log. On 2026-11-17/18 G4 failed for hours: each assign POST hangs about 240 s, then 502
  (the CLI retries 3 times with 10/20/40 s backoff, so one `colab new` takes about 17 minutes); A100 high-mem gives
  503 within seconds and has never been obtained, so whether it has 80 GB is unverified. A probe at 04:50 got an L4
  in 5 s while the standard A100 hung 242 s and gave 502, so that 502 means the accelerator pool is full, not an
  account problem. CLI 0.8.0's allocation code
  (client.py) is the same as 0.7.5's; 0.8.0 makes `exec --timeout` an idle limit instead of a total deadline.
- Route: `colab new -s gts --gpu G4`, `colab install -s gts vllm nameparser==1.1.3 Unidecode==1.3.8`, upload
  colab/gts_bundle.zip to /content, `colab exec -f colab/remote_steps.py`, then load(), greedy_step(),
  samples_then_real_team(); build own_sample and ptrue items locally from the downloaded samples, upload them, then
  second_half(); download /content/outputs.tar.gz; always `colab stop -s gts` at the end.
- Lessons from session 3:
  - A background Bash command is capped at 2 hours. Chain steps so that no single launch runs longer.
  - To end a running chain early, overwrite its next step file with a no-op, then relaunch the rest with a fresh
    budget. Restart tools/mirror_remote.sh the same way.
  - `colab upload` works while the kernel is busy. So a keep-alive exec can wait for a marker file while items
    are still being built locally, and the VM is not dropped.
  - Prompt log-probabilities (run_score) go at about 5,500 prompt tokens/s on G4; prefix caching does not apply
    to them.
- data/outputs/fp8_40gb/ holds an earlier greedy run (FP8 on a 40 GB A100): aggregate scores match the paper's bf16 run
  (1,224 vs 1,202 true authors named; 220 vs 222 recalled), but only 24% of answers are identical (52% for bf16 on G4).

## Deadlines
Update 2 on 11/9, Update 3 on 11/16, draft paper on 11/30, final talk on 12/14 (Update 1 was 10/26).

## Status (2026-10-26)
Session 1 is complete: data/outputs/g4_bf16/ (bf16 on G4; see its run_meta.json and analysis/summary.md,
analysis/selection_summary.md). Cost 26.2 compute units including two lost VMs; balance 90.91.
- Default answers match the paper's bf16 run (1,211 vs 1,202 true authors named; 222 vs 222 recalled).
- Reachable true authors per 100 papers, net of the topic-matched baseline: 48.4 overall, 64.5 on real-team known
  papers, 12.9 on unknown; rises with citations (11.5 at 0-2 citations, 139 at 4097+).
- Real-team MC: >= 3 of 4 orders for 70.3% of papers; controls 23.8% (title hidden) and 15.7% (title swapped).
  The swapped control, not 5%, is the false-positive floor: consistent option preferences inflate >= 3 of 4.
- Own-sample MC (the model's own wrong lists): 41.2%; controls about the same as real-team.
- P(True) separates true from false candidates worse than frequency (pairwise AUC 0.606 vs 0.740). Frequency
  thresholds beat the default answer (e.g. names in >= 5 of 50 samples: 20.8 true and 185 false names per 100
  papers, versus 13.3 and 514), at 50x the generation cost; thresholds were fixed, not tuned.

Session 2 is complete too (data/outputs/s2/; analysis in data/outputs/g4_bf16/analysis/). RESULTS.md at the
root is the consolidated write-up. Compute units left: 60.50.
- Split v1 (data/splits/split_v1.csv): 2,734 tune / 6,374 test. Test numbers in RESULTS.md were scored once.
- Year-matched real teams: title-hidden control falls from 0.238 to 0.176 (floor 0.158).
- Candidate MC beats most-frequent by +3.0 points [+0.2, +5.8]; it rarely rejects all-wrong pools.
- At about 650 tokens, frequency over 20 samples ties CoT on HR2 and names more true authors (+3.2 per 100
  [+1.9, +4.4]) with fewer false names. At about 3,200 tokens, CoT x5 self-consistency has the best HR2.
- Coverage is not saturated at 50 samples (0.241 at 50, 0.299 at 100, 0.358 at 200 on the subset).

Session 3 is complete (2026-10-28; data/outputs/s3/; RESULTS.md sections 6-7). Cost 33.9 compute units; 26.59 left.
- The ladder (L0-L5, plus L3t and L4r) and its controls are in RESULTS.md section 6.
  - With another paper's title, AUC is about 0.5 at every level except L4r.
  - Known is 0.703 at L1, 0.358 at L4 (one co-author swapped for a real collaborator, shared slot) and 0.412 at
    L5.
  - The release's collaborator swap (L4r, a slot per option) leaks: title-swapped control 0.406.
  - Hard-known (known at every level): 1,568 papers. Labels: g4_bf16/analysis/session3_labels.csv.
- Catch trials (L1 + "None of the above"): 48.9% of L1-known papers pass both the hit and the rejection.
- Yes/no is conservative (39% Yes to true lists) and weaker than joint choice (AUC 0.793 vs 0.896 at L1).
- Likelihood:
  - The PMI of each list nearly matches joint choice against L1 (0.877).
  - It fails against the model's own wrong lists, L5 (0.574, against 0.709 for choice).
- Selection: authors-to-title scoring adds to frequency (AUC +0.028 [+0.022, +0.035], top-1 +4.1 points).
  Forward PMI and P(True) do not help it.
- Not done: the GPT-4o replication (no OpenAI API key).

Session 4 pilot is complete (2026-11-18; data/outputs/s4/; RESULTS.md section 9; paper tab:askformats). It asks
the question in other formats on the 1,023-paper control subset (src/gts/formats.py,
tools/build_session4_items.py, colab/session4.py, tools/analyze_session4.py). Cost 12.4 compute units; 14.17 left.
- BibTeX after three complete entries (bib3), one greedy answer: recall 9.2% vs 5.6% for the chat prompt (+3.6
  [+2.3, +4.9]), with 34.1 vs 21.3 true names per 100 papers. The gain is in papers with 513+ citations (+10.1).
- With bib3, 50 samples + count + authors-to-title add no recall (9.4 vs 9.3 on test). They only cut invented
  names, 428 to 104 per 100. bib3's greedy answer beats chat0's best selection by +1.6 [+0.1, +3.2].
- Plain BibTeX (bib0): 52% of greedy answers are "<NAME>" placeholders (anonymized BibTeX in pretraining).
- Cue: the true first author doubles the co-authors the greedy answer names (6.8% to 15.2%). Anchoring on the
  selector's top candidate does not help, and hurts when the candidate is wrong.
- Full-sample greedy run, done 2026-11-18 (data/outputs/s4all/; 2.9 compute units; 11.24 left). It ran
  `session4_full_greedy()` via `bash tools/launch_session4.sh gts "session4_full_greedy()"`, and was analyzed with
  `python tools/analyze_session4_full.py data/outputs/g4_bf16 data/outputs/s4all`.
  - One bib3 answer on the test split: +2.5 [+2.0, +2.9], from 3.1% to 5.6%.
  - Known papers: +4.6 [+4.0, +5.1], from 1.5% to 6.1%. Hard-known papers: +11.1.
  - It beats count + authors-to-title over 50 chat samples by +0.9 [+0.5, +1.3] on all test papers and by +2.0
    [+1.4, +2.5] on known papers. It is in the paper's tab:teamunit.
- A VM with no client connected is reclaimed within minutes of the last exec ending: download the outputs first.

Session 5 (started 2026-11-23, in progress; the user topped up to 111 CU and asked for all four "deeper"
directions, on a newer open model than OLMo 2 32B). Outputs go to data/outputs/s5/ (mirror of /content/outputs).
- A, title variants (src/gts/variants.py): Qwen3-32B writes a fake same-topic title and a paraphrase per paper;
  bib3 + chat greedy and the L1 MC with each. Question: memory of the paper or of its topic?
- B, decomposed generation (src/gts/decompose.py, format bib3f): 50 first-author samples in BibTeX, pooled and
  scored with authors-to-title, greedy continuations from the top 3 and from the true first author.
- C, hidden-state probe (colab/session5_probe.py, transformers in a restarted kernel): top-10 chat candidates
  (data/mc_items/s5_probe_cands.jsonl.gz from tools/build_session5_items.py), 8 depths, L2 logistic probes
  (out-of-fold on tune), plus a title-swapped control on the subset.
- D, newer models (colab/session5_new.py): Gemma 4 31B (google/gemma-4-31B-it) first, then Qwen3.8-27B; chat0 and
  bib3 greedy, fake/para titles, real-team MC with controls, fake-title MC. All ungated, Apache 2.0.
  Exposure: tools/fetch_exposure.py counts title occurrences in OLMo-mix-1124 through the public infini-gram API
  (no public index covers any 2026 model's data; 4 parallel workers got HTTP 403 after ~700 queries, 2 workers
  with a 0.3 s pause work; results resume from data/external/exposure_<index>.jsonl). tools/analyze_exposure.py.
- Free check (done): tools/analyze_session5_agree.py, agreement across the five formats' greedy answers. A name
  named by 1/2/3/4/5 formats is true 1.5/7.7/17/47/64% of the time; names in >= 2 formats keep bib3's recall
  (5.5% vs 5.6%) with 149 instead of 436 invented names per 100 papers.
- Running it: tools/get_gpu.sh, then tools/s5_setup.sh (install, load Qwen3-32B, hold the VM until
  /content/hold_stop), then `bash tools/s5_launch.sh qwen|probe|gemma4|qwen38`, each with
  `bash tools/mirror_remote.sh data/outputs/s5 gts "<marker>"` (markers: S5 QWEN DONE, S5 PROBE DONE,
  S5 NEW <tag> DONE). Analyses: tools/analyze_session5.py (A, B), analyze_session5_probe.py (C),
  analyze_session5_new.py (D), analyze_exposure.py. Dry runs with a fake vLLM: scratchpad dry_s5.py, dry_probe.py.
- Part D can run on its own VM in parallel: `bash tools/s5d_run.sh G4|A100 [max_min]` (G4: session gts2, bf16,
  tags gemma4/qwen38; A100 40 GB: session gtsd, FP8 checkpoints, tags *_fp8); the first to get a GPU writes
  data/outputs/s5_d.lock, results land in data/outputs/s5_d_<gpu>/outputs_s5d.tar.gz (unpack the s5n_* dirs into
  data/outputs/s5/). Parts "own" and "mc" first; the fake-title parts need part A's variants uploaded.
- 2026-11-23 from 04:41: G4 gave 502 and A100 high-mem 503 for hours again; the standard A100 gave no answer within
  15 minutes; H100 is still rejected ("no entitlement"). Never edit a shell script while a background run of it is
  waiting: bash reads the file as it goes.
- Robust runs (use these): tools/s5_job.sh runs a job file on the VM as a detached process (own session, survives
  kernel restarts and dropped clients, frees the GPU on exit) and keeps a client connected with 4-minute waiting
  execs; tools/s5_wait.sh waits for one; tools/s5_pipeline.sh g4|a100|l4 acquires, installs, runs the plan's jobs with a
  mirror, downloads and stops. Long `colab exec` files failed tonight with "read operation timed out" / "Connection
  was lost" (the CLI's first exec step has a 10 s budget), so never run a long step as one exec. A job past its
  limit, or whose progress log has no new line for 30 minutes (S5_STALL_MIN), is killed on the VM (its process
  group), so the next job finds the GPU free; `s5_pipeline.sh g4 <max_min> "<steps>"` runs only the steps named.
  Stopping a pipeline: the harness's TaskStop ends only the outer shell here (Windows), and the script's bash keeps
  looping; end it by PID (PowerShell Get-CimInstance Win32_Process, CommandLine matching s5_pipeline, then
  Stop-Process), with its colab.exe children, and check that none is left. On 2026-11-24 two g4 pipelines and an
  old l4 one ran side by side for five hours this way.
- L4 lessons (2026-11-23): load with eager=True (torch.compile autotuning ran out of memory next to ~19 GiB of
  weights), and never retry an LLM() in the same process after a failure (the first attempt's weights stay in GPU
  memory). Qwen3.8 is a hybrid (linear + full attention) model: vLLM gives each request a 1,568-token block, so on an
  L4 the 1.65 GiB KV cache holds about 4 requests (45 tokens/s). Gemma 4 31B QAT int4 does not fit an L4.
- The a100 plan (2026-11-24; the user agreed to FP8 on a 40 GB A100 after a day without a G4): Qwen3-32B as
  RedHatAI/Qwen3-32B-FP8-dynamic (32 GiB; vLLM runs it as 8-bit weights with 16-bit compute on an A100) through
  new_model_run with tag qwen32_fp8, so part A on it has its own FP8 baseline, and analyze_session5_new.py
  compares its answers with bf16's; the probe in bf16 with accelerate offload (the later layers in CPU RAM,
  copied in for every forward pass; hooks read the eight layers, identical to output_hidden_states, checked on
  a small Qwen3); then Gemma 4 QAT int4 and part A on Qwen3.8 INT4. Plans skip a step whose closing log line is
  already in a local progress log, so the g4, a100 and l4 plans can queue side by side.
- Done 2026-11-23 (RESULTS.md section 10): format agreement, reach by k, exposure (all papers counted), and
  Qwen3.8-27B INT4 on the L4 (chat + bib3 on all papers, MC on the subset; data/outputs/s5/s5n_qwen38_int4_*).
  Part B on Qwen3-32B is done too (G4, 2026-11-23). Still waiting for a G4: parts A and C on Qwen3-32B and the
  bf16 new models (`bash tools/s5_pipeline.sh g4 720 "qwen_a probe gemma4 qwen38"`; G4 costs 8.9 CU/hour). The
  analyses of A, C and D were dry-run on stand-in inputs (code checks only) and work.
- 2026-11-24: no GPU of any kind all day: G4 502 after about 17 minutes per request (none since 17:36 on 11-23),
  L4 and the standard A100 no answer within 10-15 minutes per request (11:05 to 18:02). From about 18:20 three
  plans queue, each request waiting up to 25 minutes for the server's reply:
  `bash tools/s5_pipeline.sh g4 720 "qwen_a probe gemma4 qwen38"`, `S5_STALL_MIN=75 bash tools/s5_pipeline.sh a100 720`
  and `S5_STALL_MIN=75 bash tools/s5_pipeline.sh l4 720`. Afterwards copy the new folders of data/outputs/s5_a100 and
  s5_l4 into data/outputs/s5 and run the analyses. Only the first 2,048 paraphrases exist (the part A job on the
  G4 ended at 16:32 on 11-23, right after writing them); the other models answer those, and Qwen3-32B writes the
  rest when a G4 comes. Balance 87.79 CU at 17:50. Still nothing at 00:00 on 11-25: A100 and L4 502 after about
  17 minutes, G4 502 and the A100 high-mem fallback 503 after about a minute. The queues ran out at 06:23-06:32 on 11-25 with no GPU all night
  and were restarted with the same commands (until about 18:30 on 11-25).
- 2026-11-25: the l4 plan got an L4 at 16:39 (step qwen38_int4_a: part A on Qwen3.8 INT4). The fake-title MC on the
  subset is done and copied into data/outputs/s5/s5n_qwen38_int4_mc_fake (session5_new.md rerun): on the 716 test
  papers of the subset, known with the fake title 0.605 against 0.714 with the real one (-10.9 [-14.0, -8.0]);
  known with the real title only 0.151; title hidden 0.173. The fake titles share few words with the real ones
  (content-word Jaccard median 0.09). At 17:54 a wait exec of s5_job.sh matched its "session is gone" patterns and
  the pipeline stopped (exit 5), but the VM and the job ran on (fake bib3 chunk 000 mirrored). s5_job.sh now asks
  the VM with a small exec before giving up; `bash tools/s5_l4_attach.sh 260` (from 17:56) re-attached, and the job
  ended at 20:57 (exit 0); session stopped at 21:02. Archive data/outputs/s5_l4/outputs_s5_l4_2026-11-25.tar.gz,
  merged with s5_merge.py; session5_new.md rerun. Part A on Qwen3.8 INT4 is in RESULTS.md section 10 and in the
  paper (methods "Invented titles", results "On the newer model, an invented title keeps most recognition but few
  names", discussion, limitations, timeline): with the fake title, bib3 true names 3.7 against 8.8 per 100 test
  papers (recall 0.8% against 2.1%), chat 1.6 against 4.0; paraphrase: chat unchanged, bib3 6.4 against 8.6. Paper
  saved as docs/paper/Enhancing_Memory_of_LLMs_2026-11-25_v2.pdf (12 pages; the 00:03 copy kept). Its Gantt chart's
  partial bars use raised progress values with explicit labels (pgfgantt shifts partial fills by today offset - 1).
  Still waiting: part A and the probe on Qwen3-32B (g4 or a100 plan); the a100 plan now skips qwen38_int4_a.
  The g4 and a100 queues ran out at 18:27 and 18:34 on 11-25 with no GPU and were restarted with the same
  commands. This PC slept from 05:19 to 15:20 on 11-26 (Power-Troubleshooter event), which held the queues
  (one request "took" 10 hours; WinError 10051 on waking); they ended at 15:21 with no GPU and were restarted at
  about 15:23 (until about 03:23 on 11-27). Balance 77.64 CU at 15:21 on 11-26 (the L4 run took about 10).
  The PC stayed awake that night (a request every ~2 minutes, all 502/503); both queues ended at 03:22-03:23 on
  11-27 with no GPU and were restarted at 03:23 with the same commands (until about 15:23 on 11-27).
  At 04:26 on 11-27 the PC went into Modern Standby (Kernel-Power 506 "Idle Timeout", on battery; 04:57 "Austerity
  Battery Drain Budget Exceeded") until a key press at 18:22, so the queues stood still; both ended on waking with
  no GPU and were restarted at 18:24 (until about 06:24 on 11-28). Overnight queueing needs the PC awake.
- 2026-11-27, 19:07: the a100 plan got an A100 (standard 40 GB, 8.16 CU/h by `colab usage`, not 5.3; balance 77.64
  CU, so about 9.5 hours). Job qwen32_fp8 (RedHatAI/Qwen3-32B-FP8-dynamic: subset MC with the real and the fake
  title, own-title answers, fake and paraphrase answers) took 19:08-19:49 (exit 0, ~800 tok/s). Its 8 output dirs
  were copied from the mirror data/outputs/s5_a100 into data/outputs/s5 (the archive comes after the last step;
  s5_merge.py keeps local dirs with as many chunks). session5_new.md rerun: FP8 against bf16 recall 5.5/5.6% (bib3),
  3.1/3.1% (chat), L1 same verdict 0.978; fake title bib3 9.5 against 22.1 true names per 100 (recall 2.1 against
  5.5%), chat 5.7 against 13.1; MC fake 0.642 against 0.728 (title hidden 0.225); paraphrase bib3 20.9 against 24.2.
  Scratchpad fake_counts_tag.py / fake_examples_tag.py take the tag. RESULTS.md part A and the paper (methods
  "Invented titles" with an FP8 footnote; results "An invented title keeps most recognition but few names";
  discussion; limitations; timeline; Gantt today 11/27, offset 0.8, so the raised values use a -0.2 shift: 60 for
  50%, 32 for 25%) now cover both models; saved as docs/paper/Enhancing_Memory_of_LLMs_2026-11-27.pdf (12 pages).
  Job probe started 19:49 (Qwen3-32B bf16 via transformers, 28 of 68 modules on the GPU, 100,852 records, limit
  300 min); then gemma4_int4 (limit 300) and pack. The laptop was on battery (37% at 19:50) during the run.
- The probe ran at ~1,000 tok/s, 6,144 records per ~10 minutes (about 2.7 hours for all 100,852), and reached
  24,576 at 20:35 on 11-27. The laptop, on battery, went into Modern Standby at 20:22 (idle timeout; processes still
  ran) and at 20:39 "Austerity Battery Drain Budget Exceeded" cut them off; it hibernated at 04:18 on 11-28 and only
  resumed, plugged in, at 00:58 on 11-29. The session had been reclaimed, so the probe's features are lost (they
  live on the VM, ~16 GB, not mirrored). The pipeline then took probe's exit 3 for a failed step and retried
  gemma4_int4 on the missing session; it was stopped by PID at 01:01. The A100 run cost 13.4 CU (balance 64.21).
  tools/s5_pipeline.sh g4 now uploads the variants also when only gemma4/qwen38 run. Queues restarted at 01:03 on
  11-29 without the done steps: `S5_STALL_MIN=75 bash tools/s5_pipeline.sh a100 720 "probe gemma4_int4"` and
  `bash tools/s5_pipeline.sh g4 720 "probe gemma4 qwen38"` (qwen_a dropped: part A ran in FP8, which matches bf16).
  The 11-27 A100 logs are kept as data/outputs/s5_a100/progress_2026-11-27_a100.log and mirror_2026-11-27.log.
  Paper: the timeline says the probe lost its session after a quarter and is queued; Gantt today 11/29 with
  today offset 1, which makes pgfgantt's partial-fill shift zero (plain progress values); saved as
  docs/paper/Enhancing_Memory_of_LLMs_2026-11-29.pdf (12 pages).
- 2026-11-29: the queues found no GPU again (A100 01:03-16:14, G4 to 16:15). The laptop was on AC from 00:58, went
  into Modern Standby at 02:47 (idle) with the queues still running, was unplugged at 02:51 (Kernel-Power 105),
  ran the queues in standby on battery until 11:01 ("Austerity Battery Drain Budget Exceeded"), hibernated at
  11:31 and resumed, plugged in again, at 16:13 (5% charge). So battery, not standby itself, is what stops the jobs.
  The user chose to keep the PC awake while the queues run: tools/keep_awake.ps1 (SetThreadExecutionState with
  ES_CONTINUOUS | ES_SYSTEM_REQUIRED; ends five minutes after the last s5_pipeline.sh / s5_l4_attach.sh; no power
  setting changed; `powercfg /requests` needs admin, so check Kernel-Power 506 "Idle Timeout" events instead; if
  the PC still enters standby on idle, add ES_DISPLAY_REQUIRED, as the user was told). Start it with
  `powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/keep_awake.ps1` (in the background) whenever the
  queues are (re)started. Queues and keep-awake restarted at 16:16 on 11-29 (until about 04:16 on 11-30).
- 2026-11-30: no GPU again (G4 gave up at 04:16, A100 at 04:21). Keep-awake worked: no Kernel-Power 506 from 16:16
  to 04:21, also while the screen was off. But the PC was unplugged 18:28-18:58 and 20:48-22:37, and kept awake on
  battery it went from full to about half in under two hours (on AC and full again by 04:20). Relaunched the same
  commands, G4 at 04:17 and A100 at 04:21 (until about 16:20); the keep-awake started at 16:16 on 11-29 kept
  running across the relaunch, since it ends only five minutes after the last pipeline.
- 2026-11-30 afternoon: the PC ran on battery from 10:37, was held awake, and slept with the battery empty at 16:03
  (Kernel-Power 42); plugged in at 16:36 with 4% left. The sleep also froze the request timeouts: the A100 queue's
  last `colab sessions` check hung through it and the queue ended NO GPU at 16:36, and the G4 request opened at
  15:48 (timeout 1800 s) was still open at 16:40. Since then tools/keep_awake.ps1 holds the PC awake only on AC
  (PowerLineStatus not Offline) and lets it sleep as usual on battery; restarted at 16:40. A100 queue relaunched
  at 16:39 with the same command (until about 04:40 on 12-01); G4 gave up at 16:42 and was relaunched at 16:43
  (until about 04:43).
- 2026-12-01: no GPU again (A100 gave up at 04:40, G4 at 04:45). Unplugged at 02:26; the new keep-awake paused
  itself on battery as intended (no sleep by 04:46, 67% left at 04:40). Relaunched the same commands, A100 at 04:42
  and G4 at 04:46 (until about 16:45); keep-awake still running.
  The PC then slept from 05:03 (on battery, as intended) to 16:33: plugged in at 08:50, it went straight back into
  Modern Standby (probably lid closed; keep-awake cannot and should not override that), so the queues stood still
  most of the day; a G4 request hung through it from 08:51 to 16:33. A100 gave up at 16:51 and was relaunched at
  16:53 (until about 04:53 on 12-02); G4 gave up at 16:54 and was relaunched at 16:55 (until about 04:55).
- 2026-12-02: no GPU overnight either. The PC stayed awake on AC except one Modern Standby 23:04-23:20 (ended by
  a key press), so both queues really ran (A100 got "Service Unavailable" every ~107 s). A100 gave up at 04:53 and
  was relaunched at 04:54 with the same command (until about 16:54); G4 gave up at 04:54 and was relaunched at
  04:55 (until about 16:55).
  Still no GPU by 16:56 (A100 gave up at 16:54 and was relaunched at 16:55, until about 04:55 on 12-03; G4 gave
  up at 16:56 and was relaunched at 16:57, until about 04:57). Unplugged at
  11:03 (keep-awake paused itself), but the PC never went to standby all day and was down to 6% at 16:54; asked
  the user to plug in. It hibernated with the battery empty at 17:05 and resumed when plugged in at 21:48; the
  requests open since 17:03 ended with a read timeout at 22:11.
  A100 at last: the a100 plan got a standard A100 at 22:16 (session gtsa). Install done and the title variants
  uploaded; the probe job started at 22:17 (about 2.7 h unbroken on an A100), then gemma4_int4. The g4 plan
  still queues (a G4 would run the probe as well, since no probe log line is in yet, then gemma4 and qwen38).
- 2026-12-03: the probe reached 98,304 of 100,852 records at 01:10 (same pace as 11-27), then the PC went into
  Modern Standby at 01:16 while on AC (Kernel-Power 506 "Screen Off Request"; the screen and sleep timeouts are
  "never" on AC and DC, so the lid, the power button or a locked screen; a mouse move woke it at 01:26 for 20 s;
  unplugged at 01:48). The CLI froze, Colab reclaimed the VM, and at 01:55 the pipeline found gtsa gone (job
  probe exit 4, pipeline exit 5). The features (float32, ~16 GB, on the VM only) are lost again, and gemma4_int4
  never started. G4 gave up at 05:05 with no GPU; the Claude session then ended, so nothing has queued since.
  Keep-awake cannot stop a screen-off standby: during a run the lid must stay open and the charger in.
- 2026-12-06: no Colab session; balance 30.26 CU. One more probe on an A100 takes ~3 h with setup, about
  25 CU at 8.16 CU/h, so the balance covers the probe but not gemma4_int4 after it. Asked the user how to go on;
  they chose the A100 for the probe only (no G4 queue, no top-up), on condition that the lid stays open and the
  charger in during the run. The 12-02 log is saved as data/outputs/s5_a100/progress_2026-12-02_a100.log.
  Queued at 01:14: `S5_STALL_MIN=75 bash tools/s5_pipeline.sh a100 720 "probe"` (until about 13:14), with
  keep-awake. Got a standard A100 at 07:49 (session gtsa); install, then the probe (done about 10:50 if unbroken).
- 2026-12-06, the probe is done: features 07:55-10:49 unbroken, fits and scores at 10:50, archive downloaded,
  session stopped at 10:52; cost 29 CU, balance 1.23 CU. Scores in data/outputs/s5_a100/s5_probe_scores (the mirror's
  copy equals the archive's); progress.log is complete (the 12-02 one is progress_2026-12-02_a100.log). Analysis:
  `.venv/Scripts/python tools/analyze_session5_probe.py data/outputs/s5_a100` -> analysis/session5_probe.md.
  Result: depth 48 of 64 is best (test within-paper AUC 0.780 vs count 0.744; top-1 0.504 vs 0.433); with another
  paper's title 0.508 (chance; 716 subset test papers); count + authors-to-title + probe 0.814 (+0.042 [+0.032,
  +0.051]); team unit 4.7% -> 5.2% (+0.5 [+0.3, +0.7]), hard-known +2.1, nothing at 0-32 citations, invented 113 ->
  103 per 100; still below bib3's 5.6%. A true author is among the ten candidates for only 20.4% of test papers
  (7.2% at 0-32, 45.9% at 513+). Example: BiRNN, Amari 40 of 50 samples, Schuster 2, probe ranks Schuster first.
  RESULTS.md section 10 part C written; paper: probe paragraphs in Methods, Results (Table tab:scores rows) and
  Discussion, timeline as of 12/6 -> docs/paper/Enhancing_Memory_of_LLMs_2026-12-06.pdf (13 pages).
  docs/paper/generate_then_select_update.tex (the Overleaf paste file, 11-24) is not synced with these changes.
- 2026-12-06 afternoon: the user topped up (balance 101.23 CU at 12:13, no session). tools/s5_pipeline.sh now
  skips a new model whose full run ("S5 NEW <tag> DONE") is already in a local progress log, and skips
  gemma4_int4 once Gemma 4 has run in bf16 ("S5 NEW gemma4 DONE") or it has itself run all its parts (the int4 run
  is the fallback for days without a G4). Queued at 12:14 (until about 00:14 on 12-07):
  `bash tools/s5_pipeline.sh g4 720 "gemma4 qwen38"` and `S5_STALL_MIN=75 bash tools/s5_pipeline.sh a100 720
  "gemma4_int4"`, with keep-awake (paused at 12:14: on battery; the user was asked to plug in and keep the lid
  open). Afterwards copy the new s5n_gemma4*/s5n_qwen38_* folders of data/outputs/s5_a100 into data/outputs/s5
  (the g4 plan mirrors there directly) and rerun `tools/analyze_session5_new.py`.
  The g4 plan got a G4 at 12:22 (after 8 minutes). Gemma 4 31B in bf16 ran 12:24-13:10 (all parts, "S5 NEW gemma4
  DONE"); Qwen3.8-27B in bf16 started at 13:10. The user plugged in at 12:47. The A100 queue keeps asking (the user
  did not want queues stopped); if it gets a GPU it skips gemma4_int4 and only installs, packs and stops (~10 min).
  Its mirror would overwrite data/outputs/s5_a100/progress.log, mirror.log and outputs_s5_a100.tar.gz, so the 12-06
  probe run's copies are kept as progress_2026-12-06_a100.log, mirror_2026-12-06.log, outputs_s5_a100_2026-12-06.tar.gz.
  Note: mirror_remote.sh replaces <run>/progress.log with the VM's log (data/outputs/s5/progress.log is now the
  12-06 G4 run's; data/outputs/s5 is untracked by git, earlier logs there are the progress_*.log copies).
- 2026-12-06, Gemma 4's raw-text prompts lacked the BOS token: Gemma 4's tokenizer does not add <bos> on encode and
  vLLM got the raw BibTeX string as is, so its bib3 answers (own, fake, para) repeat the title (39%) or the year
  (29%) or write placeholders: recall 0.0, not a memory result. Its chat answers and MC are valid (the chat template
  writes <bos> once; checked with the tokenizer). Its greedy chat answers loop on initials for 53% of papers
  ("S. S. S. ...", stopped by max tokens): the model under greedy decoding. Fixed in src/gts/formats.py
  (with_bos(): raw prompts get the BOS when the tokenizer has one and does not add it; Qwen3 and Qwen3.8 have no
  BOS, so their prompts are unchanged; 48 tests pass). The colab bundle was rebuilt at 13:58 (with_bos and
  FEWSHOT_ALT in it). The rerun: see the follow-up G4 below; the void dirs are kept as s5n_gemma4_*bib3_greedy_nobos.
- 2026-12-06, combined analysis (no GPU; `tools/analyze_session5_combined.py` -> data/outputs/s5/analysis/
  session5_combined.md, plus *_cands.csv.gz and *_papers.csv.gz): the five formats' votes pick part B's first name
  better (top-1 among papers with a true candidate 0.689 -> 0.733); the best black-box rule chosen on tune (count +
  authors-to-title + votes, always continue, append names >= 3 formats agree on) reaches 6.6% recall on test
  (+1.0 [+0.8, +1.3] over bib3, +0.5 [+0.2, +0.7] over part B; hot +3.5, cold 0); the probe's chat-prompt scores
  add +0.1 [-0.1, +0.2]. Example: Horodecki "Separability of mixed states" (Peres 23/50 first-author samples, but
  4 of 5 formats name Horodecki; continuation gives all three Horodeckis). In RESULTS.md (after part C) and the paper
  (methods sentence, Table tab:firstauthor two rows, results paragraph, discussion); bib entry gemma4 added
  (arXiv 2607.02770, from the model card's citation block) for part D.
- 2026-12-06 15:04, the G4 run is done: Qwen3.8-27B in bf16, all parts ("S5 NEW qwen38 DONE"; the MC took 82 of its
  111 minutes, 366 s per 6,000 items against Gemma 4's 122 s). The session ran 12:22-15:04. The A100
  queue got an A100 at 13:42, skipped gemma4_int4, packed and stopped (about 0.6 CU); its mirror overwrote
  data/outputs/s5_a100/progress.log, mirror.log and outputs_s5_a100.tar.gz, which were restored from the 12-06
  copies (that run's own files are *_2026-12-06pm*). Part D in bf16 (tools/analyze_session5_new.py; RESULTS.md part D
  rewritten): chat recall Qwen3.8 1.8%, Gemma 4 1.6% (Qwen3-32B 3.1%); Qwen3.8 bib3 2.9% (+1.2 [+0.8, +1.5], hot
  +4.9, cold -0.1); L1 known 0.673 / 0.540 (0.695); of known papers 93% / 93% get no true author in chat (88%);
  int4 costs Qwen3.8 -0.6 (chat) / -0.9 (bib3), identical answers 10.6% / 6.2%, L1 verdict 92.3%. Qwen3.8's chat
  answers are short in bf16 too (1.9 names, 11.1% empty); Gemma 4's chat answers stop at max tokens for 52.8% of test
  papers (29.0% runs of initials), the model under greedy decoding (its prompt is the official template, thinking
  off, checked). Fake titles: Qwen3.8 keeps 50% of bib3 true names, Gemma 4 46% of chat ones; L1 known -9.4 / -10.8.
- 2026-12-06, follow-up G4 (the user's yes, ~1 h, ~9 CU): Gemma 4's BibTeX parts again with the BOS (step gemma4_bib:
  new_model_run("gemma4", ("own", "variants"), fmts=("bib3",)), closing "S5 NEW gemma4 PART DONE (own, variants;
  formats bib3)") and bib3 with other example papers on Qwen3-32B bf16 (step bib3x: session5_bib3x(), closing
  "S5 BIB3X DONE"; the original examples again as bib3x0 and three sets drawn by tools/pick_bib3x_examples.py, seed
  20261206, in gts.formats.FEWSHOT_ALT; analysis tools/analyze_session5_examples.py -> session5_examples.md).
  Before launch the 12-06 G4 run's files were copied to progress_2026-12-06_g4.log, mirror_2026-12-06_g4.log and
  outputs_s5_g4_2026-12-06.tar.gz (the new run overwrites progress.log, mirror.log and outputs_s5_g4.tar.gz).
  Launched 15:06 `bash tools/s5_pipeline.sh g4 720 "gemma4_bib bib3x"`; G4 at 15:10.
  Gemma 4's BibTeX answers with the BOS (15:14-15:32) are void too: 97% run to max tokens as "////" or "own own own".
  The prompt had exactly one BOS: the local tokenizer is the Hub's revision (842da37) and reads it so, and vLLM 0.32's
  gemma4_mm.py (Gemma4ProcessingInfo.get_default_tok_params) sets add_special_tokens=False for a tokenizer with a chat
  template, so vLLM adds no BOS for the IT model. Hence the chat and MC prompts had one BOS (those results stand), and
  the IT model does not continue raw BibTeX text. Gemma 4 is reported for chat and MC only (RESULTS.md part D, paper).
  A chat-format variant (model turn pre-filled up to `author = {`) would measure it: not run, needs the user's yes.
- 2026-12-06 15:52, the follow-up G4 is done (15:10-15:52; session stopped). Balance 60.03 CU at 16:00 against
  101.23 at 12:13: the afternoon's three sessions took 41.2 CU, more than 8.9 CU per G4 hour gives (~31), so per-run
  costs computed from that rate are too low; quote balances instead. bib3x on Qwen3-32B bf16
  (tools/analyze_session5_examples.py -> session5_examples.md; RESULTS.md 10E at the end of section 10): recall on
  test 5.6% (original set again), 5.6 / 5.3 / 5.5% (sets 1-3); against the original set +0.0 [-0.3, +0.3], -0.3
  [-0.6, +0.0], -0.2 [-0.5, +0.2]; every set beats chat (+2.2 to +2.5) and the best chat-sample selector (+0.6 to
  +0.9, lower bounds >= +0.2); invented names 440-517 per 100; the original set against the 11-18 run: identical
  answers 72.8% (same vLLM 0.32.0, torch, GPU type), recall +0.0 [-0.1, +0.1]. Exposure rerun with Qwen3.8 bf16:
  AUC 0.823 citations against 0.766 occurrences. New local files: s5_bib3x{0,1,2,3}_greedy, run_meta_bib3x.json and
  run_meta_gemma4_own-variants_bib3.json (extracted from the archive), void s5n_gemma4_*bib3_greedy_bos_void, and
  copies progress_2026-12-06_g4b.log, mirror_2026-12-06_g4b.log, outputs_s5_g4_2026-12-06b.tar.gz.
  Paper: newer models in bf16 (methods "Exposure and newer models", results "Newer models show the same patterns at
  lower recall", invented titles, limitations, discussion "all three models", timeline, Gantt), the bib3x check
  (methods sentence in "Question formats", results paragraph after "The effect holds on all papers", discussion
  clause) -> docs/paper/Enhancing_Memory_of_LLMs_2026-12-06_v2.pdf (13 pages; it also carries the combined analysis).
  The Overleaf paste file docs/paper/generate_then_select_update.tex is synced (BLOCK 2 456 lines; gemma4 added to
  its bib list).
- 2026-12-06 evening, bib3 inside the chat (the user's yes, plus the Qwen3-32B control they picked over a Gemma chat3
  control): format bib3chat (gts.formats.bibtex_chat_prompt: one user turn with bib3's three example entries and
  "Write the BibTeX entry of the paper titled '...', which was published in ..., in the same form.", then the model's
  turn started with bib0's entry up to `author = {`; the template writes the BOS, thinking off; checked locally with
  both tokenizers). new_model_run takes fmts=("bib3chat",). Pipeline steps gemma4_bibchat (Gemma 4 own + variants,
  closing "S5 NEW gemma4 PART DONE (own, variants; formats bib3chat)") and qwen_bibchat (load3, then
  new_model_run("qwen32_bf16", ("own",), fmts=("bib3chat",)), closing "S5 NEW qwen32_bf16 PART DONE (own; formats
  bib3chat)"). Launched 17:19, G4 17:46-18:13 (stopped); balance 55.13 CU after (4.9 for the session). Result
  (tools/analyze_session5_bibchat.py -> session5_bibchat.md; RESULTS.md 10F; paper paragraph "The BibTeX gain needs
  raw text", plus clauses in methods, invented titles, discussion, limitations, timeline): both models mostly write a
  placeholder (Gemma 4 90.3% "Author, Name"/"Unknown"; Qwen3-32B 65.8% "???", "Author, Firstname and ...", empty;
  under 1% with the chat prompt). Gemma 4 recall 2.1% against 1.6% chat (+0.5 [+0.3, +0.8]; true names 4.6 against
  5.1, invented 101 against 359); Qwen3-32B 3.8% against 5.6% raw bib3 (-1.8 [-2.2, -1.4]) and 3.1% chat (+0.6),
  below the chat selector (4.7%). Reading: the BibTeX gain needs raw-text continuation, which Gemma 4-it does not do.
  Gemma 4's bib3chat keeps 16% of its true names with the fake title, 75% with a paraphrase. Files:
  s5n_gemma4_{,fake_,para_}bib3chat_greedy, s5n_qwen32_bf16_bib3chat_greedy, run_meta_*bib3chat.json, copies
  progress_2026-12-06_g4c.log, mirror_2026-12-06_g4c.log, outputs_s5_g4_2026-12-06c.tar.gz. Paper ->
  docs/paper/Enhancing_Memory_of_LLMs_2026-12-06_v3.pdf (14 pages: the last three references spill onto page 14);
  paste file synced (BLOCK 2 459 lines, no new references).
- 2026-12-07 night, raw bib3 on Gemma 4's pretrained checkpoint (the user's yes): google/gemma-4-31B (the IT model
  card's base_model; no chat template; its tokenizer adds the BOS on encode, and vLLM 0.32 keeps add_special_tokens
  for a model without a chat template, Gemma4ProcessingInfo.get_default_tok_params). colab/session5_new.py bos_check():
  vLLM's prompt_token_ids for one bib3 prompt must start with exactly one BOS, else it raises before the answers (on
  the VM: [2, 236940, 9692], one BOS, 190 tokens, as locally with either tokenizer). Pipeline step gemma4base_bib (tag
  gemma4base, own + variants, fmts=("bib3",)), closing "S5 NEW gemma4base PART DONE (own, variants; formats bib3)".
  Launched 23:50 on 12-06 (on battery; the user plugged in before the GPU came); five G4 requests got Bad Gateway
  after ~17 min, a G4 at 01:38; load 166 s, answers 6 min, stopped 01:51; balance 52.63 CU after (2.5 for the
  session). Result (tools/analyze_session5_bibchat.py now covers it -> session5_bibchat.md; RESULTS.md 10G; paper
  paragraph "Gemma 4's pretrained checkpoint recalls the most", plus methods, discussion, limitations, timeline, and
  the newer-models paragraph now titled "Newer instruction-tuned models ..."): recall 10.4% (513+ 37.8%) against 1.6%
  for the IT chat answer (+8.9 [+8.3, +9.5]) and 5.6% for Qwen3-32B bib3 (+4.8 [+4.2, +5.4]), the highest single
  answer of the project; 45.9 true names per 100 papers (9x the IT chat, 2x Qwen bib3), 450 invented; 0.1%
  placeholders, 3.9% name an example paper's author; the fake title keeps 42% of the true names (Qwen3-32B 43%), a
  paraphrase all of them. Reading: the memory is in the pretrained weights and Gemma 4's chat answer states a ninth of
  it; two checkpoints, so format and instruction tuning are not separated. Files: s5n_gemma4base_{,fake_,para_}bib3_greedy
  (para chunk and run_meta_gemma4base_own-variants_bib3.json taken from the archive; the mirrored chunks match it),
  copies progress_2026-12-07_g4.log, mirror_2026-12-07_g4.log, outputs_s5_g4_2026-12-07.tar.gz. Paper ->
  docs/paper/Enhancing_Memory_of_LLMs_2026-12-07.pdf (14 pages; references from [49] on page 14); paste file synced
  (BLOCK 2 462 lines, no new references).
- 2026-12-07 morning, list3 and bib0 on Gemma 4's pretrained checkpoint (the user's yes): new_model_run's "own" loop
  now takes list3 and bib0; pipeline step gemma4base_fmt (bos_check("list3") and bos_check("bib0"), then
  new_model_run("gemma4base", ("own",), fmts=("list3", "bib0"))), closing "S5 NEW gemma4base PART DONE (own; formats
  list3, bib0)". Queued 09:13 (the pipeline outlived the Claude session that started it; a new watcher followed its
  PID); one Bad Gateway, a G4 at 09:49; on the VM one BOS each (118 and 32 tokens, as locally); load 173 s, list3 164 s,
  bib0 201 s; stopped 10:01; balance 51.30 CU after (1.33 for the session). Result (session5_bibchat.md now also has
  Qwen3-32B's list3 and bib0 from s4all, and counts list3 names with split_answer; RESULTS.md "G, continued"; paper
  paragraph on the pretrained checkpoint, methods, limitations, timeline): pretrained list3 4.3% (= Qwen3-32B's 4.2%,
  +0.1 [-0.3, +0.5]), bib0 9.0% (no placeholders; Qwen3-32B 54% <NAME>), bib3 10.4%. On one checkpoint bib3 - list3 =
  +6.1 [+5.5, +6.7] (513+ +22.5) against +1.4 [+1.0, +1.8] on Qwen3-32B: of the 8.8 points from the IT chat answer,
  6.1 are the BibTeX form, 2.7 (list3 vs IT chat) still mix checkpoint and question. Surname-first listing answers
  (scored wrongly) are 0.2%, recall 4.29% -> 4.31% if read as names. Files: s5n_gemma4base_{list3,bib0}_greedy,
  run_meta_gemma4base_own_list3-bib0.json (from the archive), copies progress_2026-12-07b_g4.log,
  mirror_2026-12-07b_g4.log, outputs_s5_g4_2026-12-07b.tar.gz. Paper ->
  docs/paper/Enhancing_Memory_of_LLMs_2026-12-07b.pdf (14 pages; references from [41] on page 14); paste file synced
  (BLOCK 2 462 lines, no new references).

## Next
1. Generation strategies that raise coverage per token: the full-sample BibTeX run (above); then exclusion
   prompting (ask for authors not yet named), decomposed generation (first author alone), enumerated
   first-letter cues, each in the BibTeX format.
2. Better selectors: count + authors-to-title as the default; joint MC with the samples in context.
3. Failure split as a function of k (reachable at 10 / 50 / 200 samples) by label and citation bin.
4. If Hana's labels and split become available, report in the team's unit on her 566 known tune papers.
5. GPU work left (nothing queued; only with the user's yes): the probe read in the BibTeX prompt as a selector for
   part B's first name (the chat-prompt scores add +0.1 [-0.1, +0.2] to the best black-box rule, so little room).
   (list3 and bib0 on Gemma 4's pretrained checkpoint are done, 2026-12-07 morning.)
