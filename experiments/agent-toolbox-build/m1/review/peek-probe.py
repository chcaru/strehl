"""peek on whole animals, then with parts of my own faded, dimmed or laid against a neighbour, along the part itself.

    python peek-probe.py <a folder of your own> NAME ...      names in your stacks.json; the shots are read under the PC's lock

The parts are the ones that peek itself pairs, so every plant starts from a part that it sees. A plant is laid into the small
copies: what stands over the ground is multiplied, light and fine detail alike, down to the noise.
"""
import copy, os, pathlib, pickle, sys
import numpy as np
from scipy import ndimage as nd
HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[4] / 'scripts'))
from bench import render, shots, peek                       # noqa: E402,F401
P = sys.modules['bench.peek']
room = pathlib.Path(sys.argv[1])
room.mkdir(exist_ok=True, parents=True)


def read(name):
    kept = room / f'{name}.pickle'
    if not kept.is_file():
        _, folder, turn = P._which(name)
        with render.held(f'peek {name}', need=20):
            s = shots.read(folder, 7, os.environ['BENCH_PROGRAM'], turn=turn)
        kept.write_bytes(pickle.dumps(s.__dict__))
    s = shots.Shots.__new__(shots.Shots)
    s.__dict__ = pickle.loads(kept.read_bytes())
    return s


def outline(s):
    return P.outline(s.detail.max(0), np.median((s.light * s.wb).mean(-1), 0))


def piece(m, part, cell):
    """The cells of one part and, for each, how far along it lies, 0 at the root and 1 at the tip."""
    body, half = P._body(m)
    lab, _ = nd.label(m & ~nd.binary_dilation(body, P.BOX, max(1, round(.04 * half))), P.BOX)
    x, y = (np.array(part['tip']) / cell).astype(int)
    near = np.s_[max(y - 3, 0):y + 4, max(x - 3, 0):x + 4]
    k = np.bincount(lab[near].ravel(), minlength=2)[1:].argmax() + 1
    mine = lab == k
    root, tip = (np.array(part[q], float)[::-1] / cell for q in ('root', 'tip'))
    i, j = np.indices(m.shape)
    along = ((i - root[0]) * (tip - root)[0] + (j - root[1]) * (tip - root)[1]) / max(((tip - root) ** 2).sum(), 1)
    return mine, np.clip(along, 0, 1), root


def multiplied(s, m, mine, f):
    """Everything of the part, and three cells round it, brought to `f` of what it stands over the ground."""
    t = copy.copy(s)
    others = nd.binary_dilation(m & ~mine, P.BOX, 2)
    where = nd.binary_dilation(mine, P.BOX, 3) & ~others
    ground = np.median(s.light[:, ~m], 1)[:, None, None]
    floor = np.median(s.detail[:, ~m], 1)[:, None, None]
    t.light = np.where(where[..., None], ground + (s.light - ground) * f[..., None], s.light)
    over = np.sqrt(np.maximum(s.detail ** 2 - floor ** 2, 0)) * f
    t.detail = np.where(where, np.sqrt(np.minimum(s.detail, floor) ** 2 + over ** 2), s.detail)
    return t


def swung(s, m, mine, root, degrees):
    """The part turned round its root, its old place filled from the same shot's ground."""
    t = copy.copy(s)
    where = nd.binary_dilation(mine, P.BOX, 2) & ~(m & ~mine)
    a = np.radians(degrees)
    turn = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    move = lambda q, order: nd.affine_transform(q, turn, root - turn @ root, order=order)
    new = move(where.astype(np.float32), 1) > .5
    gi, gj = np.nonzero(nd.binary_erosion(~m, P.BOX, 6))
    pick = np.random.default_rng(4).integers(0, len(gi), where.sum())
    t.light, t.detail = s.light.copy(), s.detail.copy()
    for k in range(len(s.detail)):
        for a_, b in ((t.light, s.light), (t.detail, s.detail)):
            a_[k][where] = b[k][gi[pick], gj[pick]]
            planes = [move(b[k][..., c], 1) for c in range(3)] if b.ndim == 4 else [move(b[k], 1)]
            a_[k][new] = np.stack(planes, -1)[new] if b.ndim == 4 else planes[0][new]
    return t


def about(p, mine, cell, known):
    """The questions that lie on the part or beside it and were not asked of the whole animal."""
    zone = nd.binary_dilation(mine, P.BOX, 12)
    out = []
    for q, (x, y) in p.questions:
        i, j = min(int(y / cell), mine.shape[0] - 1), min(int(x / cell), mine.shape[1] - 1)
        if zone[i, j] and q not in known:
            out.append('melts' if 'melt' in q else 'no partner' if 'no partner' in q else 'short' if 'partner' in q else 'other')
    return out


for name in sys.argv[2:]:
    s = read(name)
    whole = P.Peek(name, s)
    print(whole, flush=True)
    import cv2
    cv2.imencode('.png', whole.picture[..., ::-1])[1].tofile(room / f'{name}.png')
    m = whole.arrays['outline']
    known = [q for q, _ in whole.questions]
    tally = {}
    for n, pair in enumerate(whole.pairs or ()):
        for part in pair:
            if part is None or part['cut'] or part['length'] < .06 * max(s.size):
                continue
            mine, along, root = piece(m, part, s.cell)
            if mine.sum() < 30:
                continue
            for what, f in {'fades evenly, root to tip': 1 - along, 'fades over its outer half': np.clip(2 - 2 * along, 0, 1),
                            'fades over its outer quarter': np.clip(4 - 4 * along, 0, 1), 'outer half at 0.3': np.where(along > .5, .3, 1.),
                            'outer half at 0.12': np.where(along > .5, .12, 1.), 'outer half at 0.06': np.where(along > .5, .06, 1.),
                            'outer half at nothing': np.where(along > .5, 0., 1.)}.items():
                p = P.Peek(name, multiplied(s, m, mine, f))
                left = (p.arrays['outline'] & mine).sum() / mine.sum()
                ends = along[p.arrays['outline'] & mine].max(initial=0)
                tally.setdefault(what, []).append((about(p, mine, s.cell, known), ends, left))
            for angle in (10, -10, 20, -20, 30, -30, 40, -40):
                q = P.Peek(name, swung(s, m, mine, root, angle))
                now, _ = nd.label(q.arrays['outline'] & ~nd.binary_dilation(P._body(m)[0], P.BOX, 3), P.BOX)
                if q.pairs is not None and sum((a is not None) + (b is not None) for a, b in q.pairs) < sum((a is not None) + (b is not None) for a, b in whole.pairs):
                    new = [x for x, _ in q.questions if x not in known]
                    tally.setdefault('swung until it touches another', []).append((['false: no partner' if 'no partner' in x else 'other' for x in new], 1, 1))
                    break
                new = [x for x, _ in q.questions if x not in known]
                tally.setdefault('swung as far, touching nothing', []).append((['false: no partner' if 'no partner' in x else 'other' for x in new], 1, 1))
    for what, got in tally.items():
        asked = [a for a, _, _ in got]
        print(f'  PLANT {what:32s} {sum(bool(a) for a in asked)} of {len(got)} parts asked about; {asked}; the outline ends at '
              f'{np.round([e for _, e, _ in got], 2).tolist()} of the part')
    print(flush=True)
