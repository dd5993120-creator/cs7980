#!/usr/bin/env bash
# Run one Python job file on a Colab VM as a detached process, robust to dropped CLI connections.
#   bash tools/s5_job.sh <session> <tag> <job.py> [max_minutes]
# 1. upload the job to /content/job_<tag>.py (retried)
# 2. start it with a short exec that starts the process only once (safe to resend); the process
#    runs in its own session, so a kernel restart does not stop it, and it frees the GPU when done
# 3. keep a client connected with 4-minute waiting execs, resent when one fails (after a kernel
#    restart, since a dropped client can leave its wait loop running in the kernel)
# The job logs to /content/outputs/progress.log as before; stdout and stderr go to
# /content/job_<tag>.out and the exit code to /content/job_<tag>.exit. Exits 0 when the job exits
# 0, 2 when it fails, 3 when it is still running after max_minutes or the progress log has had no
# new line for S5_STALL_MIN minutes (default 30): the job is then killed on the VM, so that the
# next job finds the GPU free, and 4 when the session is gone (an error that says so, and then no
# answer to a small exec either).
cd "$(dirname "$0")/.." || exit 1
export MSYS_NO_PATHCONV=1 PYTHONIOENCODING=utf-8
C=./.venv-colab/Scripts/colab
S="${1:?session}"; TAG="${2:?tag}"; JOB="${3:?job file}"; MAX_MIN="${4:-180}"; STALL_MIN="${S5_STALL_MIN:-30}"
quiet() { grep -av "enable_update_check\|new version\|colab update"; }
TMP="$(cygpath -m "$(mktemp -d)")"
retry() { for i in 1 2 3 4 5 6; do "$@" && return 0; echo "$(date +%H:%M:%S) retry $i: $1" >&2; sleep 20; done; return 1; }
up() { timeout 300 $C upload -s "$S" "$1" "$2" 2>&1 | quiet | grep -aq "Uploaded"; }
retry up "$(cygpath -m "$JOB")" "/content/job_$TAG.py" || { echo "$(date +%H:%M:%S) $TAG: upload failed"; exit 1; }
cat > "$TMP/start.py" <<EOF
import os, subprocess, sys
tag = "$TAG"
pidf = f"/content/job_{tag}.pid"
if not os.path.exists(pidf):
    cmd = f"{sys.executable} -u /content/job_{tag}.py > /content/job_{tag}.out 2>&1; echo \$? > /content/job_{tag}.exit"
    p = subprocess.Popen(["bash", "-c", cmd], cwd="/content", start_new_session=True)
    open(pidf, "w").write(str(p.pid))
    print("job started", p.pid)
else:
    print("job already started", open(pidf).read())
EOF
startit() { timeout 150 $C exec -s "$S" -f "$TMP/start.py" --timeout 90 2>&1 | quiet | grep -a "job .*started"; }
retry startit || { echo "$(date +%H:%M:%S) $TAG: start failed"; exit 1; }
cat > "$TMP/wait.py" <<EOF
import os, time
tag = "$TAG"
t0 = time.time()
while time.time() - t0 < 240 and not os.path.exists(f"/content/job_{tag}.exit"):
    time.sleep(10)
    print(time.strftime("%H:%M:%S"), "waiting", flush=True)
if os.path.exists(f"/content/job_{tag}.exit"):
    print("JOB EXIT", open(f"/content/job_{tag}.exit").read().strip())
    print("".join(open(f"/content/job_{tag}.out", errors="replace").readlines()[-30:]))
else:
    try:
        print("LAST", open("/content/outputs/progress.log", errors="replace").readlines()[-1].strip())
    except Exception as e:
        print("LAST (no progress log yet)", type(e).__name__)
EOF
cat > "$TMP/stop.py" <<EOF
import os, signal, subprocess, time
tag = "$TAG"
pid = int(open(f"/content/job_{tag}.pid").read())
for sig in (signal.SIGTERM, signal.SIGKILL):  # the job's whole process group (its own session)
    try:
        os.killpg(pid, sig)
    except ProcessLookupError:
        break
    time.sleep(20)
gpu = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader"], capture_output=True, text=True)
print("JOB STOPPED", tag, "GPU memory used:", gpu.stdout.strip())
EOF
stopjob() {
  for i in 1 2 3; do
    timeout 150 $C exec -s "$S" -f "$TMP/stop.py" --timeout 90 2>&1 | quiet | grep -a "JOB STOPPED" && return 0
    sleep 10
  done
  echo "$(date +%H:%M:%S) $TAG: could not stop the job"
  return 1
}
alive() {  # after a pause, does the VM answer a small exec?
  sleep 30
  echo 'print("VM ALIVE")' > "$TMP/alive.py"
  timeout 150 $C exec -s "$S" -f "$TMP/alive.py" --timeout 60 2>&1 | grep -aq "VM ALIVE"
}
start=$(date +%s)
last=""
moved=$(date +%s)
while true; do
  # a hard timeout: a CLI call hung on a dead connection left the VM without a client (2026-11-23)
  out=$(timeout 480 $C exec -s "$S" -f "$TMP/wait.py" --timeout 400 2>&1 | quiet)
  if echo "$out" | grep -aq "JOB EXIT"; then
    echo "$out" | sed -n '/JOB EXIT/,$p' | grep -av "^ *$" | tail -32
    code=$(echo "$out" | grep -a "JOB EXIT" | awk '{print $3}')
    [ "$code" = "0" ] && exit 0
    exit 2
  fi
  if echo "$out" | grep -aq "^LAST"; then
    now=$(echo "$out" | grep -a "^LAST" | tail -1)
    if [ "$now" != "$last" ]; then
      echo "$(date +%H:%M:%S) $TAG: $now"
      last="$now"
      moved=$(date +%s)
    fi
  else
    # 2026-11-25: such an error came once while the VM and its job ran on, so ask the VM again first
    if echo "$out" | grep -aqiE "appears to be lost|not found|no such session|No active session" && ! alive; then
      echo "$(date +%H:%M:%S) $TAG: the session is gone ($(echo "$out" | grep -aiE "lost|not found|no such|no active" | tail -1 | cut -c1-120))"
      exit 4
    fi
    echo "$(date +%H:%M:%S) $TAG: wait exec failed ($(echo "$out" | grep -aE "Error|error" | tail -1 | cut -c1-120)); restarting the kernel"
    timeout 120 $C restart-kernel -s "$S" 2>&1 | quiet | tail -1
    sleep 10
  fi
  if [ $(( ($(date +%s) - start) / 60 )) -ge "$MAX_MIN" ]; then
    echo "$(date +%H:%M:%S) $TAG still running after $MAX_MIN minutes: stopping it"
    stopjob
    exit 3
  fi
  if [ $(( ($(date +%s) - moved) / 60 )) -ge "$STALL_MIN" ]; then
    echo "$(date +%H:%M:%S) $TAG: no new progress line for $STALL_MIN minutes: stopping it"
    stopjob
    exit 3
  fi
done
