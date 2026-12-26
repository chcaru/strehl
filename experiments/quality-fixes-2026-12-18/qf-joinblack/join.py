"""One plane of a real stack joined at a place, under the PC's lock:
    python -B join.py <program> <scarab|beetle|dragonfly> <out> <planes> <x,y> <size> [NAME=VALUE ...]
x, y: the middle, in the upright picture; `strip` in its place and 0 to 3 for the size: a quarter of the whole plane. The stack's folder is read from the file of paths and is never printed. Two decode threads; stopped at 8 GB of commit."""
import json
import os
import pathlib
import re
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[3] / 'scripts'))
from bench import render                                                         # noqa: E402

program, which, out, planes, at, size, *more = sys.argv[1:]
KEPT = pathlib.Path('G:/strehl-work/tb3-window')
LABEL = {'scarab': 'green-scarab', 'beetle': 'beetle', 'dragonfly': 'dragonfly'}
WINDOW = {'scarab': 'store/545d2b8bb83cb411c08b82e2', 'beetle': 'store/8c668671a707c005ae423d1c', 'dragonfly': '../qf-pitfit/judge/store/dragonfly'}
LOG = {'scarab': 'store/last-fill.log', 'beetle': 'log/m1-keep.log'}                      # the dragonfly's is not kept: its colours are laid by the lens profile alone
stack = json.loads((KEPT / 'stacks.json').read_text('utf-8'))[LABEL[which]][0]
out = pathlib.Path('G:/strehl-work/qf-joinblack/out') / out
if at == 'strip':
    place = '%d,0,1584,9504,1' % (1584 * int(size))
else:
    x, y = map(int, at.split(','))
    n = int(size)
    place = '%d,%d,%d,%d,1' % (x - n // 2, y - n // 2, n, n)
switches = json.loads((KEPT / WINDOW[which] / 'window.json').read_text('utf-8'))['switches']
quiet = ('CACHE_DIR', 'WARPMAP', 'READ_AHEAD', 'WORKERS')
env = dict(os.environ) | {k: v for k, v in switches.items() if not any(q in k for q in quiet)}
env |= {'STREHL_CACHE_DIR': 'G:/strehl-work/qf-joinblack/cache-%s' % which, 'STREHL_HIGHLIGHT_REPORT': str(out) + '-short.jsonl', 'STREHL_DECODE_THREADS': '2'} | dict(m.split('=', 1) for m in more)
command = [program, 'shots', stack, '--at', place, '--map', str(KEPT / WINDOW[which] / 'map.txt'), '--planes', planes, '--joined', '--out', str(out)] + (['--members', '--shorter'] if at != 'strip' else []) + (['--colour-from', str(KEPT / LOG[which])] if which in LOG else [])
name = 'join-' + out.name
said = render.home() / 'log' / (name + '.log')
from rejoin import LIMIT, peak                                                    # noqa: E402
most = real = 0
with render.held(name, 14), open(said, 'w') as log:
    run = subprocess.Popen(command, env=render.clean() | env, stdout=log, stderr=log, creationflags=0x4000)
    while run.poll() is None:
        most, real = max(most, peak(run)[0]), max(real, peak(run)[1])
        if most > LIMIT:
            run.kill()                                                            # this program only
            run.wait()
            sys.exit('STOPPED: it passed %g GB of commit (%.2f)' % (LIMIT, most))
        time.sleep(.1)
text = '\n' + said.read_text('utf-8', 'replace')
for line in text.splitlines()[1:]:
    if not re.match(r'(STREHL|RAYON)_', line):
        print(line.replace(stack, '<%s>' % which).replace(stack.replace('\\', '/'), '<%s>' % which)[:300])
print({'exit': run.returncode, 'peak_commit_gb': round(most, 2), 'peak_real_gb': round(real, 2)})
sys.exit(run.returncode)
