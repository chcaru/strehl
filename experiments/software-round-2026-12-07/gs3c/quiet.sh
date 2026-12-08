# Sourced by the gs3c lane (copied from gs3b/) instrument scripts (after night-2026-12-07/gs3/quiet.sh): run heavy
# steps only while no other lane holds the host-quiet lock. `t <cmd...>` waits for the lock to
# clear, runs the command in the background, and if another lane takes the lock meanwhile, stops
# the command at once, waits, and runs it again (the caches resume; the other steps start over).
LOCK=C:/strehl-scratch/sw/locks/host-quiet.lock
foreign() { [ -f "$LOCK" ] && ! grep -q '^gs3c' "$LOCK" 2>/dev/null; }
quiet() { while foreign; do echo "   waiting: $(cat "$LOCK" 2>/dev/null) $(date +%H:%M:%S)"; sleep 60; done; }
t() {
  while true; do
    quiet
    echo "== $(date +%H:%M:%S) $*"
    "$@" &
    local pid=$! stopped=0
    while kill -0 "$pid" 2>/dev/null; do
      if foreign; then
        echo "   lock taken by $(cat "$LOCK" 2>/dev/null) at $(date +%H:%M:%S): stopping"
        kill "$pid" 2>/dev/null; taskkill //F //T //PID "$(cat /proc/$pid/winpid 2>/dev/null)" >/dev/null 2>&1 || true
        wait "$pid" 2>/dev/null || true
        stopped=1
        break
      fi
      sleep 3
    done
    if [ "$stopped" = 0 ]; then wait "$pid"; return $?; fi
  done
}
