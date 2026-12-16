#!/usr/bin/env bash
# Candidate 16, checks 3, 4 and 6: the session hold's scenarios against the PACKAGED Strehl.exe (desktop,
# receiver and helper), with the c16 debug host, fixture and agent example (bins16, built from 08840c436).
# Sequential; scratch folders under c16/scen; nothing reads the owner's settings, records or library.
#   scen16.sh [step ...]   steps: r2 lane9 a2 mixed rollback shots (default all)
set -u
S=C:/strehl-scratch/impl/integration/c16
X=C:/strehl-scratch/impl/wt/integration/experiments/frontier-impl-2026-12-10
H=$X/integration/c16
PKG=$S/package/Strehl.exe
OLD=$S/../c15/package/Strehl.exe
B16=$S/bins16
B15=$S/bins15
O=$S/scen
mkdir -p /c/strehl-scratch/impl/integration/c16/scen
steps="${*:-r2 lane9 a2 mixed rollback shots}"
log() { echo "$*" | tee -a /c/strehl-scratch/impl/integration/c16/scen/progress.log; }
for s in $steps; do
  if [ -e /c/strehl-scratch/impl/locks/quiet.flag ]; then log "quiet.flag present: $s not started $(date)"; exit 3; fi
  log "== $s $(date)"
  case "$s" in
    r2) python -I -B $X/session-hold/e2e-round2.py --bin $B16 --exe $PKG --receiver-exe $PKG --out $O/r2 > $O/r2.jsonl 2> $O/r2.err
        log "   exit $?" ;;
    lane9) python -I -B $X/session-hold/e2e-session.py --bin $B16 --out $O/lane9 > $O/lane9.jsonl 2> $O/lane9.err
        log "   exit $?" ;;
    a2) python -I -B $X/reviews/session-hold/attacks2.py --bin $B16 --exe $PKG --out $O/a2 --only \
          desktop_session_end_all_windows notice_during_host_release notice_during_release_now \
          receiver_default_folder receiver_and_desktop_start_together two_receivers > $O/a2.jsonl 2> $O/a2.err
        log "   exit $?" ;;
    mixed)
        # c15 host (candidate 8's host code) with c16's fixture and agent example.
        mkdir -p $O/bins-mixed/examples
        cp $B15/strehl-capture-headless.exe $O/bins-mixed/
        cp $B16/examples/hold-fixture.exe $B16/examples/hold-desktop-agent.exe $O/bins-mixed/examples/
        python -I -B $X/session-hold/desk-session.py --bin $O/bins-mixed --exe $PKG --out $O/mixed-new-desk-old-host > $O/mixed-new-desk-old-host.jsonl 2>&1
        log "   new desktop, c15 host: exit $?"
        python -I -B $X/session-hold/e2e-round2.py --bin $O/bins-mixed --out $O/mixed-agent --only sleep_capture > $O/mixed-agent-old-host.jsonl 2>&1
        log "   new agent, c15 host, sleep during a capture: exit $?"
        python -I -B $X/session-hold/desk-session.py --bin $B16 --exe $OLD --out $O/mixed-old-desk-new-host > $O/mixed-old-desk-new-host.jsonl 2>&1
        log "   c15 desktop, new host: exit $?"
        python -I -B $X/session-hold/desk-session.py --bin $B16 --exe $PKG --out $O/mixed-new-new > $O/mixed-new-new.jsonl 2>&1
        log "   new desktop, new host: exit $?"
        python -I -B $X/reviews/session-hold/attacks.py --bin $B16 --base $B15 --out $O/rollback-host --only rollback > $O/rollback-host.jsonl 2> $O/rollback-host.err
        log "   rollback to the c15 host: exit $?" ;;
    rollback) python -I -B $H/rollback16.py --bin $B16 --new $PKG --old $OLD --out $O/rollback-desk > $O/rollback-desk.jsonl 2>&1
        log "   exit $?" ;;
    shots) bash $X/integration/c15/withlock.sh shots16 python -I -B $H/shots16.py --bin $B16 --exe $PKG --out $O/shots --pngs $S/pictures > $O/shots.jsonl 2>&1
        log "   exit $?" ;;
  esac
done
log "DONE $(date)"
