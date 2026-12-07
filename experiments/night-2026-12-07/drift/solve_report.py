"""Run the in-focus solve on a stack and keep its report (tiles, tracks, outcome); stop after it.

  python solve_report.py <tag> <capture dir> [KEY=VALUE ...] [--cli=<path>]

Private STREHL_CACHE_DIR per capture under the drift scratch; STREHL_PIXEL_SHIFT=remosaic;
STREHL_ALIGN_INFOCUS_REPORT=<scratch>/reports/<tag>; STREHL_ALIGN_INFOCUS_STOP=1.
Nothing is written to the capture.
"""
import os
import pathlib
import subprocess
import sys
import time

S = pathlib.Path('C:/strehl-scratch/night/drift')
cli = 'C:/strehl-wt/drift/target/release/strehl.exe'
tag, capture = sys.argv[1], sys.argv[2]
rest = []
for a in sys.argv[3:]:
    if a.startswith('--cli='):
        cli = a[6:]
    else:
        rest.append(a)
env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
cache = S / 'cache' / pathlib.Path(capture).name
cache.mkdir(parents=True, exist_ok=True)
rep = S / 'reports' / tag
rep.mkdir(parents=True, exist_ok=True)
env.update({'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_CACHE_DIR': str(cache),
            'STREHL_ALIGN_INFOCUS_REPORT': str(rep), 'STREHL_ALIGN_INFOCUS_STOP': '1',
            'RAYON_NUM_THREADS': '32', 'STREHL_PYRAMID_WORKERS': '32'})
for kv in rest:
    k, v = kv.split('=', 1)
    env[k] = v
out = S / 'out' / tag
out.mkdir(parents=True, exist_ok=True)
cmd = [cli, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff')]
t0 = time.time()
with open(rep / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
    log.write('capture: ' + capture + ' switches: ' + ' '.join(rest) + '\n')
    log.flush()
    p = subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
print(tag, 'exit', p.returncode, f'{time.time() - t0:.1f} s', flush=True)
