"""Candidate 20, step 2 (rule 51): the runner, safe to leave alone. Run only after the root has said that the
quiet.flag is this lane's:

    python -I step2.py [part ...]        (default: every part, in order; done parts are skipped)

Builds: candidate 19's package CLI and a scratch copy of its desktop (`c20\\c19copy`), against candidate 20 as it
stands after step 1c, frozen in `c20\\build-1c` (CLI and desktop) so that a later rebuild cannot change what is
timed.

Before every part, and before every retry, it waits (and writes nothing to the part) until all of these hold:
the root's quiet.flag exists; the idle probe reads idle_s 300 or more and wow=0; 33 GB or more are available. It
writes a waiting line to step2.log at most every 10 minutes.

A part is done when its own record says so (`summary.json` complete for a timing part; every cell complete for a
smoothness part; both CPU-fold renders hashed for `cpu-identity`). Then `<part>\\DONE.json` is written with the
idle probe (including host load) and available memory before and after. A part that stops early (input, Wow.exe,
the flag removed, memory under 10 GB, the owner back) is incomplete for that part only (rules 54 and 55): its
folder is renamed `<part>-incomplete-<time>` with an INCOMPLETE.json beside its contents, and the part is tried
again from the start once the conditions above hold, at most three times; after that the runner goes on to the
next part. If the quiet.flag is removed, the runner stops; run it again to resume from the first part not done.

Each timing part records peak working set and peak private bytes per render and the host's load every second
(timing20.py); the smoothness parts record peak memory per run and the idle probe per cell (smooth20.py).
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

import psutil

C = pathlib.Path(r'C:\strehl-scratch\impl\integration\c20')
OUT = C / 'step2'
LOG = C / 'step2.log'
QUIET = pathlib.Path(r'C:\strehl-scratch\impl\locks\quiet.flag')
IDLE = r'C:\strehl-scratch\impl\root\idle.ps1'
FROZEN = C / 'build-1c'
PY = [sys.executable, '-I']
T = PY + [str(C / 'timing20.py')]
F = '--flag-is-mine'

PARTS = [
    ('cpu-identity', PY + [str(C / 'render20.py'), str(C / 'batch-2.txt'), F], 'renders'),
    ('gain-gpu-warm', T + ['gain-gpu', '--repeats', '3', F], 'timing'),
    ('gain-gpu-cold', T + ['gain-gpu', '--repeats', '2', '--cold', F], 'timing'),
    ('preload', T + ['preload', '--repeats', '3', F], 'timing'),
    ('coldcheck', T + ['coldcheck', '--repeats', '2', F], 'timing'),
    ('arw-cold', T + ['arw', '--repeats', '3', '--cold', F], 'timing'),
    ('arw-warm', T + ['arw', '--repeats', '3', F], 'timing'),
    ('smooth-capture', PY + [str(C / 'smooth20.py'), '{out}', F, 'capture'], 'smooth:capture'),
    ('smooth-develop', PY + [str(C / 'smooth20.py'), '{out}', F, 'develop'], 'smooth:develop'),
    ('smooth-ladder', PY + [str(C / 'smooth20.py'), '{out}', F, 'ladder'], 'smooth:ladder'),
    ('smooth-sweep', PY + [str(C / 'smooth20.py'), '{out}', F, 'sweep'], 'smooth:sweep'),
    ('gain-cpu-cold', T + ['gain-cpu', '--repeats', '2', '--cold', '--stacks', 'product', F], 'timing'),
    ('gain-cpu-warm', T + ['gain-cpu', '--repeats', '2', F], 'timing'),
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
        if idle >= 300 and wow == 0 and avail >= 33.0:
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
        if kind == 'renders':
            done = set()
            for line in (C / 'render' / 'renders.txt').read_text(encoding='utf-8').splitlines():
                stamp = line[:19]
                if stamp >= started and re.search(r'^\S+ \S+ (n11-c1[9]-cpu|n11-c20-cpu|n11-c20-1c) exit 0 master [0-9a-f]{64}', line):
                    done.add(line.split()[2])
            return done == {'n11-c19-cpu', 'n11-c20-cpu', 'n11-c20-1c'}
    except (OSError, ValueError, AttributeError):
        return False
    return False


def main():
    if not QUIET.exists():
        print('no quiet.flag: step 2 runs only under the root\'s flag, once the root has given it to this lane')
        return 3
    for exe in ('strehl-cli.exe', 'Strehl.exe'):
        if not (FROZEN / exe).exists():
            print('missing frozen build', FROZEN / exe)
            return 2
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env['C20_CLI'] = str(FROZEN / 'strehl-cli.exe')
    env['C20_N_EXE'] = str(FROZEN / 'Strehl.exe')
    names = sys.argv[1:] or [p[0] for p in PARTS]
    OUT.mkdir(parents=True, exist_ok=True)
    log('start: parts %s; C20 %s' % (' '.join(names), FROZEN))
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
            if kind == 'timing':
                argv = argv[:3] + ['--out', str(out)] + argv[3:]
            started = time.strftime('%Y-%m-%d %H:%M:%S')
            log('%s: attempt %d start; %s' % (name, attempt, before['probe']))
            with open(C / ('step2-%s.log' % name), 'a', encoding='utf-8') as f:
                rc = subprocess.run(argv, env=env, stdout=f, stderr=subprocess.STDOUT).returncode
            after_line, idle, wow, avail = probe()
            after = dict(probe=after_line, available_gb=avail, at=time.strftime('%Y-%m-%d %H:%M:%S'))
            out.mkdir(parents=True, exist_ok=True)
            meta = dict(part=name, attempt=attempt, exit=rc, before=before, after=after, started=started)
            if complete(kind, out, started) and idle >= 60 and wow == 0:
                (out / 'DONE.json').write_text(json.dumps(meta, indent=1))
                log('%s: done (exit %d); %s' % (name, rc, after_line))
                break
            meta['why'] = 'not complete by its own record, or the owner at the PC after it (rules 54, 55)'
            (out / 'INCOMPLETE.json').write_text(json.dumps(meta, indent=1))
            log('%s: attempt %d INCOMPLETE (exit %d); %s' % (name, attempt, rc, after_line))
        else:
            log('%s: three attempts incomplete; going on to the next part' % name)
    log('end')
    return 0


if __name__ == '__main__':
    sys.exit(main())
