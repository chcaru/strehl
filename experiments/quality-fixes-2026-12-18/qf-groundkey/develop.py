"""Develops a master with the program, one at a time, watched: stopped over 4 GB. Everything it needs is in a folder of this lane.

    python develop.py SUBJECT ARM [MASTER]     writes G:/strehl-work/qf-groundkey/dev/SUBJECT-ARM.tiff
ARM  off   the recipe without any ground key
     on    the same recipe with the key as Develop seeds it on opening (--seed-ground-key)
     dark  the recipe with the backdrop that its owner had saved in it (the dragonfly alone has one)
     any other name: MASTER is a master of this lane whose light was already multiplied by a share of ground; developed without a key
"""
import json
import os
import pathlib
import subprocess
import sys
import time

import psutil

W = pathlib.Path('G:/strehl-work/qf-groundkey')
G = pathlib.Path('G:/strehl-work')
M = G / 'qf-c27/masters'
EXE = G / 'tb3-recipe/bin/strehl-merged.exe'
MASTER = {
    'dragonfly': M / 'dragonfly/unset/master.tiff',
    'crossed': M / 'cyphogastra-crossed/ring-floor-hits/master.tiff',
    'night': M / 'cyphogastra-night/ring-floor-hits/master.tiff',
    'sternocera': M / 'black-jewel-beetle/ring-floor-hits/master.tiff',
    'scarab': M / 'green-scarab/ring-floor-hits/master.tiff',
    'lanternfly': G / 'tb4-trial-lanternfly/src/master.tiff',
}
RECIPE = {
    'dragonfly': G / 'tb4-trial-dragonfly/owner-recipe.json',
    'crossed': G / 'agent-develop-cyphogastra/bar/x-lower.json',
    'night': G / 'agent-develop-cyphogastra/bar/seen.json',
    'sternocera': G / 'agent-develop-sternocera/rec-b1.json',
    'scarab': G / 'agent-develop-scarab/out/bar-careful3.json',
    'lanternfly': G / 'tb4-trial-lanternfly/src/owner.json',
}


def develop(s, arm, master=None):
    out = W / 'dev' / ('%s-%s.tiff' % (s, arm))
    if out.exists():
        out.unlink()
    r = json.loads(RECIPE[s].read_text('utf-8'))
    if arm != 'dark':
        r.pop('backdrop', None)
    p = W / 'rec' / ('%s-%s.json' % (s, arm))
    p.write_text(json.dumps(r))
    c = [str(EXE), 'develop', str(master or MASTER[s]), '--recipe', str(p), '--without-side-files', '--out', str(out)]
    if arm == 'on':
        c.append('--seed-ground-key')
    own = str(W / 'own')
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env.update(LOCALAPPDATA=own, APPDATA=own, TEMP=own, TMP=own, STREHL_CACHE_DIR=own + '/cache', RAYON_NUM_THREADS='8')
    q = subprocess.Popen(c, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, creationflags=0x4000)
    h, peak = psutil.Process(q.pid), 0
    while q.poll() is None:
        try:
            peak = max(peak, h.memory_info().private)
        except psutil.Error:
            pass
        if peak > 4 * 2 ** 30:
            q.kill()
            print('stopped: over 4 GB')
        time.sleep(.1)
    text = q.stdout.read()
    line = [t for t in text.splitlines() if t.startswith('ground key')]
    print(s, arm, 'exit', q.returncode, 'peak %.2f GB' % (peak / 2 ** 30), line[0] if line else '', '' if q.returncode == 0 else text[-600:], flush=True)
    if q.returncode:
        raise SystemExit(1)
    return out


if __name__ == '__main__':
    for d in ('dev', 'rec', 'own', 'prep', 'look'):
        (W / d).mkdir(parents=True, exist_ok=True)
    if len(sys.argv) == 4:
        develop(sys.argv[1], sys.argv[2], sys.argv[3])
    else:
        for s in sys.argv[1].split(','):
            for a in sys.argv[2].split(','):
                develop(s, a)
