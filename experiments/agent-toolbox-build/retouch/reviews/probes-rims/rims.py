"""The rim of light from elsewhere, 769a824d2 against main a24c540c0. Run once a tree: REVIEW_TREE=... rims.py TAG; then rims.py compare. Needs made.py of probes-retouch.
Every case is one call on made pictures. Told against the formula old + m (light - old), with m under 1/64 as none: px off by over 1 code, the most in steps, and what the call said. Fixed before the first run."""
import pathlib
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'probes-retouch'))
import cv2
import numpy as np
import tifffile

import made as M
from made import bench, retouch

tag = sys.argv[1]
TO = M.OUT / f'rims-{tag}'
if tag == 'compare':
    a, b = (dict(np.load(M.OUT / f'rims-{t}/all.npz')) for t in ('main', 'head'))
    for k in a:
        m = a[k] != b.get(k, 0)
        print(f'{k}: px that differ between main and the head {int(m.any(-1).sum())}' + (f', by up to {np.abs(a[k].astype(int) - b[k]).max() / (257 if a[k].dtype == np.uint16 else 1):.1f} steps' if m.any() else ''))
    print('only in one of them:', sorted(set(a) ^ set(b)))
    sys.exit()
shutil.rmtree(TO, ignore_errors=True)
TO.mkdir(parents=True)
H, W = 420, 460
Y, X = np.mgrid[:H, :W].astype(np.float32)
n, kept = [0], {}


def save(v, bits=16):
    n[0] += 1
    f = TO / f'p{n[0]}.tif'
    a = np.uint16(np.clip(v, 0, 255) * 257 + .5) if bits == 16 else np.uint8(np.clip(v, 0, 255) + .5)
    tifffile.imwrite(f, a, photometric='rgb')
    return f, a


def lay(name, file, part, tell=None, **how):
    out = TO / f'r{n[0]}-{len(kept)}.tif'
    try:
        r = retouch(file, part, out=out, why='the probe', sharp=file, **how)
    except Exception as e:                              # noqa: BLE001
        print(f'{name}: {type(e).__name__} {str(e)[:150]}', flush=True)
        return None
    got = tifffile.imread(r.file)
    kept[name] = got
    if tell:
        old, light, m = tell
        m = np.where(m < 1 / 64, 0, m)[..., None].astype(float)
        off = np.abs(got - (old + m * (light.astype(float) - old))).max(-1)
        top = 257 if got.dtype == np.uint16 else 1
        rim = (m[..., 0] > 0) & (m[..., 0] < 1)
        print(f'{name}: px in the mask {int((m > 0).sum())}, under the rim {int(rim.sum())}; off the formula {int((off > 1).sum())} (under the rim {int((off[rim] > 1).sum())}), the most {off.max() / top:.1f} steps; outside the mask {int((got != old).any(-1)[m[..., 0] == 0].sum())}; '
              f'stopped by {r.stopped} edges; said {[t[:70] for t in r.steps[-1]["told"]]}', flush=True)
    return r


def masks():
    d = np.hypot(X - 230, Y - 210)
    hard = np.float32(d <= 40)
    e = np.hypot(X - 3, Y - 200)
    c = np.hypot(X - W, Y - H)
    one = np.zeros((H, W), np.float32)
    one[210, 230] = 1
    half = one * .5
    return dict(blur3=cv2.GaussianBlur(hard, (0, 0), 3), hard=hard, wide=np.clip((60 - d) / 40, 0, 1), one=one, one_at_half=half, edge=np.clip((40 - e) / 6, 0, 1), corner=np.clip((50 - c) / 6, 0, 1), all_soft=.5 * hard, whole=np.ones((H, W), np.float32))


def joints(m):
    i, j = np.argwhere(m > 0).mean(0)
    return [(j, i), (j + 5, i)]


