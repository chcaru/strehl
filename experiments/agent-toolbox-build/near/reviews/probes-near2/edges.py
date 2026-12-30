"""An edge that neither the old picture nor the sharp shot has: what the words of line 7 give at the place that was turned down, over the 115 mends round it, and at planted cuts. python -B edges.py CLEAN
CLEAN: the picture lane's run, read only (its finished shot, and record.json for the mends). Steps of 255 of finished pictures."""
import json, pathlib, pickle, sys                                              # noqa: E401
from base import cv2, np
import tifffile
clean = pathlib.Path(sys.argv[1])
OLD, NEW = 'G:/strehl-work/finals-2026-12-26/sternocera-b-deep.tiff', 'G:/strehl-work/qf-mends2/candidate/sternocera-b-deep-mended-CANDIDATE.tiff'
rec = json.loads((clean / 'record.json').read_text('utf-8'))
shot, who = pickle.loads((clean / 'shot-3bb7e9a5.pkl').read_bytes())
shot = np.float32(shot)
h, wide = shot.shape[:2]
full = tifffile.imread(NEW)
mends = [m for m in (rec['mends'] if 'mends' in rec else rec['kept'])]
near = lambda q: full[int(q['y']) - 40:int(q['y']) + 41, int(q['x']) - 40:int(q['x']) + 41]
if 'window' in rec and isinstance(rec['window'], (list, tuple)):
    x0, y0 = rec['window'][:2]
else:                                                                          # found by the shot itself: the corner at which the mended file fits it best over one place
    q = max(mends, key=lambda m: m['r'])
    t = np.float32(full[int(q['y']) - 30:int(q['y']) + 31, int(q['x']) - 30:int(q['x']) + 31]) / 257
    fit = cv2.matchTemplate(shot, t, cv2.TM_CCOEFF_NORMED)
    i, j = np.unravel_index(int(fit.argmax()), fit.shape)
    x0, y0 = int(q['x']) - 30 - j, int(q['y']) - 30 - i
    print('corner found by fit', round(float(fit.max()), 3))
print('window', wide, 'x', h, '; mends', len(mends))
at = np.s_[y0:y0 + h, x0:x0 + wide]
new = np.float32(full[at]) / 257
del full
old = np.float32(tifffile.imread(OLD)[at]) / 257


def sides(v, others, soft=1):
    """Of each side between two px, on a grid of double size: how much more one colour steps across it than in any of `others` in the same direction within `soft` px."""
    out = np.zeros((2 * v.shape[0] + 1, 2 * v.shape[1] + 1), np.float32)
    k = np.ones((2 * soft + 1, 2 * soft + 1), np.uint8)
    for c in range(3):
        for ax in (0, 1):
            d, o = np.diff(v[..., c], axis=ax), [np.diff(u[..., c], axis=ax) for u in others]
            for s in (1, -1):
                e = s * d - np.maximum(0, np.max([cv2.dilate(s * q, k) for q in o], 0))
                sl = np.s_[1:-1:2, 2:-1:2] if ax else np.s_[2:-1:2, 1:-1:2]
                np.maximum(out[sl], e, out=out[sl])
    return out


def chains(on, long):
    """Chains of `long` sides or more that touch: [(row, column, length)] in px."""
    on = on.copy()
    on[::2, ::2] = cv2.dilate(on.astype(np.uint8), np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]], np.uint8))[::2, ::2] > 0      # a corner joins the sides that meet there
    n, which, _, mid = cv2.connectedComponentsWithStats(on.astype(np.uint8), connectivity=4)
    side = np.zeros_like(on)
    side[1::2, ::2], side[::2, 1::2] = on[1::2, ::2], on[::2, 1::2]
    count = np.bincount(which[side], minlength=n)
    return [(mid[q][1] / 2, mid[q][0] / 2, int(count[q])) for q in range(1, n) if count[q] >= long]


def border(old, new, still=.5, went=2.):
    """The sides with a px that kept its old light on one side, and one that moved on the other."""
    far = np.abs(new - old).max(-1)
    a, b, out = far <= still, far >= went, np.zeros((2 * far.shape[0] + 1, 2 * far.shape[1] + 1), bool)
    out[1:-1:2, 2:-1:2] = a[:, 1:] & b[:, :-1] | a[:, :-1] & b[:, 1:]
    out[2:-1:2, 1:-1:2] = a[1:] & b[:-1] | a[:-1] & b[1:]
    return out


place = [k for k, q in enumerate(mends) if abs(q['x'] - 4324) < 1 and abs(q['y'] - 3228) < 1][0]
def per(found):
    return [sum(np.hypot(e[0] + y0 - q['y'], e[1] + x0 - q['x']) < q['r'] + 8 for e in found) for q in mends]


