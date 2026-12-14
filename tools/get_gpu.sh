#!/usr/bin/env bash
# Ask Colab for a GPU that runs Qwen3-32B in bf16, retrying while none is free.
#   bash tools/get_gpu.sh [session] [max_minutes] [g4_wait_seconds]
# Alternates G4 (RTX PRO 6000, 96 GB) and an 80 GB A100 (--high-mem); exits 0 as soon as the
# session exists, 1 when max_minutes pass. A G4 request can wait many minutes on the server, so
# the CLI's request timeout (COLAB_CLI_REQUEST_TIMEOUT, default 120 s) is raised. Every attempt's
# outcome goes to data/outputs/gpu_attempts.log.
cd "$(dirname "$0")/.." || exit 1
export MSYS_NO_PATHCONV=1 PYTHONIOENCODING=utf-8
SESSION="${1:-gts}"
MAX_MIN="${2:-110}"
G4_WAIT="${3:-1500}"
C=./.venv-colab/Scripts/colab
LOG=data/outputs/gpu_attempts.log
start=$(date +%s)
have() { $C sessions 2>&1 | grep -q "\[$SESSION\]"; }
try() {  # $1 = timeout seconds, rest = colab new options
  local t=$1; shift
  local t0
  t0=$(date +%s)
  local out
  out=$(COLAB_CLI_REQUEST_TIMEOUT=$t timeout $((t + 60)) $C new -s "$SESSION" "$@" 2>&1 \
        | grep -av "enable_update_check\|new version\|colab update")
  local reason
  reason=$(echo "$out" | grep -aE "READY|Error|error:|Unavailable|Gateway|timed out|rejected|quota" \
           | grep -av "^ *│" | tr -s ' ' | tail -2 | tr '\n' ' ')
  [ -z "$reason" ] && reason="no answer before the client timeout"
  local line
  line="$(date +%H:%M:%S) $* after $(( $(date +%s) - t0 ))s: $reason"
  echo "$line"
  echo "$(date +%F) $line" >> "$LOG"
}
while [ $(( ($(date +%s) - start) / 60 )) -lt "$MAX_MIN" ]; do
  try "$G4_WAIT" --gpu G4
  have && { echo "GOT $($C sessions 2>&1 | grep "\[$SESSION\]")"; exit 0; }
  try 300 --gpu A100 --high-mem
  have && { echo "GOT $($C sessions 2>&1 | grep "\[$SESSION\]")"; exit 0; }
  sleep 60
done
echo "$(date +%H:%M:%S) NO GPU after $MAX_MIN minutes"
exit 1
