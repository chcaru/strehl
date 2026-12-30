"""Can the call itself tell a cut end from an honest change? 24 moves, 12 drawn parts and 12 covers by lot on made animals, each asked for its new edges as `retouch` counts them, with no shot.

honest: only inner joints turn, so no skin is cut. root: the limb turns from its root, and its cut end lies on the trunk. root, under: the same with the trunk held on top by under=. twin: a limb drawn from its other side. cover: plain skin covered.
Told of each: how many edges of kind 'made' there are, and how many of them lie at the cut end: within 8 px of the line across the limb through its first joint, and within 24 px of that joint along it.

Fixed before the first run: the lot, seed 77; turns of 8 to 40 degrees each way; the soft edge of the masks, 2 px and the 6 px that `field` takes when nobody names one; lit limbs on a dimmer trunk and dark limbs on a lit one, by halves.
What would settle how hard a gate may be: honest moves, twins and covers that would be stopped, of all; and roots with an edge that a person sees at 3 times and that the count does not name (the sheets gate-*.png)."""
import made as M
import numpy as np
from made import A, B, bench, retouch, turned

lot, F, rows = np.random.default_rng(77), bench.field, {}
ROOM = 200          # px more black ground on each side: put in when the first start ended at a limb that left the picture, before any count was seen
DARK = dict(trunk=(150, 120, 90), a=(60, 45, 35), b=(70, 60, 50))


def count(kind, r, root, way):
    try:
        made = [e for e in r.edges if e.kind == 'made']
    except ValueError:
        made = []
    u = way / np.hypot(*way)
    end = [e for e in made if abs((e.x - root[0]) * u[0] + (e.y - root[1]) * u[1]) < 8 and np.hypot(e.x - root[0], e.y - root[1]) < 24]
    rows.setdefault(kind, []).append((len(made), len(end), max((e.sides for e in made), default=0), max((e.step for e in made), default=0)))


for k in range(24):
    which, p = ('a', A) if k % 2 == 0 else ('b', B)
    lit = k % 4 < 2
    a, _ = M.picture(('trunk', which), colours=M.COLOUR if lit else DARK)
    a, p = np.pad(a, ((ROOM, ROOM), (ROOM, ROOM), (0, 0))), p + ROOM
    file, d, n = M.save(a), float(lot.uniform(8, 40) * lot.choice((-1, 1))), len(p) - 1
    for edge in (2, 6):
        body = F(file, 'body', dict(trunk=dict(points=[(x + ROOM, y + ROOM) for x, y in M.egg()], edge=edge), limb=dict(points=M.round_(p, 15), hangs_on='trunk', joints=p, edge=edge)))
        shown = [M.crop(a, *p[0], 60)]
        for kind, to, more in (('honest', turned(p, *([0] + [d] * (n - 1))), {}), ('root', turned(p, *([d] * n)), {}), ('root, under', turned(p, *([d] * n)), dict(under=body['trunk']))):
            r = retouch(file, body['limb'], joints=to, out=M.new(), why=kind, **more)
            count((kind, f'mask edge {edge}', 'lit limb' if lit else 'dark limb'), r, to[0], to[1] - to[0])
            shown.append(M.crop(M.read(r), *p[0], 60))
        if k < 4:
            M.sheet(f'gate-{k}-edge-{edge}', shown)
for k in range(12):
    deep, flip = 6 + 2 * (k % 4), lambda p: np.stack([900 - p[:, 0], p[:, 1]], 1)
    p = A if k % 2 else B
    a, what = M.picture(('trunk',))
    q = flip(p)
    q = q[q[:, 0] < M.W - 20]                           # what lies in the picture of the other side
    on = M.limb(q, 14)[..., None]
    v = M.bits(a / 257. * (1 - on) + M.skin(40 + k, (150, 90, 60), deep=deep) * on)
    file = M.save(v)
    here = p[:len(q)]
    r = retouch(file, F(file, 'gone', M.round_(here, 15), joints=here, edge=2), by=retouch.twin(F(file, 'twin', M.round_(q, 15), joints=q, edge=2)), out=M.new(), why='gone')
    count(('twin', 'mask edge 2', 'over the trunk'), r, here[0], here[1] - here[0])
    if k < 2:
        M.sheet(f'gate-twin-{k}', [M.crop(x, *here[0], 60) for x in (v, M.read(r))])
    x, y = int(lot.integers(390, 510)), int(lot.integers(240, 440))
    a = M.bits(M.skin(60 + k, (110, 90, 60), deep=deep) * M.oval()[..., None])
    file = M.save(a)
    r = M.say(f'cover {k}', lambda: retouch(file, (x, y, 5 + k % 5), out=M.new(), why='crumb'))
    if r:
        count(('cover', '', f'skin of {deep} steps'), r, (0, 0), np.array([1., 0.]))
for kind, some in rows.items():
    print(f'{", ".join(filter(None, kind))}: a made edge at {sum(s[0] > 0 for s in some)} of {len(some)}, one at the cut end {sum(s[1] > 0 for s in some)}; made/at the end/most sides/most steps: ' + ' '.join('%d/%d/%d/%.0f' % s for s in some), flush=True)
