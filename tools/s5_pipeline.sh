#!/usr/bin/env bash
# Session 5 on one VM, job by job (tools/s5_job.sh): get the GPU, install, upload the bundle, run
# the plan's jobs in order with a mirror alongside, download an archive, stop the session.
#   bash tools/s5_pipeline.sh <plan> [max_minutes_to_wait] [steps]
#   g4    session gts, mirror to data/outputs/s5: a G4 (RTX PRO 6000, 96 GB), bf16. Steps (default
#         "qwen_b qwen_a probe gemma4 qwen38"): Qwen3-32B part B, part A, the probe (part C), then
#         Gemma 4 31B and Qwen3.8-27B (part D, all parts). Also (2026-12-06, not in the default):
#         gemma4_bib, Gemma 4's BibTeX answers again (own, fake and paraphrased titles) after the BOS fix
#         (gts.formats.with_bos); bib3x, bib3 on Qwen3-32B with three other sets of example papers and
#         with the original set again (colab/session5.py session5_bib3x); gemma4_bibchat, bib3 in the chat
#         template (bib3chat) on Gemma 4 (own, fake and paraphrased titles), since the BOS did not help;
#         qwen_bibchat, bib3chat on Qwen3-32B (own titles), to show what the chat changes;
#         gemma4base_bib, raw bib3 on Gemma 4's pretrained checkpoint (google/gemma-4-31B; own, fake and
#         paraphrased titles), after a check that the prompt starts with exactly one BOS token;
#         gemma4base_fmt (2026-12-07), the listing (list3) and BibTeX without examples (bib0) on the
#         pretrained checkpoint (own titles), to separate the BibTeX format from the checkpoint.
#   a100  session gtsa, mirror to data/outputs/s5_a100: a standard 40 GB A100 (added 2026-11-24 after a
#         day without a G4; the user agreed to FP8 there). Steps (default "qwen32_fp8 probe gemma4_int4
#         qwen38_int4_a"): Qwen3-32B in FP8 (RedHatAI FP8-dynamic: 8-bit weights, 16-bit compute on an
#         A100) run as one more part-D model, part A's titles included; the probe in bf16 with the later
#         layers in CPU RAM (the same computation, slower); Gemma 4 31B QAT int4, all parts; part A on
#         Qwen3.8-27B INT4.
#   l4    session gtsl, mirror to data/outputs/s5_l4: an L4 (24 GB). Steps (default "qwen38_int4_a"):
#         part A on Qwen3.8-27B INT4 (its own-title run, step "qwen38_int4", was done on 2026-11-23).
# Every model answers the title variants Qwen3-32B wrote in bf16 (found locally and uploaded). A step
# whose closing log line is already in a local progress log is skipped (qwen32_fp8 once part A has run
# in bf16, the probe, qwen38_int4_a), so plans running side by side do not repeat each other. A job
# that finds the session gone stops the pipeline (exit 5), so it can be started again for the steps
# left. A job past its limit (minutes, the last argument of run) or silent for S5_STALL_MIN minutes
# (default 30) is killed on the VM, and the next job starts.
cd "$(dirname "$0")/.." || exit 1
export MSYS_NO_PATHCONV=1 PYTHONIOENCODING=utf-8
C=./.venv-colab/Scripts/colab
PLAN="${1:?g4, a100 or l4}"; MAX_MIN="${2:-60}"
case "$PLAN" in
  g4) S=gts; LOCAL=data/outputs/s5; DEFAULT="qwen_b qwen_a probe gemma4 qwen38" ;;
  a100) S=gtsa; LOCAL=data/outputs/s5_a100; DEFAULT="qwen32_fp8 probe gemma4_int4 qwen38_int4_a" ;;
  l4) S=gtsl; LOCAL=data/outputs/s5_l4; DEFAULT="qwen38_int4_a" ;;
  *) echo "plan: g4, a100 or l4"; exit 1 ;;
