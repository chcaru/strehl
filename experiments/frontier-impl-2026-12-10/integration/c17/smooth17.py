"""Candidate 17, check F (rule 51, desktop): interaction smoothness, candidate 16's package (B) against candidate
17's (N), through scripts/check-smoothness.py (offscreen, 1680x1050, the built-in scrub, zoom and pan). A copy of
c16/smooth16.py with the arms moved on one candidate and the idle rule of this round (idle_s >= 300, wow=0).
Two cells:
  capture: --capture-fixture flight (Capture's plane strip and plane picture; the measured step's option is off,
           as it is by default, so its row is drawn and no block);
  develop: --route develop on a scratch copy of the owner's harlequin run (the harness copies the run; the
           catalog given is a scratch copy of the owner's), as candidates 15 and 16 were checked.
Order per cell B B N N B N, then N B B N; the first pair and B B in the second block are the A/A pairs.
Before each run: no quiet.flag, and the root's idle probe reads wow=0 and idle_s >= 300; otherwise the cell stops
there. Each run holds the GPU lock (c15/withlock.sh). Then one memory run per arm and cell, a psutil sampler every
100 ms over the processes whose image is that arm's Strehl.exe (peak working set, peak private bytes); these runs
are not used for timing.

  python -I smooth17.py <out> [cell ...]
"""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time

import psutil

REPO = r'C:\strehl-scratch\impl\wt\integration'
HARNESS = os.path.join(REPO, 'scripts', 'check-smoothness.py')
WITHLOCK = os.path.join(REPO, 'experiments', 'frontier-impl-2026-12-10', 'integration', 'c15', 'withlock.sh')
BASH = r'C:\Program Files\Git\bin\bash.exe'
IDLE = r'C:\strehl-scratch\impl\root\idle.ps1'
QUIET = r'C:\strehl-scratch\impl\locks\quiet.flag'
EXE = {'B': r'C:\strehl-scratch\impl\integration\c17\c16copy\Strehl.exe',
       'N': r'C:\strehl-scratch\impl\integration\c17\package\Strehl.exe'}
RUN = r'C:\Users\chris\Pictures\Strehl\strehl-1795373067952-16708-0'
ORDER = ['B', 'B', 'N', 'N', 'B', 'N', 'N', 'B', 'B', 'N']
PAIRS = [(0, 1), (0, 2), (1, 3), (4, 5), (7, 6), (7, 8), (8, 9)]


def idle():
    line = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', IDLE],
                          capture_output=True, text=True).stdout.strip()
    m = re.search(r'idle_s=([\d,]+) wow=(\d+)', line)
    ok = bool(m) and int(m.group(1).replace(',', '')) >= 300 and m.group(2) == '0'
    return line, ok


def cell_args(cell, catalog):
    if cell == 'develop':
        return ['--run', RUN, '--catalog', catalog, '--route', 'develop']
    return ['--capture-fixture', 'flight']


class Peak:
    def __init__(self, exe):
        self.exe, self.peak_wset, self.peak_private, self.pids, self.stop = exe.lower(), 0, 0, set(), False
        self.t = threading.Thread(target=self.loop, daemon=True)
        self.t.start()

    def loop(self):
        while not self.stop:
            for p in psutil.process_iter(['exe']):
                try:
                    if (p.info['exe'] or '').lower() == self.exe:
                        m = p.memory_info()
                        self.pids.add(p.pid)
                        self.peak_wset = max(self.peak_wset, m.peak_wset)
                        self.peak_private = max(self.peak_private, m.peak_pagefile)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            time.sleep(0.1)


def run_one(cell, arm, d, catalog, log):
    cmd = [BASH, WITHLOCK, f'smooth17-{os.path.basename(d)}', sys.executable, '-I', HARNESS, 'run', '--exe',
           EXE[arm], *cell_args(cell, catalog), '--size', '1680x1050', '--out', d]
    with open(log, 'w') as f:
        return subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT).returncode


def main():
    out = os.path.abspath(sys.argv[1])
    cells = sys.argv[2:] or ['capture', 'develop']
    os.makedirs(out, exist_ok=True)
    catalog = os.path.join(out, 'smooth-catalog.json')
    shutil.copyfile(os.path.join(os.environ['LOCALAPPDATA'], 'Strehl', 'projects.json'), catalog)
    summary = {}
    for cell in cells:
        done = []
        for n, arm in enumerate(ORDER):
            if os.path.exists(QUIET):
                print(cell, n, arm, 'not run: quiet.flag', flush=True)
                break
            if '0220' <= time.strftime('%H%M') < '0600':
                print(cell, n, arm, 'not run: the rig session window (from 02:20)', flush=True)
                break
            line, ok = idle()
            print(cell, n, arm, line, flush=True)
            if not ok:
                print(cell, n, arm, 'not run: machine not quiet', flush=True)
                break
            d = os.path.join(out, cell, f'{n:02d}-{arm}')
            rc = run_one(cell, arm, d, catalog, os.path.join(out, f'{cell}-run-{n:02d}-{arm}.log'))
            # The root's rule (second pass): the probe must read quiet after the run too; a run the owner may
            # have disturbed is discarded (not compared, its folder renamed) and the cell stops there.
            line2, ok2 = idle()
            print(cell, n, arm, 'exit', rc, 'after:', line2, flush=True)
            if not ok2 or os.path.exists(QUIET):
                if os.path.exists(d):
                    os.rename(d, d + '-discarded')
                print(cell, n, arm, 'discarded: not quiet after the run', flush=True)
                break
            done.append(n)
        cmps = {}
        for a, b in PAIRS:
            if a in done and b in done:
                ra = os.path.join(out, cell, f'{a:02d}-{ORDER[a]}', 'result.json')
                rb = os.path.join(out, cell, f'{b:02d}-{ORDER[b]}', 'result.json')
                p = subprocess.run([sys.executable, '-I', HARNESS, 'compare', ra, rb], capture_output=True, text=True)
                name = f'cmp-{cell}-{a:02d}-{ORDER[a]}-{b:02d}-{ORDER[b]}.txt'
                with open(os.path.join(out, name), 'w') as f:
                    f.write(p.stdout + p.stderr + f'exit {p.returncode}\n')
                cmps[name] = p.returncode
                print(name, 'exit', p.returncode, flush=True)
        mem = {}
        for arm in ('B', 'N'):
            if os.path.exists(QUIET):
                break
            line, ok = idle()
            if not ok:
                print(cell, 'memory', arm, 'not run:', line, flush=True)
                break
            d = os.path.join(out, cell, f'mem-{arm}')
            peak = Peak(EXE[arm])
            rc = run_one(cell, arm, d, catalog, os.path.join(out, f'{cell}-mem-{arm}.log'))
            peak.stop = True
            peak.t.join()
            mem[arm] = dict(exit=rc, pids=len(peak.pids), peak_wset_mb=round(peak.peak_wset / 2**20, 1),
                            peak_private_mb=round(peak.peak_private / 2**20, 1))
            print(cell, 'memory', arm, json.dumps(mem[arm]), flush=True)
        summary[cell] = dict(runs=done, compares=cmps, memory=mem)
    with open(os.path.join(out, 'summary.json'), 'w') as f:
        json.dump(summary, f, indent=1)
    print('DONE', flush=True)


if __name__ == '__main__':
    main()
