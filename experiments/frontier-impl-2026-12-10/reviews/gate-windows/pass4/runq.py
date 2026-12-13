"""Review of gate-windows' caches: run renders one after another, each through render.py (GPU queue, below-normal
priority, master hashed then deleted), waiting before each while C:/strehl-scratch/impl/locks/quiet.flag exists or
Wow.exe runs. Each line of the plan file: tag | capture | cache dir (or 'fresh') | KEY=VALUE ... ; '#' comments;
'!cmd ...' runs a shell command (cache surgery) at that point.

  python runq.py <plan.txt> <exe> <log>
"""
import os
import pathlib
import shutil
import subprocess
import sys
import time

QUIET = pathlib.Path('C:/strehl-scratch/impl/locks/quiet.flag')
SCR = pathlib.Path('C:/strehl-scratch/impl/review-gate6')


def wait_quiet():
    while True:
        wow = 'wow.exe' in subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
        if not QUIET.exists() and not wow:
            return
        time.sleep(30)


plan, exe, logp = sys.argv[1], sys.argv[2], sys.argv[3]
env = dict(os.environ, GW_DROP_MASTER='1')
with open(logp, 'a', encoding='utf-8') as log:
    for line in open(plan, encoding='utf-8'):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('!'):
            r = subprocess.run(line[1:], shell=True, capture_output=True, text=True)
            log.write('CMD %s -> %d %s\n' % (line[1:], r.returncode, (r.stdout + r.stderr).strip()[:200]))
            log.flush()
            continue
        parts = [p.strip() for p in line.split('|')]
        tag, cap, cache = parts[0], parts[1], parts[2]
        kv = parts[3].split() if len(parts) > 3 and parts[3] else []
        if cache != 'fresh':
            kv.append('STREHL_CACHE_DIR=' + str(SCR / 'caches' / cache))
            (SCR / 'caches' / cache).mkdir(parents=True, exist_ok=True)
        wait_quiet()
        t0 = time.time()
        r = subprocess.run([sys.executable, str(SCR / 'render.py'), tag, exe, cap] + kv, env=env, capture_output=True, text=True)
        out = (r.stdout + r.stderr).strip().splitlines()
        log.write('%s | cache %s | %s | %.0f s | %s\n' % (tag, cache, ' '.join(kv[:-1] if cache != 'fresh' else kv), time.time() - t0, out[-1] if out else ''))
        log.flush()
        oc = SCR / 'out' / tag / 'cache'
        if oc.exists():
            shutil.rmtree(oc, ignore_errors=True)
