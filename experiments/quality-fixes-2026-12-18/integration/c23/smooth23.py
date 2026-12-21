"""Candidate 23, Q65: Develop smoothness with Relief on, candidate 22 against candidate 23, ABBA.

    python -I smooth23.py <work dir>

Source: a scratch copy of the green-gold scarab's run (the Q53 desk copy, itself a copy of the library run) with a
Relief file at the reference strength 1.0 beside its edits, and a minimal scratch catalogue naming only that copy.
Each arm is one check-smoothness.py run (offscreen, route develop, built-in scrub, zoom and pan) on its own fresh
isolated copy. Order c22, c23, c23, c22. Run under the GPU lock by the caller.
"""
import json
import pathlib
import shutil
import subprocess
import sys

import psutil

work = pathlib.Path(sys.argv[1])
SRC = pathlib.Path(r'C:\strehl-scratch\impl\integration\c23\desk\copies\strehl-1797767951276-29528-0')
SETTINGS = pathlib.Path(r'C:\strehl-scratch\impl\qf-clidevelop\settings-copy')
MINCAT = r'C:\strehl-scratch\impl\wt\qf-c23\experiments\quality-fixes-2026-12-18\qf-restack\scripts\mincatalog.py'
TOOL = r'C:\strehl-scratch\impl\wt\qf-c23\scripts\check-smoothness.py'
EXE = {'c22': r'C:\strehl-scratch\impl\integration\c22b\package\Strehl.exe',
       'c23': r'C:\strehl-scratch\impl\integration\c23\package-new\Strehl.exe'}


def log(line):
    print(line, flush=True)
    with (work / 'smooth.log').open('a', encoding='utf-8') as f:
        f.write(line + '\n')


copies = work / 'copies'
dst = copies / SRC.name
if not dst.exists():
    dst.mkdir(parents=True)
    for p in sorted(SRC.iterdir()):
        if p.is_file():
            shutil.copy2(p, dst / p.name)
    (dst / 'result.strehl-relief.json').write_text(json.dumps({'format': 1, 'relief': 1.0}), encoding='utf-8')
    cat = work / 'cat'
    cat.mkdir()
    r = subprocess.run([sys.executable, '-I', MINCAT, str(SETTINGS / 'projects.json'), str(copies),
                        str(cat / 'c.projects.json'), SRC.name], capture_output=True, text=True)
    log('mincatalog exit %d %s %s' % (r.returncode, r.stdout.strip()[:200], r.stderr.strip()[:200]))
    if r.returncode != 0:
        raise SystemExit(2)

results = {}
for i, arm in enumerate(['c22', 'c23', 'c23', 'c22']):
    out = work / ('%d-%s' % (i + 1, arm))
    cpu = psutil.cpu_percent(interval=2.0)
    cmd = [sys.executable, '-I', TOOL, 'run', '--exe', EXE[arm], '--out', str(out), '--run', str(dst),
           '--catalog', str(work / 'cat' / 'c.projects.json'), '--route', 'develop']
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    cpu_after = psutil.cpu_percent(interval=2.0)
    log('arm %d %s exit %d host cpu before %.0f %% after %.0f %%' % (i + 1, arm, r.returncode, cpu, cpu_after))
    (out / 'tool.stdout.txt').write_text(r.stdout + '\n--- stderr\n' + r.stderr, encoding='utf-8')
    results[out.name] = r.returncode
for base, new in (('1-c22', '2-c23'), ('4-c22', '3-c23')):
    r = subprocess.run([sys.executable, '-I', TOOL, 'compare', str(work / base / 'result.json'),
                        str(work / new / 'result.json')], capture_output=True, text=True)
    log('compare %s %s exit %d\n%s%s' % (base, new, r.returncode, r.stdout, r.stderr))
