"""Build the project video from the poster: the poster's cards as shots, captions burned in, and either a silent
preview timed at 140 words a minute or the user's own narration, one recording per scene.

The narration and the scenes come from docs/video/Generate_then_Select_video_script.md ("## N. ..." blocks, the text
after "**Narration:**"), so edit the script and rebuild. The shots are crops of docs/poster/poster.pdf.

  python tools/video/build_video.py [--stills DIR]
      -> docs/video/preview_silent.mp4 and .srt
  python tools/video/build_video.py --audio DIR [--stills DIR]
      -> docs/video/Generate_then_Select_video.mp4 and .srt
         DIR holds one recording per scene named 1 to 8 (any format ffmpeg reads, e.g. 1.m4a from Sound Recorder).
         Each take is high-passed, trimmed of leading and trailing silence and loudness-normalised; each scene
         then lasts as long as its take, and its shots change with its captions. The captions change where the
         words of one sentence end and the next begin, from Whisper's word timestamps (faster-whisper with the
         small.en model, offline, only if both are already on this machine), or else at the pauses that fit the
         sentences' lengths best. The captions are the script's text, so the script should say what the takes say.
  --out FILE writes the video (and its .srt) somewhere else, e.g. for a test; --no-whisper times by pauses only.
  --scenes 1,4,5,6,8 --out FILE makes a shorter cut from the same takes: only those scenes, in that order.
         docs/video/Generate_then_Select_video_short.mp4 (2:22) is that cut. Scene 6 stays in it because the
         takeaways in scene 8 cite it.
"""
import argparse
import difflib
import os
import re
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import pymupdf
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "docs" / "video" / "Generate_then_Select_video_script.md"
POSTER = ROOT / "docs" / "poster" / "poster.pdf"
OUTDIR = ROOT / "docs" / "video"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

W, H, FPS = 1920, 1080, 30
BAND = 190                  # caption band at the bottom of the frame
TOP = H - BAND
BOX = (1840, 850)           # the largest a shot may be inside the top area
XFADE = 0.4                 # crossfade between shots, seconds
WPM = 140                   # preview speaking rate
LEAD, GAP, TAIL = 0.8, 0.5, 3.0   # before the narration, between scenes, end card after it
FADE_IN, FADE_OUT = 0.5, 0.8
RATE = 48000

BG = (238, 241, 245)        # the poster's page colour
NAVY = (19, 41, 75)         # the poster's header colour
INK = (26, 31, 43)
FONTS = Path("C:/Windows/Fonts")
CAPTION_FONT = ImageFont.truetype(str(FONTS / "segoeui.ttf"), 42)
CAPTION_MAXW = 1760

# Poster regions in PDF points (the page is 3456 x 2592 pt), from page.get_drawings() and search_for(); full cards
# keep a 12-pt margin so their rounded edges show, part crops stop between two elements.
REGIONS = {
    "card1_top": (43, 335, 829, 812),        # the question, Qwen3-32B's answer, the true authors
    "card1_numbers": (43, 815, 829, 1139),   # 3.1%, 69.5%, 88% and the question of the track
    "card4": (842, 335, 1721, 1112),         # the four ways
    "card5_chart": (842, 1113, 1721, 2015),  # recall of every method on Qwen3-32B
    "card6_chart": (1735, 335, 2596, 876),   # Gemma 4: chat vs base version
    "card6_example": (1735, 872, 2596, 1405),  # the Adler et al. example and the list-vs-BibTeX note
    "card7": (1735, 1406, 2596, 2066),       # fake titles
    "card9_probe": (2609, 735, 3395, 1366),  # the probe by layer, and what it gains
    "takeaways": (2608, 1366, 3396, 1778),
}

# Scene -> its shots: (visual, number of sentences it covers; None = the rest of the scene).
SHOTS = {
    1: [("title", 1), ("card1_top", None)],
    2: [("card1_numbers", None)],
    3: [("card4", None)],
    4: [("card5_chart", None)],
    5: [("card6_chart", 3), ("card6_example", None)],
    6: [("card7", None)],
    7: [("card9_probe", None)],
    8: [("takeaways", None)],
}


