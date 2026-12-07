# Copy of night-2026-12-07/gs3/render.py with the ratio lane's scratch, the first arm's solve pinned
# per capture with STREHL_WARPMAP and the highlight report (STREHL_HIGHLIGHT_REPORT) beside the log.
"""Render a capture with the CLI under chosen switches; keep the log, the highlight report and,
optionally, the TIFFs.

  python render.py <tag> <capture folder> [KEY=VALUE ...] [--keep] [--cli=<path>] [-- extra stack args]

Every STREHL_* variable of the caller is removed, then STREHL_PIXEL_SHIFT=remosaic, a private
STREHL_CACHE_DIR per capture (and, after its first arm, STREHL_WARPMAP on that arm's solve; alignment
maps and journals are reused between arms of one capture), RAYON_NUM_THREADS=32, STREHL_PYRAMID_WORKERS=32 (the specular lane's harness, same
settings), STREHL_HIGHLIGHT_REPORT=<out>/highlight-report.jsonl.
Runs `strehl stack <capture> --merge pyramid --srgb --out result.tiff --linear-master master.tiff`.
Writes <scratch>/out/<tag>/{log.txt, highlight-report.jsonl}; the TIFFs stay only with --keep.
"""
import os
import pathlib
import subprocess
import sys
import time

SCRATCH = pathlib.Path('C:/strehl-scratch/day/ratio')
CLI = 'C:/strehl-wt/ratio/target/release/strehl.exe'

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
name = pathlib.Path(capture).name
cache = SCRATCH / 'cache' / name
cache.mkdir(parents=True, exist_ok=True)
out = SCRATCH / 'out' / tag
out.mkdir(parents=True, exist_ok=True)
report = out / 'highlight-report.jsonl'
report.unlink(missing_ok=True)
env.update({'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_CACHE_DIR': str(cache),
            'STREHL_HIGHLIGHT_REPORT': str(report),
            'RAYON_NUM_THREADS': '32', 'STREHL_PYRAMID_WORKERS': '32'})
# The first arm solves into the private cache (sidecar_path: cache_root(), never the capture);
# later arms pin that solve with STREHL_WARPMAP (validated, never cached back).
warpmap = SCRATCH / 'cache' / (name + '-warpmap.txt')
if warpmap.exists():
    env['STREHL_WARPMAP'] = str(warpmap)
for kv in rest:
    k, v = kv.split('=', 1)
    env[k] = v
master, result = out / 'master.tiff', out / 'result.tiff'
cmd = [cli, 'stack', str(pathlib.Path(capture)), '--merge', 'pyramid', '--srgb', '--out', str(result),
       '--linear-master', str(master)] + extra
t0 = time.time()
with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
    log.write('capture: ' + capture + ' switches: ' + ' '.join(rest) + ' extra: ' + ' '.join(extra) + ' cli: ' + cli + '\n')
    log.flush()
    p = subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
print(tag, 'exit', p.returncode, f'{time.time() - t0:.1f} s', flush=True)
if p.returncode == 0 and not warpmap.exists():
    solved = sorted(cache.glob('*.warpmap.txt'), key=lambda f: f.stat().st_mtime)
    if solved:
        warpmap.write_bytes(solved[-1].read_bytes())
        print('pinned', solved[-1].name, '->', warpmap, flush=True)
if p.returncode == 0 and not keep:
    master.unlink(missing_ok=True)
    result.unlink(missing_ok=True)
sys.exit(p.returncode)
