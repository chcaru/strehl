# Fixes lane, item 4: render a capture with the fork worktree's CLI under chosen switches.
# The review's harness (review/render.py) with this lane's paths: every STREHL_* of the caller
# removed, then STREHL_PIXEL_SHIFT=remosaic, a private STREHL_CACHE_DIR per capture (the alignment
# sidecar lands there, never beside the capture), 32 rayon and pyramid workers.
"""python render.py <tag> <capture folder> [KEY=VALUE ...] [--args=<extra stack args, comma separated>]
       [--no-srgb] [--cli=<path>]

Runs `strehl stack <capture> --merge pyramid [--srgb] --out result.tiff --linear-master master.tiff`
(without --srgb: `--out master.tiff` only). Writes C:/strehl-scratch/sw/fixes/site-lift/out/<tag>/
{log.txt, master.tiff, result.tiff}. KEY=VALUE pairs are set after the clearing, so
STREHL_HALVES_DUMP=<dir> and the like are taken as given.
"""
import os
import pathlib
import subprocess
import sys
import time

SCRATCH = pathlib.Path('C:/strehl-scratch/sw/fixes/site-lift')
CLI = 'C:/strehl-scratch/sw/fixes/target-sl/release/strehl.exe'

tag, capture = sys.argv[1], sys.argv[2]
cli, rest, extra, srgb = CLI, [], [], True
for a in sys.argv[3:]:
    if a.startswith('--cli='):
        cli = a[len('--cli='):]
    elif a.startswith('--args='):
        extra = [x for x in a[len('--args='):].split(',') if x]
    elif a == '--no-srgb':
        srgb = False
    else:
        rest.append(a)
env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
cache = SCRATCH / 'cache' / pathlib.Path(capture).name
cache.mkdir(parents=True, exist_ok=True)
env.update({'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_CACHE_DIR': str(cache),
            'RAYON_NUM_THREADS': '32', 'STREHL_PYRAMID_WORKERS': '32'})
out = SCRATCH / 'out' / tag
out.mkdir(parents=True, exist_ok=True)
for kv in rest:
    k, v = kv.split('=', 1)
    env[k] = v
master, result = out / 'master.tiff', out / 'result.tiff'
cmd = [cli, 'stack', str(pathlib.Path(capture)), '--merge', 'pyramid']
if srgb:
    cmd += ['--srgb', '--out', str(result), '--linear-master', str(master)]
else:
    cmd += ['--out', str(master)]
cmd += extra
t0 = time.time()
with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
    log.write('capture: ' + capture + ' switches: ' + ' '.join(rest) + ' args: ' + ' '.join(extra)
              + ' cli: ' + cli + '\n')
    log.flush()
    p = subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
print(tag, 'exit', p.returncode, f'{time.time() - t0:.1f} s', flush=True)
sys.exit(p.returncode)
