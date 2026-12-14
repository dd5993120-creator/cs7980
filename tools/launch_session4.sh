#!/usr/bin/env bash
# Session 4 on a fresh Colab VM (after tools/get_gpu.sh): install, upload the bundle, define the
# steps, load Qwen3-32B and run CALL (default: print a few greedy answers per format). Keeps its
# client connected.
#   bash tools/launch_session4.sh [session] [CALL]
#   bash tools/launch_session4.sh gts "session4_full_greedy()"   (with mirror_remote.sh data/outputs/s4all)
# Then, once the peek looks right:
#   echo "session4_pilot()" | colab exec -s gts --timeout 7000     (background)
#   bash tools/mirror_remote.sh data/outputs/s4 gts                 (background)
# vLLM is pinned to 0.32.0, the version sessions 1-3 ran (an unpinned install gave 0.34.0 on
# 2026-11-18). The install goes through exec with a long timeout: `colab install` gave up
# waiting after about 4 minutes, although pip went on and finished on the VM.
cd "$(dirname "$0")/.." || exit 1
export MSYS_NO_PATHCONV=1 PYTHONIOENCODING=utf-8
C=./.venv-colab/Scripts/colab
S="${1:-gts}"
CALL="${2:-gen4_peek()}"
quiet() { grep -av "enable_update_check\|new version\|colab update"; }
# colab.exe is a Windows program: give it C:/... paths, not /tmp/...
TMP="$(cygpath -m "$(mktemp -d)")"
INSTALL="$TMP/s4_install.py"
cat > "$INSTALL" <<'EOF'
import importlib.metadata as md
import subprocess
import sys

pkgs = ["vllm==0.32.0", "nameparser==1.1.3", "Unidecode==1.3.8"]
try:
    subprocess.check_call(["uv", "pip", "install", "--system", "-q"] + pkgs)
except Exception:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q"] + pkgs)
print("installed", {p: md.version(p) for p in ("vllm", "torch", "nameparser", "Unidecode")})
EOF
echo "$(date +%H:%M:%S) install"
$C exec -s "$S" -f "$INSTALL" --timeout 1800 2>&1 | quiet | tail -3
echo "$(date +%H:%M:%S) upload"
$C upload -s "$S" colab/gts_bundle.zip /content/gts_bundle.zip 2>&1 | quiet | tail -1
SETUP="$TMP/s4_setup.py"
cat colab/remote_steps.py colab/session3.py colab/session4.py > "$SETUP"
printf '\nload3(0.88)\n%s\n' "$CALL" >> "$SETUP"
echo "$(date +%H:%M:%S) load and $CALL"
$C exec -s "$S" -f "$SETUP" --timeout 3600 2>&1 | quiet | grep -av " alive$"
echo "$(date +%H:%M:%S) setup finished"
