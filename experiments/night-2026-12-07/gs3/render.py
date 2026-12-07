# Copy of opportunities-impl-2026-12-05/analysis/render.py with this lane's scratch and worktree CLI (GS3).
"""Render a capture with the CLI under chosen switches; keep the log and, optionally, the TIFFs.

  python render.py <tag> <capture folder> [KEY=VALUE ...] [--keep] [--cli=<path>] [-- extra stack args]

Every STREHL_* variable of the caller is removed, then STREHL_PIXEL_SHIFT=remosaic and a private
STREHL_CACHE_DIR per capture (alignment maps and journals are reused between arms of one capture),
RAYON_NUM_THREADS=32, STREHL_PYRAMID_WORKERS=32 (the specular lane's harness, same settings).
Runs `strehl stack <capture> --merge pyramid --srgb --out result.tiff --linear-master master.tiff`.
Writes <scratch>/out/<tag>/{log.txt, small.npy}; the TIFFs stay only with --keep.
"""
import os
import pathlib
import subprocess
import sys
import time

import numpy as np
import tifffile

SCRATCH = pathlib.Path('C:/strehl-scratch/night/gs3')
CLI = 'C:/strehl-wt/gs3/target/release/strehl.exe'

tag, capture = sys.argv[1], sys.argv[2]
cli, rest, keep = CLI, [], False
for a in sys.argv[3:]:
    if a == '--keep':
        keep = True
    elif a.startswith('--cli='):
        cli = a[len('--cli='):]
    else:
        rest.append(a)
extra = []
if '--' in rest:
    i = rest.index('--')
    extra, rest = rest[i + 1:], rest[:i]
env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
cache = SCRATCH / 'cache' / pathlib.Path(capture).name
cache.mkdir(parents=True, exist_ok=True)
env.update({'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_CACHE_DIR': str(cache),
            'RAYON_NUM_THREADS': '32', 'STREHL_PYRAMID_WORKERS': '32'})
for kv in rest:
    k, v = kv.split('=', 1)
    env[k] = v
out = SCRATCH / 'out' / tag
out.mkdir(parents=True, exist_ok=True)
master, result = out / 'master.tiff', out / 'result.tiff'
cmd = [cli, 'stack', str(pathlib.Path(capture)), '--merge', 'pyramid', '--srgb', '--out', str(result),
       '--linear-master', str(master)] + extra
t0 = time.time()
with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
    log.write('capture: ' + capture + ' switches: ' + ' '.join(rest) + ' extra: ' + ' '.join(extra) + ' cli: ' + cli + '\n')
    log.flush()
    p = subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
print(tag, 'exit', p.returncode, f'{time.time() - t0:.1f} s', flush=True)
if p.returncode == 0 and master.exists():
    m = tifffile.memmap(str(master))
    np.save(out / 'small.npy', np.asarray(m[::6, ::6, :3]).astype(np.float32))
    del m
    if not keep:
        master.unlink()
        result.unlink(missing_ok=True)
sys.exit(p.returncode)