# ---- the script --------------------------------------------------------------------------------------------------
def read_scenes():
    text = SCRIPT.read_text(encoding="utf-8").replace("\r\n", "\n")
    scenes = []
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        head = block.split("\n", 1)[0]
        m = re.match(r"(\d+)\. (.+?) \(", head)
        if not m or "**Narration:**" not in block:
            raise SystemExit(f"script: cannot read scene heading {head!r}")
        narration = " ".join(block.split("**Narration:**", 1)[1].split())
        sentences = re.split(r"(?<=[.!?])\s+(?=[\"“A-Z])", narration)
        scenes.append({"num": int(m.group(1)), "title": m.group(2), "sentences": sentences})
    if [s["num"] for s in scenes] != sorted(SHOTS):
        raise SystemExit(f"script: scenes {[s['num'] for s in scenes]} do not match the shot list {sorted(SHOTS)}")
    return scenes


def wrap(text, font, maxw):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and font.getlength(trial) > maxw:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur]


# Caption line breaks: after punctuation, or before a word that starts a phrase, as long as the longer line stays
# within LOPSIDED of the caption's width; otherwise the most balanced split that does not end a line on a word that
# leads into the next one.
BREAK_AFTER = (",", ";", ":", ".")
BREAK_BEFORE = {"and", "but", "or", "so", "because", "while", "when", "which", "who", "with", "for", "from",
                "against", "than", "to", "as", "like", "such", "better", "more", "less", "then", "if"}
GLUE = {"a", "an", "the", "of", "to", "for", "in", "on", "at", "by", "with", "from", "and", "or", "than", "its",
        "their", "is", "are", "was", "it", "that", "one", "just", "only", "not", "true", "false", "own"}
LOPSIDED = 0.66


def caption_lines(text, font=CAPTION_FONT, maxw=CAPTION_MAXW):
    """A caption as one line, or two lines that break at a natural point (see BREAK_AFTER). Three lines or more
    (greedy) only for text too long for two; captions_of splits such sentences first."""
    if font.getlength(text) <= maxw:
        return [text]
    words = text.split()
    best = None
    for k in range(1, len(words)):
        a, b = " ".join(words[:k]), " ".join(words[k:])
        wa, wb = font.getlength(a), font.getlength(b)
        wide = max(wa, wb)
        if wide > maxw:
            continue
        natural = a.endswith(BREAK_AFTER) or words[k].lower().strip("\"“”,.") in BREAK_BEFORE
        if natural and wide <= LOPSIDED * (wa + wb):
            rank = 0 if a.endswith(BREAK_AFTER) else 1
        else:
            rank = 3 if words[k - 1].lower() in GLUE else 2
        if best is None or (rank, wide) < best[0]:
            best = ((rank, wide), [a, b])
    return best[1] if best else wrap(text, font, maxw)


def captions_of(sentence):
    """A sentence as captions of at most two lines, split at the comma (or word) nearest the middle."""
    if len(caption_lines(sentence)) <= 2:
        return [sentence]
    mid = len(sentence) / 2
    commas = [m.end() for m in re.finditer(r",\s", sentence)]
    spaces = [m.start() for m in re.finditer(r"\s", sentence)]
    cut = min(commas or spaces, key=lambda i: abs(i - mid))
    return captions_of(sentence[:cut].strip()) + captions_of(sentence[cut:].strip())


# ---- the timeline ------------------------------------------------------------------------------------------------
MIN_CAPTION = 0.6           # seconds
PAUSE_BONUS = 2.0           # per second of pause (up to 1 s) at a sentence end; half inside a sentence
NO_PAUSE = 0.3              # cost of changing a caption where the recording has no pause
COMMA_W = 1.0               # cost per pause inside a caption beyond its commas (a reader may skip comma pauses)


