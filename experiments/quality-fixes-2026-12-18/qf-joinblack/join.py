"""One plane of a real stack joined at a place, under the PC's lock:
    python -B join.py <program> <scarab|beetle|dragonfly> <out> <planes> <x,y> <size> [NAME=VALUE ...]
x, y: the middle, in the upright picture; `whole` for the whole plane. The stack's folder is read from the file of paths and is never printed. Under 8 GB."""
import json
import os
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[3] / 'scripts'))
from bench import render                                                         # noqa: E402

program, which, out, planes, at, size, *more = sys.argv[1:]
KEPT = pathlib.Path('G:/strehl-work/tb3-window')
LABEL = {'scarab': 'green-scarab', 'beetle': 'beetle', 'dragonfly': 'dragonfly'}
WINDOW = {'scarab': 'store/545d2b8bb83cb411c08b82e2', 'beetle': 'store/8c668671a707c005ae423d1c'}
LOG = {'scarab': 'store/last-fill.log', 'beetle': 'log/m1-keep.log'}
stack = json.loads((KEPT / 'stacks.json').read_text('utf-8'))[LABEL[which]][0]
out = pathlib.Path('G:/strehl-work/qf-joinblack/out') / out
if at == 'whole':
    place = '0,0,6336,9504,1'
else:
    x, y = map(int, at.split(','))
    n = int(size)
    place = '%d,%d,%d,%d,1' % (x - n // 2, y - n // 2, n, n)
switches = json.loads((KEPT / WINDOW[which] / 'window.json').read_text('utf-8'))['switches']
quiet = ('CACHE_DIR', 'WARPMAP', 'READ_AHEAD', 'WORKERS')
env = dict(os.environ) | {k: v for k, v in switches.items() if not any(q in k for q in quiet)}
env |= {'STREHL_CACHE_DIR': 'G:/strehl-work/qf-joinblack/cache-%s' % which, 'STREHL_HIGHLIGHT_REPORT': str(out) + '-short.jsonl'} | dict(m.split('=', 1) for m in more)
command = [program, 'shots', stack, '--at', place, '--map', str(KEPT / WINDOW[which] / 'map.txt'), '--planes', planes, '--joined',
           '--colour-from', str(KEPT / LOG[which]), '--out', str(out)] + (['--members', '--shorter'] if at != 'whole' else [])
name = 'join-' + out.name
seen = render.run(name, 14, command, cwd=os.getcwd(), env=env)
text = (render.home() / 'log' / (name + '.log')).read_text('utf-8', 'replace')
for line in text.splitlines()[1:]:
    if not re.match(r'(STREHL|RAYON)_', line):
        print(line.replace(stack, '<%s>' % which).replace(stack.replace('\\', '/'), '<%s>' % which)[:300])
print({k: seen[k] for k in ('exit', 'stopped', 'peak_working_set_gb', 'peak_private_gb', 'seconds_not_a_timing')})
