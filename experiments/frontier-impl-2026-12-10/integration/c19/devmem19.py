"""Candidate 19, part 2: develop's peak private memory, noise or real (the root's last cells, item 2).

  python -I devmem19.py <out> --flag-is-mine

candidate 18's develop harness run (scripts/check-smoothness.py, the harlequin, offscreen; c18/smooth18.py
run_harness) for three arms, interleaved so drift does not line up with an arm:
  B  = c18\\package2\\Strehl.exe
  N  = c19\\package\\Strehl.exe with all three switches off
  B2 = a second copy of c18\\package2 in scratch (an A/A control), deleted by the caller afterwards
Order: B N B2 N B B2 N B N B2 B N B N B N N (B 7, N 7, B2 3). For every run: peak working set and peak private
(the process's own peaks) and private bytes sampled every 0.1 s through the run (to see where two runs part),
host load before and after; the quiet rule before and after each run; the idle probe before and after the cell.
"""
import importlib.util
import json
import os
import re
import shutil
import sys
import threading
import time

import psutil

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('s19', os.path.join(HERE, 'smooth19.py'))
s19 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s19)
s18 = s19.s18
B2 = r'C:\strehl-scratch\impl\integration\c19\b2-package2\Strehl.exe'
ARMS = {'B': (s19.EXE['B'], {}), 'N': (s19.EXE['N'], {k: 'off' for k in s19.SWITCHES}), 'B2': (B2, {})}
ORDER = ['B', 'N', 'B2', 'N', 'B', 'B2', 'N', 'B', 'N', 'B2', 'B', 'N', 'B', 'N', 'B', 'N', 'N']


class Sampler:
    """The exe's process: private bytes every 0.1 s (t from the first sight), and its own peaks at the end."""

    def __init__(self, exe):
        self.exe, self.samples, self.peak, self.stop, self.t0 = exe.lower(), [], {}, False, None
        self.t = threading.Thread(target=self.loop, daemon=True)
        self.t.start()

    def loop(self):
        proc = None
        while not self.stop:
            if proc is None:
                for p in psutil.process_iter(['exe']):
                    if (p.info['exe'] or '').lower() == self.exe:
                        proc, self.t0 = p, time.time()
                        break
            if proc is not None:
                try:
                    m = proc.memory_info()
                    self.samples.append((round(time.time() - self.t0, 2), round(m.private / 2**20, 1),
                                         round(m.wset / 2**20, 1)))
                    self.peak = dict(peak_wset_mb=round(m.peak_wset / 2**20, 1),
                                     peak_private_mb=round(m.peak_pagefile / 2**20, 1))
                except psutil.NoSuchProcess:
                    proc = None
            time.sleep(0.1)

    def result(self):
        self.stop = True
        self.t.join()
        return self.peak, self.samples


def owner_back(line):
    m = re.search(r'idle_s=([\d,]+) wow=(\d+)', line)
    return not m or int(m.group(1).replace(',', '')) < 60 or m.group(2) != '0'


def main():
    out = os.path.abspath(sys.argv[1])
    s19.FLAG_IS_MINE = '--flag-is-mine' in sys.argv
    os.makedirs(out, exist_ok=True)
    catalog = os.path.join(out, 'smooth-catalog.json')
    shutil.copyfile(os.path.join(os.environ['LOCALAPPDATA'], 'Strehl', 'projects.json'), catalog)
    summary = {'cell': 'devmem', 'order': ORDER, 'runs': {}, 'complete': False}
    before = s18.idle()[0]
    for n, arm in enumerate(ORDER):
        why = s19.quiet_now()
        if why:
            summary['stopped'] = f'run {n} not started: {why}'
            break
        exe, extra = ARMS[arm]
        for k in list(os.environ):
            if k.upper().startswith('STREHL_'):
                del os.environ[k]
        os.environ.update(extra)
        s18.EXE = {'X': exe}
        d = os.path.join(out, 'devmem', f'{n:02d}-{arm}')
        load_before = s18.idle()[0]
        sampler = Sampler(exe)
        rc, _ = s18.run_harness('develop', 'X', d, catalog, os.path.join(out, f'devmem-{n:02d}-{arm}.log'))
        peak, samples = sampler.result()
        res = dict(arm=arm, exit=rc, **peak, host_load={'before': load_before, 'after': s18.idle()[0]})
        why = s19.quiet_now()
        print(n, arm, json.dumps(res), flush=True)
        if why:
            if os.path.exists(d):
                os.rename(d, d + '-discarded')
            summary['stopped'] = f'run {n} discarded: {why}'
            break
        os.makedirs(d, exist_ok=True)
        s19.write(os.path.join(d, 'memory-samples.json'), {'columns': ['s', 'private_mb', 'wset_mb'],
                                                           'samples': samples})
        summary['runs'][f'{n:02d}-{arm}'] = res
        s19.write(os.path.join(out, 'devmem-summary.json'), summary)
    for k in list(os.environ):
        if k.upper().startswith('STREHL_'):
            del os.environ[k]
    summary['complete'] = len(summary['runs']) == len(ORDER)
    after = s18.idle()[0]
    summary['idle_probe'] = {'before': before, 'after': after, 'owner_back': owner_back(after)}
    if summary['idle_probe']['owner_back']:
        summary['complete'] = False
        summary['incomplete'] = f'the owner came to the PC during the cell: {after}'
    s19.write(os.path.join(out, 'devmem-summary.json'), summary)
    print('probe', json.dumps(summary['idle_probe']), 'complete', summary['complete'], flush=True)
    return 0 if summary['complete'] else 1


if __name__ == '__main__':
    sys.exit(main())
