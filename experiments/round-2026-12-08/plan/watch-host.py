"""Sample the host every 2 s during a timing campaign and log foreign work.

  python watch-host.py <log> <stop-file>

Writes one line per sample that finds a foreign process: cargo, rustc, link, any strehl
executable not under C:/strehl-scratch/sw/plan/bin (the capture receiver excepted), Wow.exe, or
another python using at least 10 % of a CPU. Stops when <stop-file> exists. prof.py checks the
host only before and after a run, so a build that starts and ends inside one run escapes it;
this log is cross-checked against every run's span (2026-12-07: a23's 70 s build at 20:23).
"""
import os
import sys
import time

import psutil

log, stop = sys.argv[1], sys.argv[2]
MINE = 'c:/strehl-scratch/sw/plan/bin/'
me = os.getpid()
procs = {}
with open(log, 'a', encoding='utf-8') as f:
    while not os.path.exists(stop):
        bad = []
        for p in psutil.process_iter(['pid', 'name', 'exe', 'cmdline']):
            try:
                n = (p.info['name'] or '').lower()
                exe = (p.info['exe'] or '').replace('\\', '/').lower()
                cmd = ' '.join(p.info['cmdline'] or [])
                if n.startswith(('cargo', 'rustc', 'link.exe', 'lld')) or n == 'wow.exe':
                    bad.append('%s %d' % (n, p.pid))
                elif n.startswith('strehl') and not exe.startswith(MINE) and '--capture-receiver' not in cmd:
                    bad.append('%s %d %s' % (n, p.pid, exe[:60]))
                elif n.startswith('python') and p.pid != me:
                    if p.pid not in procs:
                        procs[p.pid] = p
                        p.cpu_percent(None)
                    elif p.cpu_percent(None) >= 10 and 'prof.py' not in cmd and 'trace.py' not in cmd:
                        bad.append('%s %d %s' % (n, p.pid, cmd[-60:]))
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        if bad:
            f.write('%.1f %s %s\n' % (time.time(), time.strftime('%H:%M:%S'), '; '.join(bad)))
            f.flush()
        time.sleep(2)
