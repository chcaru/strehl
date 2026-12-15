"""Candidate 11: night 5's A1 and S-on, each arm of STREHL_FOLLOW_SMEAR (unset, off, on): the checker replayed into a
fresh private cache (GPU lock), then a render with a copy of that cache (render-gear11.py, GPU lock, 35 GB free first).

usage: python -I c11-night5.py EXE
Writes C:/strehl-scratch/impl/integration/c11chk/n5/<tag>/ (checker stdout) and the render outputs under
c11chk/out/; prints one line per arm: master, the checker's moved line, the render's moved line.
"""
import os
import pathlib
import shutil
import subprocess
import sys
import time

S = pathlib.Path('C:/strehl-scratch/impl/integration')
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
CAPS = {'a1': 'C:/strehl-scratch/impl/rig/caps/night5/stack-1797245186087-52011',
        'son': 'C:/strehl-scratch/impl/rig/caps/night5/stack-1797247975739-52011'}
ARMS = {'unset': None, 'off': 'off', 'on': 'on'}


def free_gb():
    out = subprocess.run(['powershell', '-NoProfile', '-Command',
                          '[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB)'],
                         capture_output=True, text=True).stdout
    return int(out.strip())


def wait_ready():
    while QUIET.exists():
        time.sleep(30)
    while free_gb() < 35:
        time.sleep(20)


def take_lock(tag):
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-integrate.txt')
    ticket.write_text('integrate %s\n' % tag)
    while True:
        now = time.time()
        older = any(t.name < ticket.name and now - t.stat().st_mtime < 1200 for t in QUEUE.iterdir() if t != ticket)
        if not older and not QUIET.exists():
            try:
                LOCK.mkdir()
                break
            except FileExistsError:
                pass
        time.sleep(30)
    (LOCK / 'owner.txt').write_text('integrate %s\n' % tag)
    ticket.unlink(missing_ok=True)


def drop_lock():
    (LOCK / 'owner.txt').unlink(missing_ok=True)
    LOCK.rmdir()


def main():
    exe = sys.argv[1]
    for name, cap in CAPS.items():
        for arm, value in ARMS.items():
            tag = 'c11-%s-%s' % (name, arm)
            d = S / 'c11chk' / 'n5' / tag
            if d.exists():
                shutil.rmtree(d)
            cache = d / 'cache'
            cache.mkdir(parents=True)
            env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
            env['STREHL_CACHE_DIR'] = str(cache)
            if value:
                env['STREHL_FOLLOW_SMEAR'] = value
            wait_ready()
            take_lock(tag + '-follow')
            try:
                p = subprocess.run([exe, 'follow', cap, '--interval-ms', '50'], env=env, capture_output=True,
                                   text=True, creationflags=0x00004000)
            finally:
                drop_lock()
            (d / 'stdout.txt').write_text(p.stdout + p.stderr, encoding='utf-8')
            chk = [l for l in p.stdout.splitlines() if l.startswith('moved')]
            wait_ready()
            arms = ['CACHE_FROM=%s' % cache] + (['STREHL_FOLLOW_SMEAR=%s' % value] if value else [])
            r = subprocess.run([sys.executable, '-I', str(S / 'render-gear11.py'), tag, exe, cap, *arms],
                               capture_output=True, text=True)
            log = (S / 'c11chk' / 'out' / tag / 'log.txt').read_text(encoding='utf-8', errors='replace')
            rmoved = [l for l in log.splitlines() if l.startswith('moved')]
            fold = [l for l in log.splitlines() if l.startswith('gpu fold')][:1]
            shutil.rmtree(cache)
            print('%s follow exit %d | checker: %s | %s | render: %s | %s' % (
                tag, p.returncode, chk[-1] if chk else '-', r.stdout.strip(), rmoved or '-', fold), flush=True)


if __name__ == '__main__':
    main()
