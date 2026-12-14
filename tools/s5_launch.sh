#!/usr/bin/env bash
# Session 5 phases on the VM prepared by tools/s5_setup.sh. Each phase is one connected exec
# (keep it under the 2-hour limit of a background command); run tools/mirror_remote.sh
# data/outputs/s5 gts "<marker>" alongside.
#   bash tools/s5_launch.sh qwen      release the hold, upload the new bundle, parts A and B
#                                     (marker "S5 QWEN DONE")
#   bash tools/s5_launch.sh probe     restart the kernel, part C (marker "S5 PROBE DONE")
#   bash tools/s5_launch.sh gemma4    restart the kernel, part D on Gemma 4 31B (marker "S5 NEW gemma4 DONE")
#   bash tools/s5_launch.sh qwen38    restart the kernel, part D on Qwen3.8-27B (marker "S5 NEW qwen38 DONE")
cd "$(dirname "$0")/.." || exit 1
export MSYS_NO_PATHCONV=1 PYTHONIOENCODING=utf-8
C=./.venv-colab/Scripts/colab
S=gts
PHASE="${1:?phase: qwen, probe, gemma4 or qwen38}"
quiet() { grep -av "enable_update_check\|new version\|colab update"; }
TMP="$(cygpath -m "$(mktemp -d)")"
F="$TMP/s5_$PHASE.py"
case "$PHASE" in
  qwen)
    echo stop > "$TMP/hold_stop"
    $C upload -s "$S" "$TMP/hold_stop" /content/hold_stop 2>&1 | quiet | tail -1
    $C upload -s "$S" colab/gts_bundle.zip /content/gts_bundle.zip 2>&1 | quiet | tail -1
    { cat colab/session5.py; printf '\nrefresh_bundle()\nsession5_qwen()\n'; } > "$F"
    ;;
  probe)
    $C restart-kernel -s "$S" 2>&1 | quiet | tail -1
    { cat colab/remote_steps.py colab/session5_probe.py; printf '\nsession5_probe()\n'; } > "$F"
    ;;
  gemma4|qwen38)
    MODEL=$([ "$PHASE" = gemma4 ] && echo google/gemma-4-31B-it || echo Qwen/Qwen3.8-27B)
    $C restart-kernel -s "$S" 2>&1 | quiet | tail -1
    {
      # delete other models' weights first, so remote_steps.py puts HF_HOME on the RAM disk
      printf 'import glob, shutil\nfor _d in glob.glob("/dev/shm/hf/hub/models--*"):\n'
      printf '    if not _d.endswith("models--%s"):\n        shutil.rmtree(_d, ignore_errors=True)\n' "${MODEL//\//--}"
      cat colab/remote_steps.py colab/session3.py colab/session4.py colab/hold.py colab/session5.py colab/session5_new.py
      printf '\nload_new("%s")\nnew_model_run("%s")\n' "$MODEL" "$PHASE"
    } > "$F"
    ;;
  *) echo "unknown phase $PHASE"; exit 1 ;;
esac
echo "$(date +%H:%M:%S) $PHASE: exec"
$C exec -s "$S" -f "$F" --timeout 7000 2>&1 | quiet | grep -av " alive$"
echo "$(date +%H:%M:%S) $PHASE: exec finished"
