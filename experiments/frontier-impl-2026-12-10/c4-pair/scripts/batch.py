"""Lane c4-pair: run the render queue through render.py, waiting (background) until each may start.

    python -I batch.py <queue file>

Queue file: one job per line, `<tag> <input dir> [KEY=VALUE ...]`; `#` lines ignored; the word `@MEMSW` in a line is
replaced by MEMSW=1 only if the memory-switch test passed (render/memsw.txt reads IDENTICAL), else dropped. A job
whose render/<tag>/sha256.txt already reads exit 0 is skipped. Before each job: wait while quiet.flag exists, while
the idle probe reads idle_s under 300 or wow not 0, or while available memory is under the job's floor (33 GB for 128
RAWs or fewer, 35 GB above), polling every 60 s; render.py checks all of it again under the lock. A refusal (exit 4)
and an owner-back stop (exit 5) are waited out and retried; a watchdog stop (exit 3) is recorded and not retried; any other failure is recorded.
After G1w16-def and G1w16-msw both exist, writes render/memsw.txt (IDENTICAL or DIFFERENT, with both hashes and
memory lines). A file C:/strehl-scratch/impl/c4-pair/STOP ends the batch between jobs.
"""
import pathlib
import re
import subprocess
import sys
import time

import psutil

S = pathlib.Path(__file__).resolve().parent
SCR = pathlib.Path('C:/strehl-scratch/impl/c4-pair')
R = SCR / 'render'
EXE = 'C:/strehl-scratch/impl/integration/c16/package/strehl-cli.exe'
QUIET = pathlib.Path('C:/strehl-scratch/impl/locks/quiet.flag')
LOG = SCR / 'batch.log'


def log(msg):
    line = '%s %s' % (time.strftime('%Y-%m-%d %H:%M:%S'), msg)
    print(line, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def idle_s():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        r'C:\strehl-scratch\impl\root\idle.ps1'], capture_output=True, text=True)
    m = re.search(r'idle_s=([\d,]+)', r.stdout)
    w = re.search(r'wow=(\d+)', r.stdout)
    return (int(m.group(1).replace(',', '')) if m else 0), (int(w.group(1)) if w else 1)


def done(tag):
    p = R / tag / 'sha256.txt'
    return p.exists() and 'exit 0' in p.read_text()


def memsw_state():
    a, b = R / 'G1w16-def' / 'sha256.txt', R / 'G1w16-msw' / 'sha256.txt'
    if not (done('G1w16-def') and done('G1w16-msw')):
        return None
    la, lb = a.read_text().splitlines(), b.read_text().splitlines()
    same = la[0] == lb[0] and la[0] != 'None'
    (R / 'memsw.txt').write_text('%s\ndefault  %s | %s\nswitches %s | %s\n' % (
        'IDENTICAL' if same else 'DIFFERENT', la[0], la[3], lb[0], lb[3]))
    return same


def main(qfile):
    jobs = [ln.split() for ln in open(qfile, encoding='utf-8') if ln.strip() and not ln.startswith('#')]
    for job in jobs:
        tag, inp, words = job[0], job[1], job[2:]
        if (SCR / 'STOP').exists():
            log('STOP file: ending')
            return
        if done(tag):
            log('%s already done' % tag)
            continue
        if '@MEMSW' in words:
            st = memsw_state()
            words = [w for w in words if w != '@MEMSW'] + (['MEMSW=1'] if st else [])
            log('%s memory switches %s (test %s)' % (tag, 'on' if st else 'off', st))
        raws = len(list(pathlib.Path(inp).glob('*.straw')))
        ff = R / 'fullfloor.txt'
        floor = 33.0 if raws <= 128 else (
            (float(ff.read_text().split()[0]) if ff.exists() else 33.0) if 'MEMSW=1' in words else 35.0)
        while True:
            if (SCR / 'STOP').exists():
                log('STOP file: ending')
                return
            if (SCR / 'analysis.busy').exists():
                # this lane's own analysis holds a few GB; no render of mine starts beside it
                time.sleep(30)
                continue
            idle, wow = idle_s()
            avail = psutil.virtual_memory().available / 2 ** 30
            ok = not QUIET.exists() and idle >= 300 and not wow and avail >= floor + 0.3
            if not ok:
                log('%s waiting: quiet %s idle_s %d wow %d available %.1f GB (floor %.0f)' % (
                    tag, QUIET.exists(), idle, wow, avail, floor))
                time.sleep(60)
                continue
            log('%s start (%d RAWs) %s' % (tag, raws, ' '.join(words)))
            rc = subprocess.run([sys.executable, '-I', str(S / 'render.py'), tag, EXE, inp] + words).returncode
            log('%s rc %d' % (tag, rc))
            if rc in (4, 5):
                time.sleep(60)
                continue
            break
        if tag == 'G1w16-msw':
            log('memory-switch test: %s' % memsw_state())


if __name__ == '__main__':
    main(sys.argv[1])
