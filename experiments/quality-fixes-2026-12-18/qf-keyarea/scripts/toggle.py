"""How long Key / Keep / Black takes to show. The agent's command is the row's own path. Each switch is followed by the agent's preview of
the finished picture, 1024 px (the most it gives), drawn whole; the screen draws an overview and tiles, so this is the cost from above.
"off" is the same preview after a small exposure change, in this build and in candidate 26: what any edit costs.
  python toggle.py --check              each choice gives its own picture, and the same one again; no time is taken or shown
  python toggle.py ON-THE-ROOTS-WORD    the timing"""
import base64, sys
CHECK = sys.argv[1:] == ['--check']
if not CHECK and sys.argv[1:] != ['ON-THE-ROOTS-WORD']: raise SystemExit(__doc__)
from common import *
B = G / 'toggle'; shutil.rmtree(B, ignore_errors=True)
e, a = (json.load(open(S / f'rec/new/dfly-black.strehl-{k}.json')) for k in ('edits', 'key-areas'))
def picture(o):
    def find(x):
        if isinstance(x, dict):
            if 'mime_type' in x and 'data' in x: return x['data']
            x = list(x.values())
        return next((r for r in map(find, x) if r), None) if isinstance(x, list) else None
    return hashlib.sha256(base64.b64decode(find(json.loads(o)))).hexdigest()[:12]
def run(tag, exe, areas, change, names, rounds):
    T, P = {}, {}
    copy_run(B / tag, 'dragonfly', e, areas, 1.0)
    with Desk('toggle-' + tag, exe, B / tag, B / 'exports') as d:
        s = d.open('dragonfly')
        for i in range(len(names) * rounds):
            n = names[i % len(names)]; d.call(change(n, s))
            t = time.perf_counter(); _, o = d.call({'operation': 'preview', 'target': {'kind': 'final'}, 'max_side': 1024})
            T.setdefault(n, []).append(time.perf_counter() - t); P.setdefault(n, []).append(picture(o))
    for n in names:
        say(tag, n, 'pictures', sorted(set(P[n])), 'of', len(P[n]))
        if not CHECK: v = sorted(T[n][1:]); say(tag, n, 'preview s: median %.3f, largest %.3f, n %d' % (v[len(v) // 2], v[-1], len(v)))
    one, apart = all(len(set(v)) == 1 for v in P.values()), len({v[0] for v in P.values()}) == len(names)
    say(tag, 'each gives one picture:', one, '| all different:', apart)
    if not (one and apart): raise SystemExit('this arm does not do what it says')
choice = lambda n, s: {'operation': 'set_key_area', 'region_id': 'region-1', 'choice': n}
exposure = lambda n, s: {'operation': 'set_adjustments', 'adjustments': dict(s['development']['global'], exposure=dict(low=.2, high=.4)[n])}
with held('toggle check' if CHECK else 'toggle timing', 10.0):
    r = 2 if CHECK else 11
    run('switch', NEW, a, choice, ('key', 'keep', 'black'), r)
    run('off', NEW, None, exposure, ('low', 'high'), r); run('today', TODAY, None, exposure, ('low', 'high'), r)
