# gs3c lane (copied from gs3b/): render a capture with the lane's CLI under chosen switches.
# Adapted from review/render.py (same settings: every STREHL_* of the caller removed, then
# STREHL_PIXEL_SHIFT=remosaic, a private STREHL_CACHE_DIR per capture, 32 rayon and pyramid
# workers). Captures read only; outputs and caches in C:/strehl-scratch/sw/gs3c.
"""python render.py <tag> <capture folder> [KEY=VALUE ...] [--keep] [--dump] [--cli=<path>]

Runs `strehl stack <capture> --merge pyramid --srgb --out result.tiff --linear-master master.tiff`.
Writes C:/strehl-scratch/sw/gs3c/out/<tag>/{log.txt, master.tiff and result.tiff (with --keep)};
with --dump the glint layer's mask, green and core (STREHL_GLINT_LAYER_DUMP=<out>/glint).
Prints the master's SHA-256 before deleting it.
"""
import hashlib
import os
import pathlib
import subprocess
import sys
import time

import psutil

# BelowNormal while the owner plays (root rule, owner-gaming.txt); the CLI inherits the class.
psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)

SCRATCH = pathlib.Path('C:/strehl-scratch/sw/gs3c')
CLI = 'C:/strehl-scratch/sw/gs3c/bin/strehl-gs3c.exe'

tag, capture = sys.argv[1], sys.argv[2]
cli, rest, keep, dump = CLI, [], False, False
for a in sys.argv[3:]:
    if a == '--keep':
        keep = True
    elif a == '--dump':
        dump = True
    elif a.startswith('--cli='):
        cli = a[len('--cli='):]
    else:
        rest.append(a)
env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
cache = SCRATCH / 'cache' / pathlib.Path(capture).name
cache.mkdir(parents=True, exist_ok=True)
env.update({'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_CACHE_DIR': str(cache),
            'RAYON_NUM_THREADS': '32', 'STREHL_PYRAMID_WORKERS': '32'})
out = SCRATCH / 'out' / tag
out.mkdir(parents=True, exist_ok=True)
if dump:
    env['STREHL_GLINT_LAYER_DUMP'] = str(out / 'glint')
for kv in rest:
    k, v = kv.split('=', 1)
    env[k] = v
master, result = out / 'master.tiff', out / 'result.tiff'
cmd = [cli, 'stack', str(pathlib.Path(capture)), '--merge', 'pyramid', '--srgb', '--out', str(result),
       '--linear-master', str(master)]
t0 = time.time()
with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
    log.write('capture: ' + capture + ' switches: ' + ' '.join(rest) + ' cli: ' + cli + '\n')
    log.flush()
    p = subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
digest = hashlib.sha256(master.read_bytes()).hexdigest() if master.exists() else None
print(tag, 'exit', p.returncode, f'{time.time() - t0:.1f} s', 'master', digest, flush=True)
(out / 'sha256.txt').write_text(f'{digest}\n')
if not keep:
    master.unlink(missing_ok=True)
    result.unlink(missing_ok=True)
sys.exit(p.returncode)
