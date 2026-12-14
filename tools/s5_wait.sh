#!/usr/bin/env bash
# Wait for a job that tools/s5_job.sh started, keeping a client connected; prints its exit code.
#   bash tools/s5_wait.sh <session> <tag> [max_minutes]
# Exit status: the job's exit status, 3 when still running after max_minutes, 4 when it never started.
cd "$(dirname "$0")/.." || exit 1
export MSYS_NO_PATHCONV=1 PYTHONIOENCODING=utf-8
C=./.venv-colab/Scripts/colab
S="${1:?session}"; TAG="${2:?tag}"; MAX_MIN="${3:-120}"
quiet() { grep -av "enable_update_check\|new version\|colab update"; }
TMP="$(cygpath -m "$(mktemp -d)")"
cat > "$TMP/wait.py" <<EOF
import os, time
tag = "$TAG"
if not os.path.exists(f"/content/job_{tag}.pid"):
    print("JOB NEVER STARTED")
else:
    t0 = time.time()
    while time.time() - t0 < 240 and not os.path.exists(f"/content/job_{tag}.exit"):
        time.sleep(10)
        print(time.strftime("%H:%M:%S"), "waiting", flush=True)
    if os.path.exists(f"/content/job_{tag}.exit"):
        print("JOB EXIT", open(f"/content/job_{tag}.exit").read().strip())
    else:
        print("LAST", open("/content/outputs/progress.log", errors="replace").readlines()[-1].strip())
EOF
start=$(date +%s)
while true; do
  out=$(timeout 480 $C exec -s "$S" -f "$TMP/wait.py" --timeout 400 2>&1 | quiet)
  echo "$out" | grep -aq "JOB NEVER STARTED" && { echo "$TAG never started"; exit 4; }
  if echo "$out" | grep -aq "JOB EXIT"; then
    code=$(echo "$out" | grep -a "JOB EXIT" | awk '{print $3}')
    echo "$(date +%H:%M:%S) $TAG exit $code"
    exit "${code:-1}"
  fi
  if echo "$out" | grep -aq "^LAST"; then
    echo "$(date +%H:%M:%S) $TAG: $(echo "$out" | grep -a "^LAST" | tail -1 | cut -c1-160)"
  else
    echo "$(date +%H:%M:%S) $TAG: wait exec failed; restarting the kernel"
    timeout 120 $C restart-kernel -s "$S" 2>&1 | quiet | tail -1
    sleep 10
  fi
  [ $(( ($(date +%s) - start) / 60 )) -ge "$MAX_MIN" ] && exit 3
done