def spoken_len(text):
    """Roughly how long a caption takes to say: its letters, with a digit counting as a short word."""
    text = re.sub(r"(?<=\d)\.(?=\d)", " point ", text)
    return sum(ch.isalpha() + 4 * ch.isdigit() for ch in text) + len(text.split())


def caption_bounds(lens, dur, pauses=None, sentence_end=None, commas=None):
    """Where a scene's captions change, in seconds from the scene's start. Without a recording, in proportion to how
    long each caption takes to say (lens). With one, at the pauses that fit best: a dynamic programme that adds up
    each caption's misfit, (length - expected)^2 / expected, minus a bonus for long pauses (more likely a sentence
    end), or plus NO_PAUSE where no pause fits and the expected point is used instead, plus COMMA_W for each pause
    inside the caption beyond its commas (so a comma pause is not taken for a sentence end)."""
    expect = [dur * x / sum(lens) for x in lens]
    ideal = [float(x) for x in np.cumsum(expect)[:-1]]
    if not pauses or len(lens) == 1:
        return [0.0] + ideal + [dur]
    cands = sorted([(t, ln) for t, ln in pauses] + [(t, None) for t in ideal])
    m, inf = len(lens), float("inf")
    commas = commas or [0] * m

    def inside(t0, t1):
        return sum(t0 + 1e-6 < p < t1 - 1e-6 for p, _ in pauses)

    def step(j, t0, a):                          # caption j from t0 to candidate a
        t, ln = cands[a]
        if ln is None:
            extra = NO_PAUSE
        else:
            extra = -PAUSE_BONUS * min(ln, 1.0) * (1 if sentence_end[j] else 0.5)
        return (t - t0 - expect[j]) ** 2 / expect[j] + extra + COMMA_W * max(0, inside(t0, t) - commas[j])

    best = [[inf] * len(cands) for _ in range(m - 1)]
    back = [[None] * len(cands) for _ in range(m - 1)]
    for a, (t, _) in enumerate(cands):
        if t >= MIN_CAPTION:
            best[0][a] = step(0, 0.0, a)
    for j in range(1, m - 1):
        for a, (t, _) in enumerate(cands):
            for b, (tb, _) in enumerate(cands):
                if best[j - 1][b] < inf and t - tb >= MIN_CAPTION:
                    v = best[j - 1][b] + step(j, tb, a)
                    if v < best[j][a]:
                        best[j][a], back[j][a] = v, b
    ends = [(best[m - 2][a] + (dur - t - expect[-1]) ** 2 / expect[-1]
             + COMMA_W * max(0, inside(t, dur) - commas[-1]), a)
            for a, (t, _) in enumerate(cands) if best[m - 2][a] < inf and dur - t >= MIN_CAPTION]
    if not ends:
        return [0.0] + ideal + [dur]
    a = min(ends)[1]
    picks = [a]
    for j in range(m - 2, 0, -1):
        a = back[j][a]
        picks.append(a)
    return [0.0] + [cands[a][0] for a in reversed(picks)] + [dur]


def tokens(text):
    """Lower-case words and digit groups ("3.1" and "6,374" give two each, as Whisper writes them apart)."""
    return re.findall(r"[a-z0-9]+", text.lower())