esac
STEPS=" ${3:-$DEFAULT} "
LOG=data/outputs/gpu_attempts.log
quiet() { grep -av "enable_update_check\|new version\|colab update"; }
mkdir -p "$LOCAL"
have() { timeout 120 $C sessions 2>&1 | grep -q "\[$S\]"; }
attempt() {  # gpu, request timeout, extra options
  local gpu=$1 wait=$2; shift 2
  local t0 out
  t0=$(date +%s)
  out=$(COLAB_CLI_REQUEST_TIMEOUT=$wait timeout $((wait + 300)) $C new -s "$S" --gpu "$gpu" "$@" 2>&1 | quiet \
        | grep -aE "READY|Error|rejected|Unavailable|Gateway" | grep -av "^ *│" | tr -s ' ' | tail -1)
  local line="$(date +%H:%M:%S) --gpu $gpu $* ($S) after $(( $(date +%s) - t0 ))s: ${out:-no answer}"
  echo "$line"; echo "$(date +%F) $line" >> "$LOG"
}
start=$(date +%s)
until have; do
  [ $(( ($(date +%s) - start) / 60 )) -ge "$MAX_MIN" ] && { echo "$(date +%H:%M:%S) NO GPU for $PLAN after $MAX_MIN minutes"; exit 1; }
  case "$PLAN" in  # on 2026-11-24 L4 and A100 gave no answer within 10-15 minutes all day: wait for the server
    g4) attempt G4 1500; have && break; attempt A100 300 --high-mem ;;
    a100) attempt A100 1500 ;;
    l4) attempt L4 1500 ;;
  esac
  have || sleep 30
done
echo "$(date +%H:%M:%S) GOT $($C sessions 2>&1 | grep "\[$S\]")"
TMP="$(cygpath -m "$(mktemp -d)")"
cat > "$TMP/install.py" <<'EOF'
import importlib.metadata as md
import subprocess
import sys

pkgs = ["vllm==0.32.0", "nameparser==1.1.3", "Unidecode==1.3.8"]
try:
    subprocess.check_call(["uv", "pip", "install", "--system", "-q"] + pkgs)
except Exception:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q"] + pkgs)
print("installed", {p: md.version(p) for p in ("vllm", "torch", "transformers")}, flush=True)
EOF
bash tools/s5_job.sh "$S" install "$TMP/install.py" 40 || { echo "install failed"; exit 1; }
for i in 1 2 3 4 5; do
  $C upload -s "$S" colab/gts_bundle.zip /content/gts_bundle.zip 2>&1 | quiet | grep -aq Uploaded && break
  sleep 20
