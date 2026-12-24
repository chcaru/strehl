"""PREPARED, NOT RUN: how long Key / Keep / Black takes to show. The agent's command is the row's own path; the preview it is timed
with is drawn whole, which the screen does tile by tile, so this is the cost from above.   python toggle.py ON-THE-ROOTS-WORD"""
import sys
if sys.argv[1:] != ['ON-THE-ROOTS-WORD']: raise SystemExit(__doc__)
from common import *
B = G / 'toggle'; shutil.rmtree(B, ignore_errors=True)
e, a = (json.load(open(S / f'rec/new/dfly-black.strehl-{k}.json')) for k in ('edits', 'key-areas')); copy_run(B / 'runs', 'dragonfly', e, a)
with held('toggle timing', 10.0), Desk('toggle', NEW, B / 'runs', B / 'exports') as d:
    d.open('dragonfly'); T = {}
    for i in range(33):
        c = ('key', 'keep', 'black')[i % 3]; d.call({'operation': 'set_key_area', 'region_id': 'region-1', 'choice': c})
        t = time.perf_counter(); d.call({'operation': 'preview', 'target': {'kind': 'final'}, 'max_side': 2048}); T.setdefault(c, []).append(time.perf_counter() - t)
    for c, v in T.items(): say(c, 'preview s: median %.3f, largest %.3f, n %d' % (sorted(v[1:])[len(v[1:]) // 2], max(v[1:]), len(v) - 1))
