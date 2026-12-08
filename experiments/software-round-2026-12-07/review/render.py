# Review lane: render a capture with the review worktree's CLI under chosen switches.
# Adapted from experiments/night-2026-12-07/gs3/render.py (same settings: every STREHL_* of the
# caller removed, then STREHL_PIXEL_SHIFT=remosaic, a private STREHL_CACHE_DIR per capture,
# 32 rayon and pyramid workers).
"""python render.py <tag> <capture folder> [KEY=VALUE ...] [--keep] [--dump] [--cli=<path>]

Runs `strehl stack <capture> --merge pyramid --srgb --out result.tiff --linear-master master.tiff`.
Writes C:/strehl-scratch/sw/review/out/<tag>/{log.txt, master.tiff and result.tiff (with --keep)}; with --dump the
glint layer's mask and green (STREHL_GLINT_LAYER_DUMP=<out>/glint).
"""
import os
import pathlib
import subprocess
import sys
import time

SCRATCH = pathlib.Path('C:/strehl-scratch/sw/review')
CLI = 'C:/strehl-wt/review/target/release/strehl.exe'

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
print(tag, 'exit', p.returncode, f'{time.time() - t0:.1f} s', flush=True)
if not keep:
    master.unlink(missing_ok=True)
    result.unlink(missing_ok=True)
sys.exit(p.returncode)
