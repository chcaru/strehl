"""Candidate 21: the night session (rule 51 and the CPU-fold identity), safe to leave alone. Run only after the root
has said that the quiet.flag is this lane's:

    python -I night21.py [part ...]        (default: every part, in order; done parts are skipped)

A copy of candidate 20's step2.py. Builds: candidate 20's package and candidate 21's final package (c21b) (CLIs by path; desktops as
copies in c21\\desk). Parts, in order:
  gpu-identity    C21_UNDER_FLAG=1 run21.py b-gpuident.txt: on the final package (c21b), 12-05 off == 3e15e96f...,
                  12-05 lift == 704a43aa..., dragonfly lift == 75458842...; if one differs the runner stops (exit 5).
  cpu-fold        C21_UNDER_FLAG=1 run21.py b-cpufold21.txt: the 12-05 green-gold scarab at lean limits, restoration
                  off, alignment pinned: c20 off == c21 off (twice) == 91beeb31..., c21 lift on the CPU fold (twice) ==
                  c21 lift on the GPU fold at the same settings; the off and lift walls on the CPU fold. If an
                  identity fails the runner stops (exit 5) before any timing.
  typical-warm    timing21.py c21-typical: night 11 product, candidate 20 against 21 (switch unset), GPU, later render
  typical-cold    the same, first render
  pinned-warm     timing21.py c21-pinned: the 12-05 scarab, candidate 21 off against lift, GPU, later render
  pinned-cold     the same, first render
  smooth-capture, smooth-develop, smooth-ladder   the desktop, candidate 20 against 21 (smooth21.py)

Before every part and every retry it waits (writing nothing to the part) until the root's quiet.flag exists, the
idle probe reads idle_s 300 or more and wow 0, and 27 GB are available; a waiting line goes to night21.log at most
every 10 minutes. A part is done when its own record says so; then <part>\\DONE.json (probes, memory). A part cut
off (input, Wow.exe, the flag removed, memory under 5 GB, the owner back) is renamed <part>-incomplete-<time> and
retried, at most three times (rules 54 and 55). If the flag is removed the runner stops; run it again to resume.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading
import time

import psutil

C = pathlib.Path(r'C:\strehl-scratch\impl\integration\c21')
SC = C / 'scripts'
OUT = C / 'night'
LOG = C / 'night21.log'
QUIET = pathlib.Path(r'C:\strehl-scratch\impl\locks\quiet.flag')
IDLE = r'C:\strehl-scratch\impl\root\idle.ps1'
PACKAGES = [pathlib.Path(r'C:\strehl-scratch\impl\integration\c20\package\strehl-cli.exe'),
            pathlib.Path(r'C:\strehl-scratch\impl\integration\c21b\package\strehl-cli.exe'), C / 'desk' / 'c20' / 'Strehl.exe',
            C / 'desk' / 'c21' / 'Strehl.exe']
PY = [sys.executable, '-I']
T = PY + [str(SC / 'timing21.py')]
F = '--flag-is-mine'

PARTS = [
    ('gpu-identity', PY + [str(SC / 'run21.py'), str(SC / 'b-gpuident.txt')], 'gpuident'),
    ('cpu-fold', PY + [str(SC / 'run21.py'), str(SC / 'b-cpufold21.txt')], 'cpufold'),
    ('typical-warm', T + ['c21-typical', '--repeats', '3', F], 'timing'),
    ('typical-cold', T + ['c21-typical', '--repeats', '2', '--cold', F], 'timing'),
    ('pinned-warm', T + ['c21-pinned', '--repeats', '3', F], 'timing'),
    ('pinned-cold', T + ['c21-pinned', '--repeats', '2', '--cold', F], 'timing'),
    ('smooth-capture', PY + [str(SC / 'smooth21.py'), '{out}', F, 'capture'], 'smooth:capture'),
    ('smooth-develop', PY + [str(SC / 'smooth21.py'), '{out}', F, 'develop'], 'smooth:develop'),
    ('smooth-ladder', PY + [str(SC / 'smooth21.py'), '{out}', F, 'ladder'], 'smooth:ladder'),
]


def log(line):
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), line))
    print(line, flush=True)


def probe():
    line = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', IDLE],
                          capture_output=True, text=True).stdout.strip()
    m = re.search(r'idle_s=([\d,]+)', line)
    w = re.search(r'wow=(\d+)', line)
    idle = int(m.group(1).replace(',', '')) if m else 0
    wow = int(w.group(1)) if w else 1
    return line, idle, wow, round(psutil.virtual_memory().available / 2 ** 30, 1)


def wait_quiet():
    """Returns the probe once every condition holds; None if the quiet.flag is gone (stop)."""
    last = 0.0
    while True:
        if not QUIET.exists():
            return None
        line, idle, wow, avail = probe()
        if idle >= 300 and wow == 0 and avail >= 27.0:
            return dict(probe=line, available_gb=avail, at=time.strftime('%Y-%m-%d %H:%M:%S'))
        if time.time() - last > 600:
            log('waiting: %s available %.1f GB' % (line, avail))
            last = time.time()
        time.sleep(60)


def complete(kind, out, started):
    try:
        if kind == 'timing':
            return bool(json.loads((out / 'summary.json').read_text()).get('complete'))
        if kind.startswith('smooth:'):
            cell = kind.split(':', 1)[1]
            s = json.loads((out / cell / 'summary.json').read_text())
            inner = s.get(cell) if isinstance(s.get(cell), dict) else s
            return s.get('complete') is not False and bool(inner.get('complete'))
        if kind == 'cpufold':
            return set(cpufold_hashes(started)) == set(CPU_TAGS)
        if kind == 'gpuident':
            return set(cpufold_hashes(started, GPU_EXPECTED)) == set(GPU_EXPECTED)
    except (OSError, ValueError, AttributeError):
        return False
    return False


class Sampler:
    """Every 2 s through a part: the lowest available memory and the page file's use. A part whose page-file
    use rose by more than 0.5 GB over its start is marked `paged` (the root's condition)."""

    def __init__(self):
        self.stop = threading.Event()
        self.low = 1e9
        self.swap0 = psutil.swap_memory().used
        self.swap_max = self.swap0
        self.t = threading.Thread(target=self.run, daemon=True)
        self.t.start()

    def run(self):
        while not self.stop.is_set():
            self.low = min(self.low, psutil.virtual_memory().available / 2 ** 30)
            self.swap_max = max(self.swap_max, psutil.swap_memory().used)
            self.stop.wait(2)

    def result(self):
        self.stop.set()
        self.t.join(5)
        rise = (self.swap_max - self.swap0) / 2 ** 30
        return dict(lowest_available_gb=round(self.low, 1), pagefile_rise_gb=round(rise, 2), paged=rise > 0.5)


CPU_TAGS = ('c21-ggs-lift-gpu-lean', 'c20-ggs-off-cpu', 'c21-ggs-off-cpu', 'c21-ggs-lift-cpu', 'c21-ggs-lift-cpu-2',
            'c21-ggs-off-cpu-2')
OFF_LEAN = '91beeb3103a076fb'
GPU_EXPECTED = {'n-ggs-off': '3e15e96f0d2c5e6d', 'n-ggs-lift': '704a43aa6ca53337', 'n-dfly-lift': '754588422a1482eb'}


def gpu_identity_holds(started):
    h = cpufold_hashes(started, GPU_EXPECTED)
    ok = all(h.get(t, '').startswith(v) for t, v in GPU_EXPECTED.items())
    log('gpu identity: %s -> %s' % ({k: v[:16] for k, v in h.items()}, 'holds' if ok else 'FAILS'))
    return ok


def cpufold_hashes(started, tags=None):
    tags = CPU_TAGS if tags is None else tags
    h = {}
    for line in (C / 'ledger.txt').read_text(encoding='utf-8').splitlines():
        m = re.search(r'^(\S+ \S+) (\S+) stack exit 0 master ([0-9a-f]{64})', line)
        if m and m.group(1) >= started and m.group(2) in tags:
            h[m.group(2)] = m.group(3)
    return h


def identity_holds(started):
    """c20 off == c21 off (twice) == the lane's lean off; c21 lift on the CPU fold (twice) == lift on the GPU fold."""
    h = cpufold_hashes(started)
    off = {h.get(t) for t in ('c20-ggs-off-cpu', 'c21-ggs-off-cpu', 'c21-ggs-off-cpu-2')}
    lift = {h.get(t) for t in ('c21-ggs-lift-gpu-lean', 'c21-ggs-lift-cpu', 'c21-ggs-lift-cpu-2')}
    ok = len(off) == 1 and None not in off and next(iter(off)).startswith(OFF_LEAN) and len(lift) == 1 and None not in lift
    log('identity: %s -> %s' % ({k: v[:16] for k, v in h.items()}, 'holds' if ok else 'FAILS'))
    return ok


def main():
    if not QUIET.exists():
        print('no quiet.flag: the night session runs only under the root\'s flag, once the root has given it to this lane')
        return 3
    for exe in PACKAGES:
        if not exe.exists():
            print('missing build', exe)
            return 2
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    names = sys.argv[1:] or [p[0] for p in PARTS]
    OUT.mkdir(parents=True, exist_ok=True)
    log('start: parts %s' % ' '.join(names))
    for name, cmd, kind in PARTS:
        if name not in names:
            continue
        out = OUT / name
        if (out / 'DONE.json').exists():
            log('%s: done before, skipped' % name)
            continue
        for attempt in range(1, 4):
            before = wait_quiet()
            if before is None:
                log('the quiet.flag is gone: stopped before %s (resume by running again)' % name)
                return 1
            if out.exists():
                out.rename(OUT / ('%s-incomplete-%s' % (name, time.strftime('%Y%m%d-%H%M%S'))))
            argv = [a.replace('{out}', str(out)) for a in cmd]
            penv = dict(env, C21_UNDER_FLAG='1') if kind in ('cpufold', 'gpuident') else env
            if kind == 'timing':
                argv = argv[:3] + ['--out', str(out)] + argv[3:]
            started = time.strftime('%Y-%m-%d %H:%M:%S')
            log('%s: attempt %d start; %s' % (name, attempt, before['probe']))
            sampler = Sampler()
            with open(C / ('night21-%s.log' % name), 'a', encoding='utf-8') as f:
                rc = subprocess.run(argv, env=penv, stdout=f, stderr=subprocess.STDOUT).returncode
            memory = sampler.result()
            after_line, idle, wow, avail = probe()
            after = dict(probe=after_line, available_gb=avail, at=time.strftime('%Y-%m-%d %H:%M:%S'))
            out.mkdir(parents=True, exist_ok=True)
            meta = dict(part=name, attempt=attempt, exit=rc, before=before, after=after, started=started, memory=memory)
            if complete(kind, out, started) and idle >= 60 and wow == 0:
                (out / 'DONE.json').write_text(json.dumps(meta, indent=1))
                log('%s: done (exit %d); %s; %s' % (name, rc, after_line, memory))
                if name == 'gpu-identity' and not gpu_identity_holds(started):
                    log('GPU IDENTITY FAILED on the final package: stopped for the root')
                    return 5
                if name == 'cpu-fold' and not identity_holds(started):
                    log('IDENTITY FAILED: stopped for the root (no timing part started)')
                    return 5
                break
            meta['why'] = 'not complete by its own record, or the owner at the PC after it (rules 54, 55)'
            (out / 'INCOMPLETE.json').write_text(json.dumps(meta, indent=1))
            log('%s: attempt %d INCOMPLETE (exit %d); %s; %s' % (name, attempt, rc, after_line, memory))
        else:
            log('%s: three attempts incomplete; going on to the next part' % name)
    log('end')
    return 0


if __name__ == '__main__':
    sys.exit(main())
