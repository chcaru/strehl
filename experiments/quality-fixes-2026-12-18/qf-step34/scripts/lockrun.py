"""qf-step34: run one heavy program (a whole-master analysis) under the render lock, as the root's rule of
2026-12-20 11:00 ("HEAVY WORK TAKES THE LOCK") requires: a queue ticket, the oldest ticket's turn, gpu.lock held
while it runs, idle_s >= 300 and wow = 0 and <need GB> available at the start; stopped (its own process, by pid)
under 10 GB available or at 14 minutes, so the lock goes back within 15 minutes.

    python -I lockrun.py <tag> <need GB> <log file> -- <program> [args ...]
"""
import pathlib
import re
import subprocess
import sys
import time

import psutil

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
LIMIT_S = 14 * 60

tag, need, logf = sys.argv[1], float(sys.argv[2]), sys.argv[3]
cmd = sys.argv[sys.argv.index('--') + 1:]


def idle():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        r'C:\strehl-scratch\impl\root\idle.ps1'], capture_output=True, text=True)
    m = re.search(r'idle_s=([\d,]+)', r.stdout)
    w = re.search(r'wow=(\d+)', r.stdout)
    return (int(m.group(1).replace(',', '')) if m else 0), (int(w.group(1)) if w else 1)


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


QUEUE.mkdir(parents=True, exist_ok=True)
ticket = QUEUE / ('%s-qf-step34.txt' % time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
ticket.write_text('qf-step34 %s\n' % tag)
mine = False
try:
    while True:
        names = sorted(t.name for t in QUEUE.iterdir())
        if names and names[0] == ticket.name and not QUIET.exists() and not LOCK.exists():
            try:
                LOCK.mkdir()
                mine = True
                break
            except FileExistsError:
                pass
        time.sleep(15)
    (LOCK / 'owner.txt').write_text('qf-step34 %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    while True:
        i, w = idle()
        if i >= 300 and w == 0 and free_gb() >= need and not QUIET.exists():
            break
        time.sleep(20)
    t0 = time.time()
    with open(logf, 'w', encoding='utf-8', errors='replace') as log:
        log.write('lockrun %s start %s available %.1f GB: %s\n' % (tag, time.strftime('%H:%M:%S'), free_gb(), ' '.join(cmd)))
        log.flush()
        p = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)
        lowest, why = 1e9, ''
        while p.poll() is None:
            fg = free_gb()
            lowest = min(lowest, fg)
            if fg < 10 or time.time() - t0 > LIMIT_S:
                why = 'available %.1f GB' % fg if fg < 10 else 'over %d s' % LIMIT_S
                p.kill()
                break
            time.sleep(1)
        p.wait()
        log.write('\nlockrun %s exit %d stopped %r lowest available %.1f GB wall %.0f s\n' % (
            tag, p.returncode, why, lowest, time.time() - t0))
    print('%s exit %d stopped %r' % (tag, p.returncode, why))
finally:
    if mine:
        (LOCK / 'owner.txt').unlink(missing_ok=True)
        try:
            LOCK.rmdir()
        except OSError:
            pass
    ticket.unlink(missing_ok=True)
