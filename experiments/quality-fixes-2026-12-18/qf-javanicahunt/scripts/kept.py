"""How much of the skin's fine texture the finish holds, block by block, against the plane where that texture is sharp.

    python kept.py crops <raw folder> <x,y> ...            the measure on the crops already read, one 8 x 8 table a place
    python kept.py read <out folder>                       the whole picture (raw-reading: under locked.py)
    python kept.py map <out folder> <out png> <out json>   the extent (magenta: kept under 0.3, yellow: under 0.6)

Block = 32 picture px (16 half-size px). Fine detail d = blur 1 less blur 2 (half-size px) of green light. For every plane the two
halves of its shots give dA and dB; the finish gives dm in the raws' unit. Each is clipped at 4 times the block's median |d|, so lone
bright dots do not decide. P = mean dA dB (noise averages out), Q = mean dm (dA + dB) / 2. Sharp plane = largest P in the block
after P was averaged over 3 x 3 blocks. Kept = Q / P there: 1 = all, 0 = none of it.
A block counts as textured when P is over 6 times the scatter of P over the planes far (over 15) from the sharp one, and its sharp
plane lies within 6 planes of the median of 5 x 5 blocks round it, and it is not the first or last three planes.
Fails for: a blurred edge of something bright (it has little of this fine detail, but not none), and a place outside the stack's depth.
"""
import json
import pathlib
import sys

import cv2
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
B = 16
PER = 7.2743e-5        # master's green for one DN, what.py
MAS = 'C:/strehl-scratch/impl/qf-javanicafinish/runs/p1/master.tiff'


def bl(v):
    h, w = v.shape[0] // B, v.shape[1] // B
    return v[:h * B, :w * B].reshape(h, B, w, B).swapaxes(1, 2)


def det(g):
    d = bl(cv2.GaussianBlur(g, (0, 0), 1) - cv2.GaussianBlur(g, (0, 0), 2))
    c = 4 * np.median(np.abs(d), (2, 3), keepdims=True)
    return np.clip(d, -c, c)


def pq(a, b, dm):
    a, b = det(a), det(b)
    return (a * b).mean((2, 3)), (dm * (a + b) / 2).mean((2, 3)), (a + b) / 2


def judge(P, Q):
    S = np.stack([cv2.blur(p, (3, 3)) for p in P])
    k = S.argmax(0)
    j = np.arange(len(P))[:, None, None]
    far = np.where(np.abs(j - k) > 15, P, np.nan)
    sc = np.nanmedian(np.abs(far - np.nanmedian(far, 0)), 0) * 1.48
    y, x = np.indices(k.shape)
    p, q = P[k, y, x], Q[k, y, x]
    med = cv2.medianBlur(k.astype(np.uint8), 5) if min(k.shape) > 5 else np.full(k.shape, np.median(k))
    tex = (p > 6 * sc) & (np.abs(k - med.astype(float)) <= 6) & (k > 2) & (k < len(P) - 3)
    return k, p, q / np.maximum(p, 1e-9), tex


