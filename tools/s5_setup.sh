#!/usr/bin/env bash
# Session 5 on a fresh Colab VM (after tools/get_gpu.sh): install, upload the bundle, define the
# steps of sessions 1-4, load Qwen3-32B, then hold the VM with a connected client until the
# deadline (epoch seconds, $2) or until /content/hold_stop appears. The hold keeps the runtime
# alive while the next step is prepared locally; release it with
#   echo stop > hold_stop && colab upload -s gts hold_stop /content/hold_stop
#   bash tools/s5_setup.sh [session] [deadline_epoch]
cd "$(dirname "$0")/.." || exit 1
export MSYS_NO_PATHCONV=1 PYTHONIOENCODING=utf-8
C=./.venv-colab/Scripts/colab
S="${1:-gts}"
DEADLINE="${2:-$(( $(date +%s) + 100 * 60 ))}"
quiet() { grep -av "enable_update_check\|new version\|colab update"; }
TMP="$(cygpath -m "$(mktemp -d)")"
INSTALL="$TMP/s5_install.py"
cat > "$INSTALL" <<'EOF'
import importlib.metadata as md
import subprocess
import sys

pkgs = ["vllm==0.32.0", "nameparser==1.1.3", "Unidecode==1.3.8"]
try:
    subprocess.check_call(["uv", "pip", "install", "--system", "-q"] + pkgs)
except Exception:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q"] + pkgs)
print("installed", {p: md.version(p) for p in ("vllm", "torch", "transformers", "nameparser", "Unidecode")})
EOF
echo "$(date +%H:%M:%S) install"
$C exec -s "$S" -f "$INSTALL" --timeout 1800 2>&1 | quiet | tail -3
echo "$(date +%H:%M:%S) upload"
$C upload -s "$S" colab/gts_bundle.zip /content/gts_bundle.zip 2>&1 | quiet | tail -1
SETUP="$TMP/s5_setup.py"
cat colab/remote_steps.py colab/session3.py colab/session4.py colab/hold.py > "$SETUP"
MIN=$(( (DEADLINE - $(date +%s)) / 60 - 25 ))
[ "$MIN" -lt 1 ] && MIN=1
printf '\nload3(0.88)\nhold(%s)\n' "$MIN" >> "$SETUP"
echo "$(date +%H:%M:%S) load, then hold up to $MIN minutes"
$C exec -s "$S" -f "$SETUP" --timeout $(( MIN * 60 + 1500 )) 2>&1 | quiet | grep -av " alive$"
echo "$(date +%H:%M:%S) setup finished"
