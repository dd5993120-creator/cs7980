#!/usr/bin/env bash
# Session 5, part D (the newer models) on its own VM, in parallel with the Qwen3-32B parts.
#   bash tools/s5d_run2.sh <G4|A100|L4> [max_minutes_to_wait] [parts]
# (s5d_run.sh without L4; a copy, so that a running s5d_run.sh is never edited)
# G4 (session gts2): bf16 checkpoints, tags gemma4 and qwen38. A100, 40 GB (session gtsd): FP8
# checkpoints (Qwen's official FP8; RedHatAI's FP8-dynamic for Gemma 4), tags gemma4_fp8 and
# qwen38_fp8. Asks for the GPU for up to max_minutes; the first of two parallel instances to get
# one writes data/outputs/s5_d.lock and the other gives up. Then install, upload the bundle, run
# new_model_run for each model in a fresh kernel, download an archive of /content/outputs to
# data/outputs/s5_d_<gpu>/ and stop the session. Default parts: "own" and "mc" (the title-variant
# parts need part A's variants).
cd "$(dirname "$0")/.." || exit 1
export MSYS_NO_PATHCONV=1 PYTHONIOENCODING=utf-8
C=./.venv-colab/Scripts/colab
GPU="${1:?G4, A100 or L4}"
MAX_MIN="${2:-40}"
PARTS="${3:-(\"own\", \"mc\")}"
LOG=data/outputs/gpu_attempts.log
LOCK=data/outputs/s5_d.lock
[ "$1" = L4 ] && LOCK=data/outputs/s5_d_l4.lock  # the int4 run does not stop the bf16/FP8 ones
if [ "$GPU" = G4 ]; then
  S=gts2; WAIT=1500; PREC=bf16
  MODELS="gemma4 google/gemma-4-31B-it qwen38 Qwen/Qwen3.8-27B"
elif [ "$GPU" = L4 ]; then  # 24 GB: Google's QAT int4 Gemma 4 and RedHatAI's INT4 Qwen3.8; MC on the subset
  S=gtsl; WAIT=600; PREC="int4 weights (w4a16)"
  MODELS="gemma4_int4 google/gemma-4-31B-it-qat-w4a16-ct qwen38_int4 RedHatAI/Qwen3.8-27B-INT4"
  [ -z "$3" ] && PARTS='("own", "mc_subset")'
else
  S=gtsd; WAIT=600; PREC="fp8 weights (w8a16 on Ampere)"
  MODELS="qwen38_fp8 Qwen/Qwen3.8-27B-FP8 gemma4_fp8 RedHatAI/gemma-4-31B-it-FP8-dynamic"
fi
quiet() { grep -av "enable_update_check\|new version\|colab update"; }
have() { $C sessions 2>&1 | grep -q "\[$S\]"; }
start=$(date +%s)
until have; do
  [ -f "$LOCK" ] && { echo "$(date +%H:%M:%S) $LOCK exists: part D runs elsewhere"; exit 0; }
  [ $(( ($(date +%s) - start) / 60 )) -ge "$MAX_MIN" ] && { echo "$(date +%H:%M:%S) NO $GPU after $MAX_MIN minutes"; exit 1; }
  t0=$(date +%s)
  out=$(COLAB_CLI_REQUEST_TIMEOUT=$WAIT timeout $((WAIT + 300)) $C new -s "$S" --gpu "$GPU" 2>&1 | quiet \
        | grep -aE "READY|Error|rejected|Unavailable|Gateway" | grep -av "^ *│" | tr -s ' ' | tail -1)
  line="$(date +%H:%M:%S) --gpu $GPU ($S) after $(( $(date +%s) - t0 ))s: ${out:-no answer}"
  echo "$line"; echo "$(date +%F) $line" >> "$LOG"
  have || sleep 30
done
if [ -f "$LOCK" ]; then
  echo "$(date +%H:%M:%S) got $GPU but $LOCK exists: stopping $S"
  $C stop -s "$S" 2>&1 | quiet | tail -1
  exit 0
fi
echo "$S $GPU $(date +%F_%H:%M:%S)" > "$LOCK"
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
print("installed", {p: md.version(p) for p in ("vllm", "torch", "transformers")})
EOF
echo "$(date +%H:%M:%S) install"
$C exec -s "$S" -f "$TMP/install.py" --timeout 1800 2>&1 | quiet | tail -2
$C upload -s "$S" colab/gts_bundle.zip /content/gts_bundle.zip 2>&1 | quiet | tail -1
first=1
set -- $MODELS
while [ $# -ge 2 ]; do
  TAG=$1; MODEL=$2; shift 2
  [ $first -eq 0 ] && $C restart-kernel -s "$S" 2>&1 | quiet | tail -1
  first=0
  F="$TMP/run_$TAG.py"
  {
    # other models' weights out of the RAM disk first, so remote_steps.py puts HF_HOME there
    printf 'import glob, shutil\nfor _d in glob.glob("/dev/shm/hf/hub/models--*"):\n'
    printf '    if not _d.endswith("models--%s"):\n        shutil.rmtree(_d, ignore_errors=True)\n' "${MODEL//\//--}"
    cat colab/remote_steps.py colab/session3.py colab/session4.py colab/hold.py colab/session5.py colab/session5_new.py
    printf '\nload_new("%s", 0.92, "%s")\nnew_model_run("%s", parts=%s)\n' "$MODEL" "$PREC" "$TAG" "$PARTS"
  } > "$F"
  echo "$(date +%H:%M:%S) $TAG ($MODEL)"
  $C exec -s "$S" -f "$F" --timeout 3600 2>&1 | quiet | grep -av " alive$" \
    | grep -aE "loaded|greedy|MC|mc_|DONE|ERROR|Error|skipped|refused" | tail -14
done
echo 'pack("outputs_s5d.tar.gz")' > "$TMP/pack.py"
$C exec -s "$S" -f "$TMP/pack.py" --timeout 900 2>&1 | quiet | tail -1
DEST="data/outputs/s5_d_$(echo "$GPU" | tr 'A-Z' 'a-z')"
mkdir -p "$DEST"
$C download -s "$S" /content/outputs_s5d.tar.gz "$DEST/outputs_s5d.tar.gz" 2>&1 | quiet | tail -1
ls -la "$DEST"
$C stop -s "$S" 2>&1 | quiet | tail -1
echo "$(date +%H:%M:%S) part D on $GPU finished"