done
bash tools/mirror_remote.sh "$LOCAL" "$S" "S5 PIPELINE DONE" > "$LOCAL/mirror.log" 2>&1 &
MIRROR=$!
FILES="colab/remote_steps.py colab/session3.py colab/session4.py colab/hold.py colab/session5.py colab/session5_new.py"
only_model() {  # job lines that delete every cached model but $1 (RAM disk and disk) and the pip caches, to
  # make room; they go first, before remote_steps.py picks the RAM disk or the disk by its free space
  printf 'import glob, shutil\nfor _d in glob.glob("/dev/shm/hf/hub/models--*") + glob.glob("/root/.cache/huggingface/hub/models--*"):\n    if not _d.endswith("models--%s"):\n        shutil.rmtree(_d, ignore_errors=True)\nfor _d in ("/root/.cache/uv", "/root/.cache/pip"):\n    shutil.rmtree(_d, ignore_errors=True)\n' "${1//\//--}"
}
mkjob() {  # tag, the one model to keep cached ("-" leaves the caches alone), then lines of calls
  local tag=$1 keep=$2; shift 2
  { [ "$keep" = - ] || only_model "$keep"; cat $FILES; printf '\n'; printf '%s\n' "$@"; } > "$TMP/job_$tag.py"
  echo "$TMP/job_$tag.py"
}
run() {  # tag, job file, max minutes
  echo "$(date +%H:%M:%S) job $1"
  bash tools/s5_job.sh "$S" "$1" "$2" "${3:-180}"
  local code=$?
  echo "$(date +%H:%M:%S) job $1 exit $code"
  if [ "$code" = 4 ]; then
    echo "$(date +%H:%M:%S) the session is gone: pipeline stopped"
    kill $MIRROR 2>/dev/null
    exit 5
  fi
}
want() { case "$STEPS" in *" $1 "*) return 0 ;; esac; return 1; }
step() {  # step $1 was asked for, and its closing log line $2 is in no local progress log yet
  want "$1" || return 1
  if cat data/outputs/s5/progress*.log data/outputs/s5_a100/progress*.log data/outputs/s5_l4/progress*.log 2>/dev/null \
       | grep -aqF "$2"; then
    echo "$(date +%H:%M:%S) step $1 skipped: \"$2\" is already in a local progress log"
    return 1
  fi
  return 0
}
upload_variants() {  # the title variants Qwen3-32B wrote (2026-11-23: every fake title, the first 2,048
  # paraphrases), so that every model answers the same titles; variants_step() writes only the missing ones
  local src=""
  for d in data/outputs/s5 data/outputs/s5_l4; do
    [ "$(ls $d/s5_variants_fake/chunk_*.jsonl.gz $d/s5_variants_para/chunk_*.jsonl.gz 2>/dev/null | wc -l)" -ge 1 ] && { src=$d; break; }
  done
  [ -z "$src" ] && { echo "$(date +%H:%M:%S) no local variants: Qwen3-32B writes its own"; return; }
  echo 'import os; [os.makedirs(f"/content/outputs/s5_variants_{k}", exist_ok=True) for k in ("fake", "para")]; print("dirs ok")' > "$TMP/mk.py"
  timeout 150 $C exec -s "$S" -f "$TMP/mk.py" --timeout 60 2>&1 | quiet | tail -1
  for k in fake para; do
    for f in "$src"/s5_variants_$k/chunk_*.jsonl.gz; do
      [ -f "$f" ] || continue
      timeout 300 $C upload -s "$S" "$f" "/content/outputs/s5_variants_$k/$(basename "$f")" 2>&1 | quiet | tail -1
    done
  done
  echo "$(date +%H:%M:%S) uploaded the variants from $src"
}
PROBE_CALLS='\nprobe_features_step()\nprobe_fit_step()\n'
if [ "$PLAN" = g4 ]; then
  want qwen_b && run qwen_b "$(mkjob qwen_b - 'load3(0.88)' 'session5_qwen_b()')" 100
  # 2026-11-29: also when only the new models run (part A on Qwen3-32B ran in FP8 on 11-27), since their
  # variant parts need the titles Qwen3-32B wrote
  { want qwen_a || want gemma4 || want qwen38 || want gemma4_bib || want gemma4_bibchat || want gemma4base_bib; } && upload_variants
  want qwen_a && run qwen_a "$(mkjob qwen_a - 'load3(0.88)' 'session5_qwen_a()' \
     'meta_step({"session": 5, "parts": "A and B", "gpu_memory_utilization": spec["gpu_memory_utilization"]})')" 120
  { cat colab/remote_steps.py colab/session5_probe.py; printf "$PROBE_CALLS"; } > "$TMP/job_probe.py"
  step probe "probe scores written for" && run probe "$TMP/job_probe.py" 240
  # 2026-12-06: a model whose full run is already in a local progress log is skipped (a relaunch after a lost
  # session redoes only what is missing)
  for pair in "gemma4 google/gemma-4-31B-it" "qwen38 Qwen/Qwen3.8-27B"; do
    set -- $pair
    step "$1" "S5 NEW $1 DONE" && run "$1" "$(mkjob "$1" "$2" "load_new(\"$2\", 0.88)" "new_model_run(\"$1\")")" 150
  done
  # 2026-12-06: Gemma 4's BibTeX answers again (own, fake and paraphrased titles): its tokenizer does not add
  # the BOS token, and the raw BibTeX prompts of the first run had none (gts.formats.with_bos now adds it)
  step gemma4_bib "S5 NEW gemma4 PART DONE (own, variants; formats bib3)" && run gemma4_bib "$(mkjob gemma4_bib google/gemma-4-31B-it \
       'load_new("google/gemma-4-31B-it", 0.88)' 'new_model_run("gemma4", ("own", "variants"), fmts=("bib3",))')" 60
  # 2026-12-06: bib3 on Qwen3-32B (bf16) with three other sets of example papers, and with the original set
  # again (run-to-run noise)
  step bib3x "S5 BIB3X DONE" && run bib3x "$(mkjob bib3x Qwen/Qwen3-32B 'load3(0.88)' 'session5_bib3x()')" 90
  # 2026-12-06: the BOS did not help (Gemma 4's instruction-tuned checkpoint does not continue raw BibTeX text),
  # so bib3 in the chat template: the user turn shows the examples, the model's turn starts the entry. Gemma 4 on
  # its own, fake and paraphrased titles; then Qwen3-32B (bf16) on its own titles, to show what the chat changes
  # where the raw prompt works
  step gemma4_bibchat "S5 NEW gemma4 PART DONE (own, variants; formats bib3chat)" && run gemma4_bibchat "$(mkjob gemma4_bibchat \
       google/gemma-4-31B-it 'load_new("google/gemma-4-31B-it", 0.88)' 'new_model_run("gemma4", ("own", "variants"), fmts=("bib3chat",))')" 60
  step qwen_bibchat "S5 NEW qwen32_bf16 PART DONE (own; formats bib3chat)" && run qwen_bibchat "$(mkjob qwen_bibchat Qwen/Qwen3-32B \
       'load3(0.88)' 'new_model_run("qwen32_bf16", ("own",), fmts=("bib3chat",))')" 45
  # 2026-12-06: in the chat both models mostly write placeholders, so raw bib3 on Gemma 4's pretrained checkpoint
  # (no chat template: vLLM keeps its tokenizer's BOS), on its own, fake and paraphrased titles; bos_check() stops
  # the job before the answers if the prompt does not start with exactly one BOS token
  step gemma4base_bib "S5 NEW gemma4base PART DONE (own, variants; formats bib3)" && run gemma4base_bib "$(mkjob gemma4base_bib \
       google/gemma-4-31B 'load_new("google/gemma-4-31B", 0.88)' 'bos_check()' \
       'new_model_run("gemma4base", ("own", "variants"), fmts=("bib3",))')" 60
  # 2026-12-07: the pretrained checkpoint recalls the most with raw bib3, so the listing (list3) and BibTeX without
  # examples (bib0) on it (own titles), to separate the BibTeX format from the checkpoint; each prompt's BOS first
  step gemma4base_fmt "S5 NEW gemma4base PART DONE (own; formats list3, bib0)" && run gemma4base_fmt "$(mkjob gemma4base_fmt \
       google/gemma-4-31B 'load_new("google/gemma-4-31B", 0.88)' 'bos_check("list3")' 'bos_check("bib0")' \
       'new_model_run("gemma4base", ("own",), fmts=("list3", "bib0"))')" 60
