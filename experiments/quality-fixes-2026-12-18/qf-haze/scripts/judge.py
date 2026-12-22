"""The arms' twelve-plane results judged on the crop: texture, black holes, ground, bright things.

    python judge.py <rect> <out json> <name=file.f32> [...]         the first is the reference
kept       the hunt's block measure (blocks.py) by place, and the block's mean light over that of the plane that is sharp there
black      picture px of the animal whose light (Rec.2020 luminance after show.py's matrix) is at or under zero, and px that hold under a quarter of the
           reference's light where that is over the dimmest tenth of the animal's
ground     blocks wholly off the animal, two blocks from it: median and 99.9 % of the light over the reference's median there
bright     px over 2000 DN in the brightest plane-independent sense: the reference's green over 2000 DN; mean ratio to the reference, and the ring round them (3 to 12 level-0
           px outside): mean ratio
dark spots level-0 px on the animal that stand under half of the median of 9 x 9 round them, per thousand (holes and rings), noise included
Fooled by: `kept` by exaggerated contrast (over 1); `black` cannot see a hole that the clamp filled; `bright` cannot tell true light from glow.
"""
import json
import sys

import cv2
import numpy as np
import tifffile

import blocks as B
import fold as F

r, out = int(sys.argv[1]), sys.argv[2]
R = B.Rect(r)
rx, ry, rw, rh = F.RECTS[r]
m = tifffile.memmap(B.K.MAS, mode='r')
M = np.asarray(m[2 * ry:2 * (ry + rh), 2 * rx:2 * (rx + rw), :3], np.float32).reshape(rh, 2, rw, 2, 3).mean((1, 3))
load = lambda p: np.fromfile(p, np.float32).reshape(12, rh, rw)  # noqa: E731
q3 = lambda a: np.stack([a[F.SLOTS[c]].mean(0) for c in 'rgb'], -1)  # noqa: E731
dev = q3(load(F.D / ('finish%d-r%d.f32' % (F.last()[1], r))))
ok = (dev.max(-1) < 4000) & (dev.min(-1) > 5)
A = np.linalg.lstsq(dev[ok][::7], M[ok][::7], rcond=None)[0] @ np.array([.2627, .678, .0593])
on = B.K.animal(B.z['L'])[R.s]
inner = np.zeros(on.shape, bool)
inner[(12 if ry else 0):(None if ry + rh >= 3168 else -12), 12:-12] = 1
px = lambda b: np.repeat(np.repeat(b, 16, 0), 16, 1)  # noqa: E731
body = px(on & inner)
ground = px(~cv2.dilate(on.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & inner)
groups = {**{n: R.at(*b) & R.use for n, b in B.PLACES[r].items()}, 'lost by default (master)': R.lost, 'held, dark': R.held, 'all textured': R.use}
res, ref = {}, None
sharp = np.load('C:/strehl-scratch/impl/qf-haze/arms/sharplight-r%d.npy' % r)      # arms.py's: each block's sharp plane
mean = lambda v: v[:R.k.shape[0] * 16, :R.k.shape[1] * 16].reshape(R.k.shape[0], 16, R.k.shape[1], 16).mean((1, 3))  # noqa: E731
for a in sys.argv[3:]:
    n, p = a.split('=')
    s = load(p)
    g = s[F.SLOTS['g']].mean(0)
    full = [s[[F.SLOTS[c][i] for c in 'rgb']].transpose(1, 2, 0) @ A for i in range(4)]
    y = np.mean(full, 0)[:body.shape[0], :body.shape[1]]
    g_ = g[:body.shape[0], :body.shape[1]]
    if ref is None:
        ref = y, g_
        hot = (g_ > 2000) & body
        d = cv2.distanceTransform((~(g_ > 2000)).astype(np.uint8), cv2.DIST_L2, 5)
        ring = (d > 3) & (d < 12) & body
        dim = np.percentile(y[body], 10)
    med = cv2.medianBlur(np.maximum(g_, 0).astype(np.float32), 5)
    med = cv2.blur(med, (9, 9))
    print('== %s' % n)
    q = R.kept(g)
    res[n] = {'kept': {}}
    for gn, w in ((a, b) for a, b in groups.items() if b.any()):
        lr = mean(g)[w] / mean(sharp)[w]
        print('   ', B.line(gn, q, w), '| light over the sharp plane: median %.2f, 10 %% %.2f' % (np.median(lr), np.percentile(lr, 10)))
        res[n]['kept'][gn] = {'light': float(np.median(lr)), 'light10': float(np.percentile(lr, 10)), 'blocks': int(w.sum()), 'median': float(np.median(q[w])), 'u3': float((q[w] < .3).mean()), 'u6': float((q[w] < .6).mean())}
    zero = int(sum(((f[:body.shape[0], :body.shape[1]] <= 0) & body).sum() for f in full))
    hole = int(((y < ref[0] / 4) & (ref[0] > dim) & body).sum() * 4)
    o = {'black_px_on_animal': zero, 'px_under_a_quarter': hole,
         'ground_blocks': int((ground.sum()) // 256), 'ground_median_ratio': float(np.median(y[ground]) / np.median(ref[0][ground])) if ground.any() else None,
         'ground_999_ratio': float(np.percentile(y[ground], 99.9) / np.percentile(ref[0][ground], 99.9)) if ground.any() else None,
         'bright_px': int(hot.sum()), 'bright_ratio': float(g_[hot].sum() / ref[1][hot].sum()), 'ring_ratio': float(g_[ring].sum() / ref[1][ring].sum()),
         'body_light_ratio_median': float(np.median(y[body] / np.maximum(ref[0][body], 1e-9))), 'dark_spots_per_1000': float(1000 * (g_[body] < .5 * med[body]).mean())}
    print('    ', ' '.join('%s %s' % (k, round(v, 3) if isinstance(v, float) else v) for k, v in o.items()), flush=True)
    res[n].update(o)
json.dump(res, open(out, 'w'), indent=1)
