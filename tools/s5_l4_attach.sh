#!/usr/bin/env bash
# Re-attach to session 5's L4 job qwen38_int4_a on the live session gtsl (2026-11-25). At 17:54 a wait
# exec of tools/s5_job.sh returned an error that matched its "session is gone" patterns, so
# tools/s5_pipeline.sh stopped (exit 5) and killed its mirror, while the VM and the job kept running.
# This mirrors again, waits for the job (tools/s5_wait.sh), packs, downloads to data/outputs/s5_l4/
# and stops the session.
#   bash tools/s5_l4_attach.sh [max_minutes_to_wait]     (default 260: the job's own limit was 22:16)
cd "$(dirname "$0")/.." || exit 1
export MSYS_NO_PATHCONV=1 PYTHONIOENCODING=utf-8
C=./.venv-colab/Scripts/colab
S=gtsl
LOCAL=data/outputs/s5_l4
quiet() { grep -av "enable_update_check\|new version\|colab update"; }
bash tools/mirror_remote.sh "$LOCAL" "$S" "S5 PIPELINE DONE" > "$LOCAL/mirror_r5.log" 2>&1 &
MIRROR=$!
TMP="$(cygpath -m "$(mktemp -d)")"
bash tools/s5_wait.sh "$S" qwen38_int4_a "${1:-260}"
echo "$(date +%H:%M:%S) qwen38_int4_a: exit $?"
{ cat colab/remote_steps.py; printf '\n%s\n' 'pack("outputs_s5_l4.tar.gz")' 'log("S5 PIPELINE DONE")'; } > "$TMP/job_p.py"
bash tools/s5_job.sh "$S" pack_r5 "$TMP/job_p.py" 30
echo "$(date +%H:%M:%S) pack_r5 exit $?"
timeout 600 $C download -s "$S" /content/outputs_s5_l4.tar.gz "$LOCAL/outputs_s5_l4.tar.gz" 2>&1 | quiet | tail -1
sleep 90; kill $MIRROR 2>/dev/null
ls -la "$LOCAL" | tail -4
timeout 120 $C stop -s "$S" 2>&1 | quiet | tail -1
echo "$(date +%H:%M:%S) L4 attach finished"
