"""fills.py 1|2|3: fibres, crumbs and flakes off the animal, 29 before the loose grains are covered and 2 after. 3: a flat green patch that
only a newer merge has. It is filled where it is there, and the piece that it copies is looked for.

Each hole is filled with a piece of the picture's own neighbourhood (light in DN, before any tone), its light eased to the rim. That is
NOT what lay under the dust: these places are DRAWN and marked. One after the other: each reads what the one before it left. The piece
that each copies is the one that the chosen picture copied (sources.json); without it, the piece whose rim fits best. Every place stands
in hand.py. What leave.json names is left as it is."""
import json, sys
import cv2, numpy as np
from place import D
from marks import box, fills
DN = 14848.


def g(x, s): return cv2.GaussianBlur(x, (0, 0), s)
def norm(v): return np.maximum(.5 * (v @ np.array([.2126, .7152, .0722], np.float32)) + .5 * v.max(-1), 0)


def heal(m, hole, all_, pin):
    """hole: (x0, y0, mask) with 30 px of margin round it; pin: the way to the place it copies, as the chosen picture had it, or None: then
    it looks for one."""
    x0, y0, h = hole; H, W = h.shape
    ring = (cv2.dilate(h, np.ones((25, 25), np.uint8)) > 0) & (h == 0) & (all_[y0:y0 + H, x0:x0 + W] == 0)
    v = m[y0:y0 + H, x0:x0 + W]; l = np.log2(norm(v) + 3); best = None
    for r in (range(max(40, int(min(H, W) * .55)), 330, 14) if not pin else ()):
        for a in np.linspace(0, 2 * np.pi, max(8, int(r / 7)), endpoint=False):
            x, y = x0 + int(r * np.cos(a)), y0 + int(r * np.sin(a))
            if x < 0 or y < 0 or x + W > m.shape[1] or y + H > m.shape[0] or all_[y:y + H, x:x + W][h > 0].any(): continue
            u = m[y:y + H, x:x + W]; q = np.log2(norm(u) + 3); d = q - l
            c = np.abs(d[ring]).mean() + abs(np.median(q[h > 0]) - np.median(l[ring])) + .15 * q[h > 0].std()
            if best is None or c < best[0]: best = (c, x, y)
    if pin: best = (-1., x0 + pin[0], y0 + pin[1])
    c, x, y = best
    u = m[y:y + H, x:x + W].copy(); q = np.log2(norm(u) + 3)
    w = ring.astype(np.float32); e = g((np.clip(l - q, -1.5, 1.5)) * w, 14) / np.maximum(g(w, 14), 1e-3)
    e = np.clip(e, -1, 1)
    a = np.clip(g((cv2.dilate(h, np.ones((3, 3), np.uint8)) > 0).astype(np.float32), 1.5), 0, 1)[..., None]
    m[y0:y0 + H, x0:x0 + W] = v * (1 - a) + u * np.exp2(e)[..., None] * a
    return int(x - x0), int(y - y0)


def green(v, h):
    """Is the fault there? Nearly twice as green in the hole as round it, and flatter in red than skin is."""
    ring = (cv2.dilate(h, np.ones((17, 17), np.uint8)) > 0) & (h == 0); inside, round_ = (v[k > 0].mean(0) for k in (h, ring.astype(np.uint8)))
    print('green %.0f in the patch, %.0f round it' % (inside[1], round_[1])); return inside[1] > 1.6 * np.median(v[ring][:, 1]) and inside[0] < .45 * inside[1]


turn = int(sys.argv[1]); was, now = {1: ('up', 'fills-1'), 2: ('covered', 'fills-2'), 3: ('fills-2', 'fills-3')}[turn]
M = np.load(D + was + '.npy', mmap_mode='r'); np.save(D + now + '.npy', M); m = np.load(D + now + '.npy', mmap_mode='r+')
pins = {tuple(map(int, k.split(','))): v for k, v in json.load(open(D + 'sources.json')).items()}; leave = [tuple(v) for v in json.load(open(D + 'leave.json'))]
some = fills(turn); all_ = np.zeros(m.shape[:2], np.uint8); drawn = all_.copy(); used = {}
for _, _, (x, y, h) in some: all_[y:y + h.shape[0], x:x + h.shape[1]] |= h
for name, at, (x, y, h) in some:
    if at in leave or turn == 3 and not green(np.asarray(m[y:y + h.shape[0], x:x + h.shape[1]]) * DN, h): continue
    b = 340; X0, Y0 = max(x - b, 0), max(y - b, 0); s = np.s_[Y0:y + h.shape[0] + b, X0:x + h.shape[1] + b]
    t = np.asarray(m[s]) * DN
    way = heal(t, (x - X0, y - Y0, h), all_[s], pins.get(at)); m[s] = t / DN
    drawn[y:y + h.shape[0], x:x + h.shape[1]] |= cv2.dilate(h, np.ones((15, 15), np.uint8))                    # its soft edge with it: 1 px grown, a blur of 1.5
    used['%d,%d' % at] = {'name': name, 'source': way, 'box': box(x, y, h)}
m.flush(); np.save(D + f'drawn-{turn}.npy', drawn); json.dump(used, open(D + f'used-{turn}.json', 'w'))