def animal(L):
    """Blocks inside the animal's outline: finish light over 5 DN, opened and closed, pieces under 200 blocks dropped, holes filled."""
    w = cv2.morphologyEx((L > 5).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    w = cv2.morphologyEx(w, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(w, connectivity=4)
    w = np.isin(lab, [q for q in range(1, n) if st[q, 4] >= 200]).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(1 - w, connectivity=4)
    return (w > 0) | np.isin(lab, [q for q in range(1, n) if st[q, 4] < 200])


def finish():
    import tifffile
    m = tifffile.memmap(MAS, mode='r')
    return np.concatenate([np.asarray(m[i:i + 64, :, :3], np.float32).reshape(32, 2, 4752, 2, 3).mean((1, 3)) for i in range(0, 6336, 64)])


if sys.argv[1] == 'crops':
    import tifffile
    z = np.load(sys.argv[2] + '/crops.npz')
    C, places, o = z['base'], z['places'], np.argsort(z['planes'])
    m = tifffile.memmap(MAS, mode='r')
    for a in sys.argv[3:]:
        i = int(np.argmin(np.abs(places - [int(v) for v in a.split(',')]).sum(1)))
        x, y = places[i]
        x0, y0 = min(max(x // 2 - 64, 0), 4752 - 128), min(max(y // 2 - 64, 0), 3168 - 128)
        M = np.asarray(m[2 * y0:2 * y0 + 256, 2 * x0:2 * x0 + 256, 1], np.float32).reshape(128, 2, 128, 2).mean((1, 3)) / PER
        dm = det(M)
        r = [pq(C[k, 0, i, ..., 1].astype(np.float32), C[k, 1, i, ..., 1].astype(np.float32), dm) for k in o]
        k, p, kept, tex = judge(np.stack([v[0] for v in r]), np.stack([v[1] for v in r]))
        print(a, 'median kept of textured %.2f, textured %d of 64, under 0.25: %d' % (np.median(kept[tex]) if tex.any() else np.nan, tex.sum(), (tex & (kept < .25)).sum()))
        for row in range(8):
            print('   ', ' '.join('%5.2f' % kept[row, c] if tex[row, c] else '  .  ' for c in range(8)), '  ', ' '.join('%3d' % v for v in k[row]))

if sys.argv[1] == 'read':
    from concurrent.futures import ThreadPoolExecutor
    from threading import Lock
    out = pathlib.Path(sys.argv[2])
    sys.argv = ['raws.py', str(out)]
    import raws as R                       # its loader, grid and halving; its own run does not start on import
    out.mkdir(exist_ok=True)
    wmap = R.TR.placements(R.F / 'maps' / 'p1-infocus.warpmap.txt')
    base = [(o, f) for o, t, f in R.TR.groups(R.TR.C) if t == 'base']
    M = finish()
    dm = det(M[..., 1] / PER)
    P, Q = np.zeros((len(base), *dm.shape[:2]), np.float32), np.zeros((len(base), *dm.shape[:2]), np.float32)
    low, lk = np.full(M.shape, 1e9, np.float32), Lock()
    most, sharp = np.full(dm.shape[:2], -1e9, np.float32), np.zeros(dm.shape, np.float16)      # the sharp plane's detail, to test other masters

    def one(j):
        o, f = base[j]
        h = [cv2.warpAffine((R.small(R.load(f[i])) + R.small(R.load(f[i + 1]))) / 2, R.grid(wmap[o]), (4752, 3168),
                            flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE) for i in (0, 2)]
        P[j], Q[j], d = pq(h[0][..., 1], h[1][..., 1], dm)
        s = cv2.blur(P[j], (3, 3))
        v = cv2.GaussianBlur((h[0] + h[1]) / 2, (0, 0), 1)
        with lk:
            np.minimum(low, v, out=low)
            w = s > most
            most[w], sharp[w] = s[w], d[w]
        print('plane', o, flush=True)
    cv2.setNumThreads(2)
    with ThreadPoolExecutor(5) as ex:
        list(ex.map(one, range(len(base))))
    s = np.argsort([o for o, _ in base])
    np.savez(out / 'kept.npz', P=P[s], Q=Q[s], L=np.median(bl(M[..., 1] / PER), (2, 3)))
    np.save(out / 'sharp.npy', sharp)
    np.save(out / 'low.npy', low.astype(np.float16))
    np.save(out / 'finish.npy', M.astype(np.float32))
    print('done')

if sys.argv[1] == 'map':
    import view as V
    out = pathlib.Path(sys.argv[2])
    z = np.load(out / 'kept.npz')
    P, Q, L = z['P'], z['Q'], z['L']
    k, p, kept, tex = judge(P, Q)
    on = animal(L)
    F = np.load(out / 'finish.npy', mmap_mode='r')
    top = bl(np.asarray(F[..., 1]) / PER).max((2, 3))
    near = cv2.dilate(top, np.ones((7, 7), np.uint8))          # brightest within about 100 px
    use = tex & on
    dark = use & (L < 60)
    sp = np.percentile
    R = {'blocks_on_animal': int(on.sum()), 'textured': int(use.sum()), 'dark_textured_under_60_DN': int(dark.sum()),
         'usual_kept_median': round(float(np.median(kept[use])), 3)}
    for t in (.2, .3, .4, .6):
        w = use & (kept < t)
        R['under_%.1f' % t] = {'share_of_textured_%': round(100 * w.sum() / use.sum(), 2), 'share_of_dark_%': round(100 * (w & dark).sum() / dark.sum(), 2)}
    w = use & (kept < .3)
    qs = sp(near[dark], (25, 50, 75, 90))
    e = np.concatenate([[0], qs, [1e9]])
    R['share_of_dark_lost_by_brightest_light_within_100_px'] = [(round(float(b)), round(100 * float((w & dark & (near >= a) & (near < b)).sum() / max((dark & (near >= a) & (near < b)).sum(), 1)), 2)) for a, b in zip(e[:-1], e[1:])]
    j = cv2.morphologyEx((use & (kept < .4)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lab, st, ce = cv2.connectedComponentsWithStats(j, connectivity=8)
    order = sorted(range(1, n), key=lambda q: -st[q, 4])
    R['patches_of_2_blocks_or_more'] = int(sum(st[q, 4] > 1 for q in order))
    R['largest'] = [{'x': int(st[q, 0] * 32), 'y': int(st[q, 1] * 32), 'w': int(st[q, 2] * 32), 'h': int(st[q, 3] * 32), 'blocks': int(st[q, 4]),
                     'sharp_plane': int(np.median(k[lab == q])), 'light_DN': round(float(np.median(L[lab == q])), 1), 'kept': round(float(np.median(kept[(lab == q) & use])), 2)} for q in order[:20]]
    json.dump(R, open(sys.argv[4], 'w'), indent=1)
    print(json.dumps(R))
    np.savez(out / 'judge.npz', k=k, kept=kept, use=use, L=L, lab=lab)
    web = V.show(np.load(V.W / 'work' / 'web.npy', mmap_mode='r'), 1)
    h, wd = web.shape[:2]
    up = lambda q: cv2.resize(q.astype(np.uint8), None, fx=32 * wd / 9504, fy=32 * h / 6336, interpolation=cv2.INTER_NEAREST)[:h, :wd] > 0  # noqa: E731
    for q, c in ((use & (kept < .6), (255, 200, 0)), (w, (255, 0, 255))):
        u = np.zeros((h, wd), bool)
        v = up(q)
        u[:v.shape[0], :v.shape[1]] = v
        web[u] = (web[u] * .45 + np.array(c) * .55).astype(np.uint8)
    V.save(web, sys.argv[3])