else
  { want qwen32_fp8 || want gemma4_int4 || want qwen38_int4_a; } && upload_variants
  # qwen32_fp8: 32 GiB of FP8 weights leave a short KV cache on a 40 GB A100, so fewer sequences and
  # batched tokens than load_new's defaults, and eager. The MC first (the subset, real and fake title),
  # then the own-title answers (the FP8 baseline) and the variant answers. Skipped once part A ran in bf16.
  step qwen32_fp8 "S5 QWEN A DONE" && run qwen32_fp8 "$(mkjob qwen32_fp8 RedHatAI/Qwen3-32B-FP8-dynamic \
       'load_new("RedHatAI/Qwen3-32B-FP8-dynamic", 0.93, "fp8 weights (w8a16 on an A100)", 2048, True, max_num_seqs=128, max_num_batched_tokens=4096)' \
       'new_model_run("qwen32_fp8", ("mc_subset", "mc_fake_subset"))' 'new_model_run("qwen32_fp8", ("own", "variants"))')" 330
  # probe: Qwen3-32B in bf16 through transformers, on a 40 GB GPU with its later layers in CPU RAM
  { only_model Qwen/Qwen3-32B; cat colab/remote_steps.py colab/session5_probe.py; printf "$PROBE_CALLS"; } > "$TMP/job_probe.py"
  step probe "probe scores written for" && run probe "$TMP/job_probe.py" 300
  # gemma4_int4 (2026-11-24): parts D and A on Gemma 4 31B. Its QAT int4 weights left no room for a KV cache
  # on an L4 (2026-11-23), so the job checks the GPU first. No variants_step(): Gemma 4 answers the titles
  # Qwen3-32B wrote; eager, as on the L4, so that torch.compile cannot fail the load.
  # 2026-12-06: the int4 run is the fallback for days without a G4, so it is skipped once Gemma 4 has run in
  # bf16 on a G4 (or once it has itself run all its parts)
  P='parts=("own", "mc_subset", "variants", "mc_fake_subset")'
  step gemma4_int4 "S5 NEW gemma4 DONE" && step gemma4_int4 "S5 NEW gemma4_int4 PART DONE (own, variants, mc_subset, mc_fake_subset)" \
    && run gemma4_int4 "$(mkjob gemma4_int4 google/gemma-4-31B-it-qat-w4a16-ct 'from gts.generate import gpu_memory_gib' \
       'if gpu_memory_gib() < 30: log(f"gemma4_int4 skipped: {gpu_memory_gib():.0f} GiB leaves no room for a KV cache")' \
       "else: load_new(\"google/gemma-4-31B-it-qat-w4a16-ct\", 0.92, \"int4 weights (w4a16), QAT\", 2048, True); new_model_run(\"gemma4_int4\", $P)")" 300
  # qwen38_int4_a (2026-11-24): part A on Qwen3.8-27B INT4, whose own-title answers and subset MC are done
  # (step qwen38_int4): the fake-title MC on the subset first, then the variant answers. An L4 chunk can
  # take ~30 minutes: start the l4 plan with S5_STALL_MIN=75.
  step qwen38_int4_a "S5 NEW qwen38_int4 PART DONE (variants)" && run qwen38_int4_a "$(mkjob qwen38_int4_a RedHatAI/Qwen3.8-27B-INT4 \
       'load_new("RedHatAI/Qwen3.8-27B-INT4", 0.92, "int4 weights (w4a16)", 2048, True)' \
       'new_model_run("qwen38_int4", ("mc_fake_subset",))' 'new_model_run("qwen38_int4", ("variants",))')" 330
  want qwen38_int4 && run qwen38_int4 "$(mkjob qwen38_int4 - 'load_new("RedHatAI/Qwen3.8-27B-INT4", 0.92, "int4 weights (w4a16)", 2048)' \
                     "new_model_run(\"qwen38_int4\", $P)")" 200
fi
echo 'pack("outputs_s5_'"$PLAN"'.tar.gz"); log("S5 PIPELINE DONE")' > "$TMP/pack_calls.txt"
{ cat colab/remote_steps.py; printf '\n'; cat "$TMP/pack_calls.txt"; } > "$TMP/job_pack.py"
run pack "$TMP/job_pack.py" 30
timeout 600 $C download -s "$S" "/content/outputs_s5_$PLAN.tar.gz" "$LOCAL/outputs_s5_$PLAN.tar.gz" 2>&1 | quiet | tail -1
sleep 90; kill $MIRROR 2>/dev/null
ls -la "$LOCAL" | tail -5
timeout 120 $C stop -s "$S" 2>&1 | quiet | tail -1
echo "$(date +%H:%M:%S) pipeline $PLAN finished"
