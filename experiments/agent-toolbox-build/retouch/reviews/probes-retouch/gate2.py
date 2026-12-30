"""The second look at the cut end, beside the picture as it would truly be. gate.py had two faults of its own: its limb was named short, so its round end stayed behind, and its limb lay on the trunk in the picture, so holding the trunk on top was wrong there.

Here the limb truly lies on the trunk, or truly under it, and the body names it so. It is named whole, with its round end, or short, cut square at its first joint. It turns from its root by 8 to 40 degrees either way.
Laid: as the call does it by itself, and with under= the trunk. The truth is the same animal drawn anew with the limb at its new joints. A px is wrong where the part that shows there (limb, trunk or ground, by the nearest colour) is none that the truth has within 1 px.
Fixed before the first run: lot, seed 78; 24 moves; soft edge of the masks 2 px; a result is clean with under 10 wrong px, the bound of the lane's own test of the outline.
Added after the first count, which was made at 63c73c97b and found no clean result: "exact", the limb named to its own edge and not 2 px wider; "inner joints", which turns nothing at the root, is the floor of the count of wrong px; and what `.cut_ends` names, where the call has it.
Told: made edges, those at the cut end, wrong px, cut ends that the call names. A false alarm is a made edge on a clean result. A miss is a result that is not clean and has no made edge."""
import cv2
import made as M
import numpy as np
from made import A, B, bench, retouch, turned

lot, F, rows, ROOM = np.random.default_rng(78), bench.field, {}, 200
DARK = dict(trunk=(150, 120, 90), a=(60, 45, 35), b=(70, 60, 50))




def wide(order, which, p, colours):
    """The same with ROOM px more on each side, drawn there and not only padded, so that no limb is cut."""
    h, w, trunk = M.H, M.W, M.TRUNK
    try:
        M.H, M.W = h + 2 * ROOM, w + 2 * ROOM
        what = dict(trunk=M.oval((trunk[0] + ROOM, trunk[1] + ROOM, *trunk[2:]), M.H, M.W))
        what[which] = M.limb(p + ROOM, 14, M.H, M.W)
        v = np.zeros((M.H, M.W, 3), np.float32)
        for n in order:
            v = v * (1 - what[n][..., None]) + M.skin(11 + sum(map(ord, n)), colours[n], M.H, M.W) * what[n][..., None]
        return v
    finally:
        M.H, M.W = h, w


def parts(v, colours, which):
    v = cv2.GaussianBlur(np.float32(v), (0, 0), .8)
    return np.argmin([((v - np.float32(c)) ** 2).sum(-1) for c in ((0, 0, 0), colours['trunk'], colours[which])], 0)


def wrong(got, truth, colours, which):
    g, t = (parts(v, colours, which) for v in (got, truth))
    out = np.zeros(g.shape, bool)
    for k in range(3):
        out |= (g == k) & (cv2.dilate(np.uint8(t == k), np.ones((3, 3), np.uint8)) == 0)
    return int(out.sum())


for k in range(24):
    which, p = ('a', A) if k % 2 == 0 else ('b', B)
    colours, d = M.COLOUR if k % 4 < 2 else DARK, float(lot.uniform(8, 40) * lot.choice((-1, 1)))
    to = turned(p, *([d] * (len(p) - 1)))
    for lies in ('on', 'under'):
        order = ('trunk', which) if lies == 'on' else (which, 'trunk')
        a, truth = M.bits(wide(order, which, p, colours)), wide(order, which, to, colours)
        file, shown = M.save(a), [M.crop(a, *(p[0] + ROOM), 60), M.crop(np.uint8(np.clip(truth, 0, 255)), *(p[0] + ROOM), 60)]
        for named in ('whole', 'exact', 'short', 'inner joints'):
            q = p.copy()
            goal = turned(p, *([0] + [d] * (len(p) - 2))) if named == 'inner joints' else to
            if named != 'short':                        # the polygon begins 16 px before the first joint, and holds the round end
                q[0] -= (p[1] - p[0]) / np.hypot(*(p[1] - p[0])) * 16
            pieces = {'trunk': dict(points=[(x + ROOM, y + ROOM) for x, y in M.egg()], edge=2),
                      'limb': dict(points=[(x + ROOM, y + ROOM) for x, y in M.round_(q, 14 if named == 'exact' else 16)], hangs_on='trunk', joints=p + ROOM, edge=2)}
            body = F(file, 'body', {n: pieces[n] for n in (('trunk', 'limb') if lies == 'on' else ('limb', 'trunk'))})
            for how, more in (('by itself', {}), ('under=trunk', dict(under=body['trunk']))):
                if lies == 'on' and how != 'by itself':
                    continue
                key = f'lies {lies}, named {named}, {how}'
                try:
                    r = retouch(file, body['limb'], joints=goal + ROOM, out=M.new(), why=key, **more)
                except ValueError as no:
                    rows.setdefault(key, []).append(('refused', str(no)[:160]))
                    continue
                try:
                    made = [e for e in r.edges if e.kind == 'made']
                except ValueError:
                    made = []
                u = (to[1] - to[0]) / np.hypot(*(to[1] - to[0]))
                end = [e for e in made if abs((e.x - to[0][0] - ROOM) * u[0] + (e.y - to[0][1] - ROOM) * u[1]) < 20 and np.hypot(e.x - to[0][0] - ROOM, e.y - to[0][1] - ROOM) < 28]
                got = M.read(r)
                rows.setdefault(key, []).append((len(made), len(end), wrong(got[..., :3] / 257., truth if goal is to else wide(order, which, goal, colours), colours, which), -1 if not hasattr(r, 'cut_ends') else len(r.cut_ends or [])))
                shown.append(M.crop(got, *(p[0] + ROOM), 60))
        if k < 6:
            M.sheet(f'gate2-{k}-{lies}', shown)
for key, some in rows.items():
    ok = [s for s in some if s[0] != 'refused']
    clean = [s for s in ok if s[2] < 10]
    print(f'{key}: {len(ok)} laid, {len(some) - len(ok)} refused; clean {len(clean)}, of them with a made edge {sum(s[0] > 0 for s in clean)}; not clean {len(ok) - len(clean)}, of them without one {sum(s[0] == 0 and s[2] >= 10 for s in ok)}; cut ends named at {sum(s[3] > 0 for s in ok)}, at {sum(s[3] > 0 for s in clean)} of the clean; wrong px, middle {np.median([s[2] for s in ok] or [-1]):.0f}')
    print('   made/at the end/wrong px/cut ends: ' + ' '.join('%d/%d/%d/%d' % s for s in ok), flush=True)
    for s in {s[1] for s in some if s[0] == 'refused'}:
        print('   refused:', s)
