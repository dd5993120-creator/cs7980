# Sent after colab/remote_steps.py (uses log, logged). A step that does nothing but keep the
# client connected, so Colab does not reclaim the VM while the next step is prepared locally.


@logged
def hold(minutes: float = 100):
    """Wait up to `minutes`, or until /content/hold_stop appears (it is then removed)."""
    t0 = time.time()
    log(f"hold: up to {minutes} minutes")
    while time.time() - t0 < minutes * 60:
        if os.path.exists("/content/hold_stop"):
            os.remove("/content/hold_stop")
            log("hold: released")
            return
        time.sleep(15)
    log("hold: time up")


log("hold loaded")
