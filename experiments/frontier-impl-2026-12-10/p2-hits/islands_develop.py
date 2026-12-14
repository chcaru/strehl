"""Lane p2-hits: the desktop's default export of an arm's master with STREHL_GROUND_ISLANDS off and on.

    python -I islands_develop.py <exe> <arm> [<arm> ...]

<exe>: this branch's release `ground-key-review` (strehl-edit example). For each arm, runs it twice on
render/<arm>/master.tiff, with STREHL_GROUND_ISLANDS unset and with `clear` (every other STREHL_* variable
removed), into render/<arm>/islands-off/ and render/<arm>/islands-on/ (key-on.tiff, key-off.tiff, log.txt), and
prints the SHA-256 of each export and how many pixels of key-on differ. Waits while quiet.flag exists. CPU only.
"""
import hashlib
import os
import pathlib
import subprocess
import sys
import time

import numpy as np
import tifffile

QUIET = pathlib.Path('C:/strehl-scratch/impl/locks/quiet.flag')
ROOT = pathlib.Path('C:/strehl-scratch/impl/p2-hits/render')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


exe = sys.argv[1]
base_env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
for arm in sys.argv[2:]:
    while QUIET.exists():
        time.sleep(60)
    res = {}
    for name, extra in (('islands-off', {}), ('islands-on', {'STREHL_GROUND_ISLANDS': 'clear'})):
        out = ROOT / arm / name
        out.mkdir(parents=True, exist_ok=True)
        with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
            rc = subprocess.run([exe, str(ROOT / arm / 'master.tiff'), str(out)], env=dict(base_env, **extra),
                                stdout=log, stderr=subprocess.STDOUT).returncode
        res[name] = {f: sha(out / f) for f in ('key-on.tiff', 'key-off.tiff')}
        print(arm, name, 'exit', rc, ' '.join('%s %s' % (f, h[:16]) for f, h in res[name].items()), flush=True)
    a = tifffile.imread(str(ROOT / arm / 'islands-off' / 'key-on.tiff'))
    b = tifffile.imread(str(ROOT / arm / 'islands-on' / 'key-on.tiff'))
    d = np.any(a != b, axis=2)
    print('%s: key-off equal %s; key-on pixels changed %d' % (
        arm, res['islands-off']['key-off.tiff'] == res['islands-on']['key-off.tiff'], int(d.sum())), flush=True)
