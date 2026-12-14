#!/usr/bin/env bash
# Second resume of session 5's L4 plan on the live session gtsl (2026-11-23). In eager mode Gemma 4's
# int4 weights (about 19 GiB) still left no room for the KV cache at 92% of the L4's 22 GiB, so Gemma
# gets 97% with small batches. Waits for the running qwen38_int4_r2 job; then Gemma (variants first);
# then Qwen3.8 again for the parts that need the variants (variants_step() there writes them only if
# Gemma did not); packs, downloads to data/outputs/s5_l4/ and stops the session.
#   bash tools/s5_l4_resume2.sh
cd "$(dirname "$0")/.." || exit 1
export MSYS_NO_PATHCONV=1 PYTHONIOENCODING=utf-8
C=./.venv-colab/Scripts/colab
S=gtsl
LOCAL=data/outputs/s5_l4
quiet() { grep -av "enable_update_check\|new version\|colab update"; }
bash tools/mirror_remote.sh "$LOCAL" "$S" "S5 PIPELINE DONE" > "$LOCAL/mirror_r3.log" 2>&1 &
MIRROR=$!
TMP="$(cygpath -m "$(mktemp -d)")"
FILES="colab/remote_steps.py colab/session3.py colab/session4.py colab/hold.py colab/session5.py colab/session5_new.py"
bash tools/s5_wait.sh "$S" qwen38_int4_r2 300
Q2=$?
echo "$(date +%H:%M:%S) qwen38_int4_r2: exit $Q2"
ALL='parts=("own", "mc_subset", "variants", "mc_fake_subset")'
{ cat $FILES; printf '\n%s\n' \
    'load_new("google/gemma-4-31B-it-qat-w4a16-ct", 0.97, "int4 weights (w4a16), QAT", 2048, True, max_num_seqs=64, max_num_batched_tokens=2048)' \
    'variants_step()' "new_model_run(\"gemma4_int4\", $ALL)"; } > "$TMP/job_g3.py"
bash tools/s5_job.sh "$S" gemma4_int4_r3 "$TMP/job_g3.py" 300
G3=$?
echo "$(date +%H:%M:%S) gemma4_int4_r3: exit $G3"
if [ "$Q2" = 0 ]; then QP='parts=("variants", "mc_fake_subset")'; else QP="$ALL"; fi
{ cat $FILES; printf '\n%s\n' 'load_new("RedHatAI/Qwen3.8-27B-INT4", 0.92, "int4 weights (w4a16)", 2048, True)' \
    'variants_step()' "new_model_run(\"qwen38_int4\", $QP)"; } > "$TMP/job_q3.py"
bash tools/s5_job.sh "$S" qwen38_int4_r3 "$TMP/job_q3.py" 300
echo "$(date +%H:%M:%S) qwen38_int4_r3: exit $?"
{ cat colab/remote_steps.py; printf '\n%s\n' 'pack("outputs_s5_l4.tar.gz")' 'log("S5 PIPELINE DONE")'; } > "$TMP/job_p.py"
bash tools/s5_job.sh "$S" pack_r3 "$TMP/job_p.py" 30
$C download -s "$S" /content/outputs_s5_l4.tar.gz "$LOCAL/outputs_s5_l4.tar.gz" 2>&1 | quiet | tail -1
sleep 90; kill $MIRROR 2>/dev/null
ls -la "$LOCAL" | tail -4
$C stop -s "$S" 2>&1 | quiet | tail -1
echo "$(date +%H:%M:%S) L4 resume 2 finished"