def word_bounds(texts, words, dur, pauses):
    """Caption boundaries (seconds from the scene's start) from word timings [(token, start, end)], or None if the
    words do not line up with the captions. A boundary goes between the last word heard of one caption and the
    first of the next; heard words matched to neither (misheard or added) are shared out in proportion to each
    caption's words that were not heard as written. It sits in the middle of the longest pause at that junction:
    anywhere from the start of the word before to the end of the word after, as Whisper often stretches one of the
    two over the pause. With no pause there, a clear pause (0.3 s) at a junction next to it, else halfway between
    the two words. The first caption starts just before the speech after any pause at the take's start."""

    def pause_in(w0, w1, min_len=0.0):           # the middle of the longest pause from word w0's start to w1's end
        found = [(ln, p) for p, ln in pauses if words[w0][1] + 0.05 < p < words[w1][2] - 0.05 and ln >= min_len]
        return max(found)[1] if found else None

    s_tok, s_cap = [], []
    for k, c in enumerate(texts):
        for t in tokens(c):
            s_tok.append(t)
            s_cap.append(k)
    match = {}
    for a, b, n in difflib.SequenceMatcher(None, s_tok, [w[0] for w in words], autojunk=False).get_matching_blocks():
        match.update({a + d: b + d for d in range(n)})
    if len(match) < 0.5 * len(s_tok):
        return None
    start = 0.0
    if 0 in match:                               # speech resumes after the last pause before the first word ends
        resume = max([p + ln / 2 for p, ln in pauses if p < words[match[0]][2]], default=words[match[0]][1])
        start = resume - 0.15 if resume - 0.15 > 0.6 else 0.0
    bounds = [start]
    for k in range(len(texts) - 1):
        last = max(i for i, c in enumerate(s_cap) if c == k)
        ia = next((i for i in range(last, -1, -1) if i in match), None)
        ib = next((i for i in range(last + 1, len(s_tok)) if i in match), None)
        if ia is None or ib is None or match[ib] <= match[ia]:
            return None
        ha, hb = match[ia], match[ib]
        m, ul, ur = hb - ha - 1, last - ia, ib - last - 1
        e = ha + (round(m * ul / (ul + ur)) if ul + ur else m // 2)     # the junction after heard word e
        b = pause_in(e, e + 1)
        if b is None:
            b = pause_in(max(ha, e - 1), min(hb, e + 2), min_len=0.3)
        if b is None:
            b = (words[e][2] + words[e + 1][1]) / 2
        if b - bounds[-1] < MIN_CAPTION:
            return None
        bounds.append(b)
    return bounds + [dur] if dur - bounds[-1] >= MIN_CAPTION else None


def timeline(scenes, durations, pauses=None, words=None):
    """Captions with start and end times, shots with their start times, the total length and each scene's start
    (where its take begins). durations[k]: scene k's length in seconds (the take's length, or its words at WPM);
    pauses[k]: the pauses in scene k's take (see pauses_of); words[k]: its words from Whisper (see word_times)."""
    if SHOTS[1][0][0] != "title":
        raise SystemExit("scene 1 must open on the title card")
    caps, shots, starts = [], [("title", 0.0)], {}   # the title card shows from 0 s, through the lead-in
    t = LEAD
    for sc in scenes:
        starts[sc["num"]] = t
        shot_at, i0 = {}, 0                      # sentence index -> the shot that starts there
        for visual, n in SHOTS[sc["num"]]:
            shot_at[i0] = visual
            if n is None:
                break
            i0 += n
        items = [(i, c) for i, s in enumerate(sc["sentences"]) for c in captions_of(s)]
        ends = [items[j][0] != items[j + 1][0] for j in range(len(items) - 1)]
        bounds = None
        if words and words.get(sc["num"]):
            bounds = word_bounds([c for _, c in items], words[sc["num"]], durations[sc["num"]], pauses[sc["num"]])
        how = "words" if bounds else "pauses" if pauses else "words per minute"
        if bounds is None:
            bounds = caption_bounds([spoken_len(c) for _, c in items], durations[sc["num"]],
                                    pauses[sc["num"]] if pauses else None, ends,
                                    [len(re.findall(r"[,;:]", c)) for _, c in items])
        sc["timed_by"] = how
        seen = set()
        for k, (i, c) in enumerate(items):
            if i in shot_at and i not in seen and not (sc["num"] == 1 and i == 0):
                shots.append((shot_at[i], t + bounds[k]))
            seen.add(i)
            caps.append({"start": t + bounds[k], "end": t + bounds[k + 1], "text": c, "scene": sc["num"]})
        t += durations[sc["num"]] + GAP
    shots.append(("poster", t))                  # the whole poster as the end card
    return caps, shots, t + TAIL, starts


# ---- pictures ----------------------------------------------------------------------------------------------------
def fit_top(img):
    """A picture scaled to fit BOX and centred in the top area."""
    s = min(BOX[0] / img.width, BOX[1] / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    top = Image.new("RGB", (W, TOP), BG)
    top.paste(img, ((W - img.width) // 2, (TOP - img.height) // 2))
    return top


def poster_crop(page, rect, zoom=3.0):
    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=pymupdf.Rect(*rect), alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def title_card():
    top = Image.new("RGB", (W, TOP), BG)
    d = ImageDraw.Draw(top)
    d.rounded_rectangle((40, 40, W - 40, TOP - 40), radius=28, fill=NAVY)
    bold = ImageFont.truetype(str(FONTS / "segoeuib.ttf"), 84)
    sub = ImageFont.truetype(str(FONTS / "segoeui.ttf"), 40)
    small = ImageFont.truetype(str(FONTS / "segoeui.ttf"), 32)
    blocks = [(wrap("Language models remember more authors than they say", bold, 1640), bold, (255, 255, 255), 104),
              (wrap("How a question is asked decides how much of an LLM's memory of who wrote a paper comes out",
                    sub, 1640), sub, (200, 210, 227), 56),
              (["Minyan Xu  ·  CS 7980 Research Capstone: Enhancing Memory of LLMs  ·  Northeastern University"],
               small, (175, 192, 218), 46)]
    height = sum(len(lines) * lh for lines, _, _, lh in blocks) + 2 * 40
    y = (TOP - height) / 2
    for k, (lines, font, colour, lh) in enumerate(blocks):
        for line in lines:
            d.text((140, y), line, font=font, fill=colour)
            y += lh
        y += 40 if k < 2 else 0
    return top


def caption_band(text):
    band = Image.new("RGB", (W, BAND), BG)
    if text:
        d = ImageDraw.Draw(band)
        lines = caption_lines(text)
        lh = 56
        y = (BAND - lh * len(lines)) / 2 - 6
        for line in lines:
            d.text(((W - CAPTION_FONT.getlength(line)) / 2, y), line, font=CAPTION_FONT, fill=INK)
            y += lh
    return np.asarray(band)


# ---- audio -------------------------------------------------------------------------------------------------------
TRIM = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.15"
CLEAN = f"highpass=f=80,{TRIM},areverse,{TRIM},areverse,loudnorm=I=-16:TP=-1.5:LRA=11"


def find_takes(folder):
    takes = {}
    for k in SHOTS:
        hits = [p for p in Path(folder).iterdir() if p.is_file() and re.fullmatch(rf"(scene[ _-]?)?0?{k}", p.stem, re.I)]
        if len(hits) != 1:
            raise SystemExit(f"{folder}: expected one recording named {k} (e.g. {k}.m4a), found {[p.name for p in hits]}")
        takes[k] = hits[0]
    return takes


def load_take(path):
    out = subprocess.run([FFMPEG, "-v", "error", "-i", str(path), "-af", CLEAN, "-ac", "1", "-ar", str(RATE),
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    pcm = np.frombuffer(out, dtype=np.int16)
    if len(pcm) < RATE:
        raise SystemExit(f"{path.name}: less than a second of sound after trimming silence")
    return pcm


def pauses_of(pcm, frame=0.02, min_len=0.18):
    """The pauses in a take as (middle, length) in seconds: stretches of at least min_len quieter than the room's
    noise floor (its 10th-percentile frame) plus 8 dB, and at least 15 dB under the loud speech (90th percentile)."""
    n = int(RATE * frame)
    x = pcm[: len(pcm) // n * n].astype(np.float32).reshape(-1, n) / 32768
    db = 20 * np.log10(np.sqrt((x ** 2).mean(axis=1)) + 1e-9)
    quiet = db < min(np.percentile(db, 10) + 8, np.percentile(db, 90) - 15)
    out, run = [], None
    for i, q in enumerate(np.append(quiet, False)):
        if q and run is None:
            run = i
        elif not q and run is not None:
            if (i - run) * frame >= min_len:
                out.append(((run + i) / 2 * frame, (i - run) * frame))
            run = None
    return out


GLOSSARY = ("Qwen3-32B, Gemma 4, BibTeX entry, bibliography file, LLMs, Bidirectional Recurrent Neural Networks, "
            "Shun-ichi Amari, Shunji Kurita, Mike Schuster, Kuldip Paliwal, recall, multiple choice, chat tuning, "
            "probe, hidden state.")       # spellings only: no sentences of the script, or Whisper may copy them
_whisper = []


def word_times(path):
    """A take's words as (token, start, end) in seconds of the cleaned take, from faster-whisper's small.en run
    offline; None if faster-whisper or the cached model is missing."""
    if not _whisper:
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        try:
            from faster_whisper import WhisperModel
            _whisper.append(WhisperModel("small.en", device="cpu", compute_type="int8", local_files_only=True))
        except Exception as e:                   # not installed, or the model is not cached
            print(f"Whisper not available ({type(e).__name__}); captions are timed by pauses")
            _whisper.append(None)
    if _whisper[0] is None:
        return None
    out = subprocess.run([FFMPEG, "-v", "error", "-i", str(path), "-af", CLEAN, "-ac", "1", "-ar", "16000",
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    segs, _ = _whisper[0].transcribe(np.frombuffer(out, dtype=np.float32), language="en", beam_size=5,
                                     word_timestamps=True, condition_on_previous_text=False, vad_filter=False,
                                     initial_prompt=GLOSSARY)
    return [(t, w.start, w.end) for s in segs for w in s.words for t in tokens(w.word)]


def write_track(path, starts, takes_pcm, total):
    track = np.zeros(int(round(total * RATE)), dtype=np.int16)
    for k, pcm in takes_pcm.items():
        start = int(round(starts[k] * RATE))
        track[start:start + len(pcm)] = pcm[: len(track) - start]
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(track.tobytes())


# ---- output ------------------------------------------------------------------------------------------------------
def srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def write_srt(path, caps):
    rows = []
    for i, c in enumerate(caps, 1):
        lines = caption_lines(c["text"])
        rows +=[str(i), f"{srt_time(c['start'])} --> {srt_time(c['end'])}", *lines, ""]
    path.write_text("\n".join(rows), encoding="utf-8")


def render(path, caps, shots, total, stills=None):
    page = pymupdf.open(str(POSTER))[0]
    tops = {"blank": np.asarray(Image.new("RGB", (W, TOP), BG)), "title": np.asarray(title_card()),
            "poster": np.asarray(fit_top(poster_crop(page, tuple(page.rect), zoom=0.8)))}
    for name, rect in REGIONS.items():
        tops[name] = np.asarray(fit_top(poster_crop(page, rect)))
    bands = [caption_band(c["text"]) for c in caps]
    empty = caption_band("")
    bg = np.empty((H, W, 3), dtype=np.uint8)
    bg[:] = BG

    starts = [s for _, s in shots]
    n = int(np.ceil(total * FPS))
    writer = imageio_ffmpeg.write_frames(str(path), (W, H), fps=FPS, quality=None, codec="libx264",
                                         macro_block_size=8, output_params=["-crf", "20", "-preset", "medium",
                                                                            "-tune", "stillimage", "-movflags", "+faststart"])
    writer.send(None)
    last_key, last_bytes, ci = None, None, 0
    still_times = {}
    if stills:
        for j, (name, s) in enumerate(shots):
            end = starts[j + 1] - XFADE if j + 1 < len(shots) else total - FADE_OUT
            still_times[int((s + end) / 2 * FPS)] = f"{j + 1:02d}_{name}"
    for i in range(n):
        t = i / FPS
        j = max(k for k in range(len(shots)) if starts[k] - (XFADE if k else 0) <= t)
        a = shots[j][0]
        alpha = 1.0 if j == 0 or t >= starts[j] else 1 - (starts[j] - t) / XFADE
        b = shots[j - 1][0] if alpha < 1 else None
        while ci < len(caps) and caps[ci]["end"] <= t:
            ci += 1
        cap = ci if ci < len(caps) and caps[ci]["start"] <= t < caps[ci]["end"] else None
        g = min(1.0, t / FADE_IN, (total - t) / FADE_OUT)
        key = (a, b, round(alpha, 3), cap, round(g, 3))
        if key != last_key:
            frame = np.empty((H, W, 3), dtype=np.uint8)
            if b is None:
                frame[:TOP] = tops[a]
            else:
                frame[:TOP] = (tops[b] * (1 - alpha) + tops[a] * alpha).astype(np.uint8)
            frame[TOP:] = bands[cap] if cap is not None else empty
            if g < 1:
                frame = (bg * (1 - g) + frame * g).astype(np.uint8)
            last_key, last_bytes = key, frame.tobytes()
            last_frame = frame
        if stills and i in still_times:
            Image.fromarray(last_frame).save(Path(stills) / f"{still_times[i]}.png")
        writer.send(last_bytes)
    writer.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audio", help="folder with one recording per scene, named 1 to 8")
    ap.add_argument("--stills", help="folder for one still per shot (for checking)")
    ap.add_argument("--out", help="the .mp4 to write (default: docs/video/Generate_then_Select_video.mp4 with "
                                  "--audio, docs/video/preview_silent.mp4 without)")
    ap.add_argument("--no-whisper", action="store_true", help="time the captions by pauses only")
    ap.add_argument("--scenes", help="a shorter cut: the scenes to keep, e.g. 1,4,5,6,8 (must start with 1; needs --out)")
    args = ap.parse_args()
    scenes = read_scenes()
    if args.scenes:
        keep = [int(k) for k in args.scenes.split(",")]
        if keep[0] != 1 or keep != sorted(set(keep)) or not set(keep) <= {sc["num"] for sc in scenes}:
            raise SystemExit("--scenes: scene numbers in order, starting with 1 (the title card)")
        if not args.out:
            raise SystemExit("--scenes needs --out, so that a shorter cut never replaces the full video")
        scenes = [sc for sc in scenes if sc["num"] in keep]
    if args.stills:
        Path(args.stills).mkdir(parents=True, exist_ok=True)
    pauses = words = None
    if args.audio:
        takes = {k: p for k, p in find_takes(args.audio).items() if k in {sc["num"] for sc in scenes}}
        pcm = {k: load_take(p) for k, p in takes.items()}
        durations = {k: len(v) / RATE for k, v in pcm.items()}
        pauses = {k: pauses_of(v) for k, v in pcm.items()}
        if not args.no_whisper:
            words = {k: word_times(p) for k, p in takes.items()}
        out = OUTDIR / "Generate_then_Select_video.mp4"
    else:
        durations = {sc["num"]: sum(len(s.split()) for s in sc["sentences"]) / WPM * 60 for sc in scenes}
        out = OUTDIR / "preview_silent.mp4"
    if args.out:
        out = Path(args.out).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
    caps, shots, total, starts = timeline(scenes, durations, pauses, words)
    for sc in scenes:
        print(f"scene {sc['num']} {sc['title']}: {durations[sc['num']]:.1f} s, captions timed by {sc['timed_by']}")
    print("shots: " + ", ".join(f"{name} @ {s:.1f}s" for name, s in shots) + f"; total {total:.1f} s")
    if args.audio:
        silent = out.with_name(out.stem + "_video_only.mp4")
        wav = out.with_name(out.stem + "_narration.wav")
        render(silent, caps, shots, total, args.stills)
        write_track(wav, starts, pcm, total)
        subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(silent), "-i", str(wav), "-c:v", "copy", "-c:a", "aac",
                        "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out)], check=True)
        silent.unlink()
        wav.unlink()
    else:
        render(out, caps, shots, total, args.stills)
    write_srt(out.with_suffix(".srt"), caps)
    print(f"wrote {out} and {out.with_suffix('.srt').name}")


if __name__ == "__main__":
    main()
