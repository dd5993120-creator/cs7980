#!/usr/bin/env bash
# Session 5: the title variants on an L4 (session gtsv), while no G4 is free.
#   bash tools/s5v_l4.sh [max_minutes_to_wait]
# Gemma 4 31B (Google's QAT int4) writes the fake and paraphrased title of every paper
# (variants_step of colab/session5.py), then answers with them (bib3 and chat greedy, and the
# fake-title L1 multiple choice on the 1,023-paper subset); then Qwen3.8-27B (INT4) does the same
# with Gemma's titles. One set of titles for every model, written by a model of another family than
# Qwen3-32B: upload data/outputs/s5/s5_variants_* to the G4 before session5_qwen() and Qwen3-32B
# answers with the same titles. Downloads an archive to data/outputs/s5_v_l4/ and stops the session.
cd "$(dirname "$0")/.." || exit 1
export MSYS_NO_PATHCONV=1 PYTHONIOENCODING=utf-8
C=./.venv-colab/Scripts/colab
S=gtsv
MAX_MIN="${1:-30}"
LOG=data/outputs/gpu_attempts.log
quiet() { grep -av "enable_update_check\|new version\|colab update"; }
have() { $C sessions 2>&1 | grep -q "\[$S\]"; }
start=$(date +%s)
until have; do
  [ $(( ($(date +%s) - start) / 60 )) -ge "$MAX_MIN" ] && { echo "$(date +%H:%M:%S) NO L4 after $MAX_MIN minutes"; exit 1; }
  t0=$(date +%s)
  out=$(COLAB_CLI_REQUEST_TIMEOUT=600 timeout 900 $C new -s "$S" --gpu L4 2>&1 | quiet \
        | grep -aE "READY|Error|rejected|Unavailable|Gateway" | grep -av "^ *│" | tr -s ' ' | tail -1)
  line="$(date +%H:%M:%S) --gpu L4 ($S) after $(( $(date +%s) - t0 ))s: ${out:-no answer}"
  echo "$line"; echo "$(date +%F) $line" >> "$LOG"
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
print("installed", {p: md.version(p) for p in ("vllm", "torch", "transformers")})
EOF
echo "$(date +%H:%M:%S) install"
$C exec -s "$S" -f "$TMP/install.py" --timeout 1800 2>&1 | quiet | tail -2
$C upload -s "$S" colab/gts_bundle.zip /content/gts_bundle.zip 2>&1 | quiet | tail -1
PREC="int4 weights (w4a16)"
first=1
for pair in "gemma4_int4 google/gemma-4-31B-it-qat-w4a16-ct" "qwen38_int4 RedHatAI/Qwen3.8-27B-INT4"; do
  set -- $pair
  TAG=$1; MODEL=$2
  [ $first -eq 0 ] && $C restart-kernel -s "$S" 2>&1 | quiet | tail -1
  F="$TMP/run_$TAG.py"
  {
    cat colab/remote_steps.py colab/session3.py colab/session4.py colab/hold.py colab/session5.py colab/session5_new.py
    printf '\nload_new("%s", 0.92, "%s")\n' "$MODEL" "$PREC"
    [ $first -eq 1 ] && printf 'variants_step()\n'
    printf 'new_model_run("%s", parts=("variants", "mc_fake_subset"))\n' "$TAG"
  } > "$F"
  first=0
  echo "$(date +%H:%M:%S) $TAG ($MODEL)"
  $C exec -s "$S" -f "$F" --timeout 5400 2>&1 | quiet | grep -av " alive$" \
    | grep -aE "loaded|variants|\[fake\]|\[para\]|answers done|mc_|DONE|ERROR|Error|skipped|refused" | tail -16
done
echo 'pack("outputs_s5v.tar.gz")' > "$TMP/pack.py"
$C exec -s "$S" -f "$TMP/pack.py" --timeout 900 2>&1 | quiet | tail -1
mkdir -p data/outputs/s5_v_l4
$C download -s "$S" /content/outputs_s5v.tar.gz data/outputs/s5_v_l4/outputs_s5v.tar.gz 2>&1 | quiet | tail -1
ls -la data/outputs/s5_v_l4
$C stop -s "$S" 2>&1 | quiet | tail -1
echo "$(date +%H:%M:%S) variants on L4 finished"
