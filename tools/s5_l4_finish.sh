#!/usr/bin/env bash
# Finish session 5's L4 run (2026-11-23): Qwen3.8-27B INT4 decodes at about 45 tokens/s on the L4
# (hybrid model: vLLM gives each request a 1,568-token block, so 1.65 GiB of KV cache holds about four
# requests), and Gemma 4's int4 weights leave no room for a KV cache. So the L4 keeps only the running
# qwen38_int4_r2 job (chat and bib3 greedy on all papers, the MC on the 1,023-paper subset); the
# title variants and the bf16 models wait for a G4. Waits for that job, packs, downloads to
# data/outputs/s5_l4/ and stops the session.
#   bash tools/s5_l4_finish.sh
cd "$(dirname "$0")/.." || exit 1
export MSYS_NO_PATHCONV=1 PYTHONIOENCODING=utf-8
C=./.venv-colab/Scripts/colab
S=gtsl
LOCAL=data/outputs/s5_l4
quiet() { grep -av "enable_update_check\|new version\|colab update"; }
bash tools/mirror_remote.sh "$LOCAL" "$S" "S5 PIPELINE DONE" > "$LOCAL/mirror_r4.log" 2>&1 &
MIRROR=$!
TMP="$(cygpath -m "$(mktemp -d)")"
bash tools/s5_wait.sh "$S" qwen38_int4_r2 400
echo "$(date +%H:%M:%S) qwen38_int4_r2: exit $?"
{ cat colab/remote_steps.py; printf '\n%s\n' 'pack("outputs_s5_l4.tar.gz")' 'log("S5 PIPELINE DONE")'; } > "$TMP/job_p.py"
bash tools/s5_job.sh "$S" pack_r4 "$TMP/job_p.py" 30
$C download -s "$S" /content/outputs_s5_l4.tar.gz "$LOCAL/outputs_s5_l4.tar.gz" 2>&1 | quiet | tail -1
sleep 90; kill $MIRROR 2>/dev/null
ls -la "$LOCAL" | tail -4
$C stop -s "$S" 2>&1 | quiet | tail -1
echo "$(date +%H:%M:%S) L4 finished"