rim = border(old, new)
N, O, B = sides(new, [shot]), sides(old, [shot]), sides(new, [shot, old])
for least in (4, 6, 10):
    for long in (6, 8, 12):
        said = []
        for name, on in (('new, shot alone', N >= least), ('old, shot alone', O >= least), ('new, on the border of kept and moved', (N >= least) & rim), ('new, over both', B >= least)):
            f = chains(on, long)
            p = per(f)
            said.append(f'{name}: {len(f)}, at {sum(q > 0 for q in p)} mends, this one {p[place]}, rank {sorted(p, reverse=True).index(p[place]) + 1}')
        print(f'over {least} steps, {long} sides: ' + ' | '.join(said), flush=True)
# Where the finish held its own px, the finished shot holds them too. So the reference is asked of the light instead: what the last row makes of light, learnt round each place
light = lambda name: np.float32(pickle.loads((clean / name).read_bytes())['light'])
lit, was = light('fold-mended-3bb7e9a5.pkl'), light('fold-base.pkl')
print('the merges', lit.shape)
root = lambda v: np.sqrt(np.maximum(v, 0) + 4.5)
inside = np.s_[(lit.shape[0] - h) // 2:(lit.shape[0] - h) // 2 + h, (lit.shape[1] - wide) // 2:(lit.shape[1] - wide) // 2 + wide]
lit, was = root(lit[inside]), root(was[inside])
rows = []
for q in mends:
    i, j, r = int(q['y']) - y0, int(q['x']) - x0, int(q['r'])
    g = np.s_[max(i - 60, 0):i + 61, max(j - 60, 0):j + 61]
    X, Y = lit[g].reshape(-1, 3), new[g].reshape(-1, 3)
    F = np.concatenate([np.ones((len(X), 1)), X, X ** 2 / 50, X[:, :1] * X[:, 1:] / 50, X[:, 1:2] * X[:, 2:] / 50, np.sqrt(X), X ** 3 / 5000], 1).astype(np.float64)
    good = np.ones(len(X), bool)
    for _ in range(6):                                                          # the px that the finish drew itself do not fit, and are left out of the fit
        P = F @ np.linalg.lstsq(F[good], Y[good], rcond=None)[0]
        off = np.abs(P - Y).max(1)
        good = off < max(3 * np.median(off[good]), 4)
    P, off = np.clip(P, 0, 255).reshape(new[g].shape).astype(np.float32), off.reshape(new[g].shape[:2])
    disc = np.hypot(*np.mgrid[g[0].start - i:g[0].start - i + off.shape[0], g[1].start - j:g[1].start - j + off.shape[1]]) <= r + 4
    n, held = new[g], 0
    odd = (off > 25) & disc
    f = {k: sum(disc[min(int(e[0]), disc.shape[0] - 1), min(int(e[1]), disc.shape[1] - 1)] for e in chains(sides(v, [u]) >= k[1], 8)) for v, u, k in ((n, P, ('light', 15)), (n, P, ('light', 25)), (n, P, ('light', 40)), (shot[g], P, ('finished shot', 25)))}
    rows.append((int(odd.sum()), *f.values(), float(np.median(off[disc])), float(np.abs(shot[g] - old[g]).max(-1)[odd].mean()) if odd.any() else 0., q['x'], q['y']))
print('at the place: px that do not follow the light, chains of 8 sides over 15, 25, 40 steps more than the light has, the same of the finished shot over 25, middle misfit, how far shot and old differ at those px:', [round(float(v), 1) for v in rows[place][:7]])
for k, name in enumerate(('px off by over 25', 'chains over 15', 'over 25', 'over 40')):
    v = sorted((r[k] for r in rows), reverse=True)
    print(f'{name}: this place {rows[place][k]}, rank {v.index(rows[place][k]) + 1} of {len(v)}; the ten most {v[:10]}; places with none {sum(x == 0 for x in v)}')
yy, xx = np.mgrid[-30:31, -30:31]
spots = [(int(q['y']) - y0, int(q['x']) - x0) for q in mends if 40 < q['y'] - y0 < h - 40 and 40 < q['x'] - x0 < wide - 40]
for least in (6, 10):
    for add in (15, 25, 40):
        hard, soft = 0, 0
        for i, j in spots:
            a = np.s_[i - 30:i + 31, j - 30:j + 31]
            m = np.maximum(abs(yy), abs(xx))                                   # a square of 11 px in the shot, one step at its rim, or faded over 8 px
            hard += bool(chains(sides(shot[a] + add * (m <= 5)[..., None], [shot[a]]) >= least, 8))
            soft += bool(chains(sides(shot[a] + add * np.float32(np.clip((9 - m) / 8, 0, 1))[..., None], [shot[a]]) >= least, 8))
        print(f'planted in the shot, {add} steps, named with over {least} steps and 8 sides: hard rim {hard} of {len(spots)}, faded over 8 px {soft}')
print('the shot against itself:', len(chains(sides(shot, [shot]) >= 6, 8)))