dots = sum(np.exp(-((X - 230 - 41 * np.cos(t)) ** 2 + (Y - 210 - 41 * np.sin(t)) ** 2) / 2.5) for t in np.arange(0, 6.2, .5))[..., None]
base = M.skin(1, (90, 60, 50), H, W) + 110 * dots
animal = np.clip((150 - np.hypot(X - 230, Y - 210)) + .5, 0, 1)[..., None]      # an animal on black, 150 px round
for where, old in (('skin', base), ('animal', base * animal)):
    for light, new in (('brighter', M.skin(2, (190, 170, 160), H, W)), ('darker', M.skin(3, (30, 24, 22), H, W, deep=4)), ('like', M.skin(4, (90, 60, 50), H, W) + 110 * dots)):
        for bits in (16, 8):
            if bits == 8 and light != 'like':
                continue
            file, a = save(old, bits)
            far, b = save(new, bits)
            for k, m in masks().items():
                if where == 'animal' and k in ('edge', 'corner', 'whole') and light != 'like':
                    continue
                m = np.float32(m)
                part = lambda f: bench.field(f, 'a spot', m, joints=joints(m))       # noqa: E731
                lay(f'given {where} {light} {bits} {k}', file, part(file), (a, b, m), by=retouch.given(b, 'the probe', at=(0, 0)))
                if light == 'like' and k in ('blur3', 'hard', 'edge') and bits == 16:
                    lay(f'other {where} {light} {bits} {k}', file, part(file), (a, b, m), by=retouch.other(far, part(far), animal='a second one'))
# over the outline of an animal: half of the mask lies on black ground, and so does half of the light
file, a = save(base * animal)
for k, new in (('on black', M.skin(4, (90, 60, 50), H, W) * animal), ('no ground', M.skin(4, (90, 60, 50), H, W))):
    _, b = save(new)
    m = cv2.GaussianBlur(np.float32(np.hypot(X - 370, Y - 210) <= 30), (0, 0), 2)
    lay(f'over the outline, light {k}', file, bench.field(file, 'a spot', m, joints=[(360, 210), (370, 210)]), (a, b, m), by=retouch.given(b, 'the probe', at=(0, 0)))
# light with a black hole in it, over skin
new = M.skin(4, (90, 60, 50), H, W) * np.clip(np.hypot(X - 262, Y - 210) - 12, 0, 1)[..., None]
_, b = save(new)
m = cv2.GaussianBlur(np.float32(np.hypot(X - 230, Y - 210) <= 40), (0, 0), 2)
r = lay('light with a dark hole that reaches the rim', file, bench.field(file, 'a spot', m, joints=[(225, 210), (235, 210)]), (a, b, m), by=retouch.given(b, 'the probe', at=(0, 0)))
if r is not None:
    s = np.hypot(X - 262, Y - 210) <= 8
    got = tifffile.imread(r.file)
    print('   in the dark hole, px that are the old picture:', int((got == a).all(-1)[s].sum()), 'of', int(s.sum()), '; median old, light, got', *(np.median(v[s], 0).astype(int) // 257 for v in (a, b, got)))
# nothing else may move: turns, twins, covers, a hard foot on black, on the reviewer's animal
light = np.zeros((M.H, M.W, 3), np.float32)
for p, c, h in ((None, 'trunk', 0), (M.A, 'a', 14), (M.B, 'b', 12)):
    m = (M.oval() if p is None else M.limb(p, h))[..., None]
    light = light * (1 - m) + m * M.skin(len(c), M.COLOUR[c], M.H, M.W)
file, a = save(light)
limb = lambda f, name, p, h, edge=1: bench.field(f, name, np.float32(M.limb(p, h + edge)), joints=p)       # noqa: E731
turn = M.A + np.array([(0, 0), (0, 0), (6, -14), (20, -30)])
lay('itself, a limb turned', file, limb(file, 'a', M.A, 14), joints=turn)
top = limb(file, 'b', M.B, 12)
lay('itself, a limb turned under another, no body', file, limb(file, 'a', M.A, 14), joints=turn, under=top)
lay('cover', file, (420, 330, 9))
lay('another part, laid at a new place', file, bench.field(file, 'there', np.float32(M.limb(M.B[1:] + (0, 200), 12)), joints=M.B[1:] + (0, 200)), by=limb(file, 'b', M.B[1:], 12))
lay('another part, in the place of a broad one', file, limb(file, 'a', M.A[1:3], 14), by=limb(file, 'b', M.B[1:], 12), joints=M.A[1:3])
hard = np.float32(np.hypot(*(np.mgrid[:M.H, :M.W] - np.array([340, 450])[:, None, None])) <= 30)
_, b = save(M.skin(9, (120, 60, 60), M.H, M.W))
lay('given, hard, inside the trunk', file, bench.field(file, 'x', hard, joints=[(450, 340), (460, 340)]), by=retouch.given(b, 'the probe', at=(0, 0)))
np.savez(TO / 'all.npz', **kept)
