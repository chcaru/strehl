"""The animal taken apart. Outlines that somebody typed (`--places`, three corners or more each) are its parts; without them a rule
parts what is thin from what is thick: legs, feelers, horns. Each part moves outward along its own way until it stands free.
`lost` tests it: put back, no light of the animal is missing and none is there twice."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402

G = kit.given(__file__, room=.035, thick=.34, names=False)
P = kit.picture(G.master, G.turn, px=2700)
A = kit.animal(P, G.outline)
y0, y1, x0, x1 = kit.box(A, .01)
V, A = P.light[y0:y1, x0:x1] * A[y0:y1, x0:x1, None], A[y0:y1, x0:x1]
H, W = A.shape
solid = (A > .06).astype(np.uint8)
label, names = np.zeros((H, W), np.int32), ['body']
if G.places:
    for name, p in kit.places(G.places, []).items():
        if p.ndim == 2 and len(p) > 2:
            cv2.fillPoly(label, [np.int32(np.round((p / P.step - (x0, y0)) * 16))], len(names), shift=4)
            names.append(name.replace('_', ' '))
    if len(names) < 3:
        kit.lacks('it needs outlines of parts, three corners or more each, and its file of places has fewer than two of them')
    _, near = cv2.distanceTransformWithLabels((label == 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    known = np.zeros(near.max() + 1, np.int32)
    known[near[label > 0]] = label[label > 0]
    label = known[near]                                                        # hairs that no outline holds go to the nearest part
    names[0] = ''
else:
    q = max(1, max(H, W) // 900)
    small = (cv2.resize(A, (W // q, H // q), interpolation=cv2.INTER_AREA) > .3).astype(np.uint8)
    small = cv2.morphologyEx(small, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    deep = cv2.distanceTransform(np.pad(small, 1), cv2.DIST_L2, 5)[1:-1, 1:-1]
    r = float(deep.max()) * G.thick
    off = cv2.distanceTransform(1 - (deep > r).astype(np.uint8), cv2.DIST_L2, 5)      # the thick places, and round them as far as they are thick
    core = off <= r * 1.12
    n, limbs, stats, _ = cv2.connectedComponentsWithStats((small.astype(bool) & ~core).astype(np.uint8))
    least = .0012 * small.sum()
    rim = cv2.dilate(core.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    kept = [k for k in range(1, n) if stats[k, 4] > least and max(stats[k, 2:4]) > max(r * .8, 1.6 * (rim & (limbs == k)).sum())]      # longer than its cut
    if len(kept) < 2:
        kit.lacks('nothing thin sticks out of this animal that a rule could part from its body: give it outlines with places=')
    big = cv2.resize(limbs, (W, H), interpolation=cv2.INTER_NEAREST)
    grown = cv2.dilate(big.astype(np.float32), np.ones((4 * q + 3,) * 2)).astype(np.int32)      # the hairs of a limb go with it
    grown = np.where(cv2.resize(off, (W, H), interpolation=cv2.INTER_LINEAR) <= r * 1.12, 0, np.where(big > 0, big, grown))
    for k in kept:
        label[grown == k] = len(names)
        names.append(f'{len(names)}')
label[solid == 0] = -1
s = 1600 / max(H, W)
tiny = lambda m: cv2.resize(m.astype(np.float32), None, fx=s / 4, fy=s / 4, interpolation=cv2.INTER_AREA) > .1
ij = np.argwhere(label >= 0)[::7]
middle = np.median(ij, 0)[::-1]
size = np.ptp(ij, 0).max()
parts = []
for k in range(len(names)):
    m = label == k
    if m.sum() < 30:
        continue
    p = np.argwhere(m)[:, ::-1]
    lo, hi = p.min(0), p.max(0) + 1
    joint = p[np.hypot(*(p - middle).T).argmin()]
    parts.append(dict(name=names[k], lo=lo, hi=hi, joint=joint, centre=p.mean(0), mask=m[lo[1]:hi[1], lo[0]:hi[0]], area=len(p)))
first = max(range(len(parts)), key=lambda k: parts[k]['area'])                    # the largest part stays where it is
body = parts.pop(first)
parts.sort(key=lambda p: np.hypot(*(p['joint'] - body['centre'])))
R = int(size * s / 4 * 1.1)
full = np.zeros((int(H * s / 4) + 2 * R, int(W * s / 4) + 2 * R), np.uint8)
grow = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(1, int(G.room * size * s / 4)) + 1,) * 2)


def lay(p, move, mark):
    """Where part p lies when it is moved: does it touch what lies there? With `mark` it stays."""
    m = tiny(np.pad(p['mask'], 4)).astype(np.uint8)
    x, y = (np.round((p['lo'] - 4 + move) * s / 4) + R).astype(int)
    if x < 0 or y < 0 or y + m.shape[0] > full.shape[0] or x + m.shape[1] > full.shape[1]:
        return False
    at = full[y:y + m.shape[0], x:x + m.shape[1]]
    if mark:
        np.maximum(at, m, out=at)
    return bool((at & cv2.dilate(m, grow)).any()) if not mark else True


body['move'], tight = np.zeros(2), 0
lay(body, body['move'], True)
for p in parts:
    way = p['centre'] - body['centre']
    way = way / max(np.hypot(*way), 1e-6)
    for far in np.arange(.03, .9, .012) * size:
        if not lay(p, way * far, False):
            break
    else:
        tight += 1                                                             # nowhere free: it lies over another part
    p['move'] = way * far
    lay(p, p['move'], True)
every = [body, *parts]
lo = np.min([np.minimum(p['lo'] + p['move'], p['lo']) for p in every], 0) - .03 * size
hi = np.max([np.maximum(p['hi'] + p['move'], p['hi']) for p in every], 0) + .03 * size


def frame(t, w, words):
    """All parts at the share t of their way."""
    f = w / (hi[0] - lo[0])
    h = int((hi[1] - lo[1]) * f)
    im = np.zeros((h, w, 3), np.float32)
    lines, text = [], []
    for p in every:
        move = p['move'] * t
        x, y = p['lo'] + move - lo
        c = V[p['lo'][1]:p['hi'][1], p['lo'][0]:p['hi'][0]] * p['mask'][..., None]
        M = np.float32([[f, 0, x * f], [0, f, y * f]])
        a, b = (int(v) for v in (max(y * f - 2, 0), max(x * f - 2, 0)))
        d, e = min(h, int(a + c.shape[0] * f + 6)), min(w, int(b + c.shape[1] * f + 6))
        M[:, 2] -= (b, a)
        if f < .6:                                                             # a small copy first, or fine hairs turn to dots
            c = cv2.resize(c, None, fx=2 * f, fy=2 * f, interpolation=cv2.INTER_AREA)
            M[0, 0] = M[1, 1] = .5
        im[a:d, b:e] += cv2.warpAffine(c, M, (e - b, d - a), flags=cv2.INTER_LINEAR)
        if p is not body and t > .3:
            u, v = (p['joint'] - lo) * f, (p['joint'] + move - lo) * f
            lines.append(([u, v], kit.AMBER, 1))
            if words and p['name']:
                q = (p['hi'] * [.5, 1] + p['lo'] * [.5, 0] + move - lo) * f
                text.append((q[0], min(q[1] + 26, h - 6), p['name'], 20, kit.DIM, 'ms'))
    return kit.words(kit.lines(kit.u8(np.clip(im, 0, 1)), lines), text)


out = frame(1, 2400, G.names)
page = np.zeros((out.shape[0] + 80, 2400, 3), np.uint8)
page[:out.shape[0]] = out
page = kit.words(page, [(40, page.shape[0] - 28, f'{len(every)} parts of one photograph, moved. a line leads each back to its place', 28, kit.DIM, 'ls')])
files = [kit.save(G, 'taken-apart.jpg', page)]


def moving():
    for t in range(210):
        yield frame(float(kit.ramp(np.float32(t), 20, 95) - kit.ramp(np.float32(t), 130, 195)), 1080, False)


files.append(kit.film(G, 'taken-apart', moving()))
there = sum(p['area'] for p in every)
kit.done(G, 'light from one photograph, its parts moved; ' + ('cut along typed outlines' if G.places else 'cut by a rule, not at the joints'),
         *files, parts=len(every), parts_that_found_no_free_place=tight, lost_percent=float(100 * abs(1 - there / solid.sum())))
