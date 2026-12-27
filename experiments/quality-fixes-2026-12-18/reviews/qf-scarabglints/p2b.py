"""Point 2, the rest: named places by my own hand, made things that are no glint, colour faults that come over, how many smeared glints are missed."""
from grid import *
CAM = lambda v: v @ M.CAMERA
BACK = np.linalg.inv(M.CAMERA)
# a. made: a flat ground of dark skin; the cure lays a dull veil or patch where `on` has the thing, so that the two part, the hardest case
n = 200; yy, xx = np.mgrid[:n, :n].astype(np.float32); r = np.hypot(yy - 100, xx - 100); soft = lambda q, e=1.: 1 / (1 + np.exp(np.clip(q / e, -50, 50)))
sk = np.full((n, n, 3), .02, np.float32); grey, viol = np.float32([1, 1, 1]), np.float32([.8, .25, 1.3])
lay = lambda shape, top, col=grey: sk + (shape * top)[..., None].astype(np.float32) * col
hair = soft(np.abs(xx - 100 - .3 * (yy - 100)) - 1.6, .4) * (np.abs(yy - 100) < 70); disc = soft(r - 24, 1.5); tip = hair * np.exp(-((yy - 60) / 14) ** 2)
top = lambda v: float(CAM(v).max())
T = {'a pale scale, both alike, light .9': (lay(disc, .9), lay(disc, .9)), 'the same, a third darker in the cure': (lay(disc, .9), lay(disc, .6)), 'a pale scale at .5, in the cure .2': (lay(disc, .5), lay(disc, .2)),
     'a pale scale at .9, in the cure .4': (lay(disc, .9), lay(disc, .4)), 'lit skin, wide, .9 against .45': (sk + .9, sk + .45), 'a hair turned violet, dull (.3)': (lay(hair, .3, viol), lay(hair, .3)),
     'a hair turned violet, its tip lit (1.2)': (lay(hair, .3, viol) + lay(tip, 1., viol) - sk, lay(hair, .3) + lay(tip, .8) - sk), 'a false flat patch, .3 against .02': (lay(disc, .3), sk), 'a false flat patch 4 px from a sound glint': (lay(disc, .3) + lay(soft(np.hypot(yy - 100, xx - 131) - 2.5, .5), 2.) - sk, lay(soft(np.hypot(yy - 100, xx - 131) - 2.5, .5), 2.)),
     'a glint that the cure smears (must be taken)': (lay(soft(r - 2.5, .5), 2.), lay(soft(r - 12), .4))}
for k, (o, c) in T.items(): m = M.rule(o.astype(np.float32), c.astype(np.float32)); print(f'made: {k:<46} brightest photosite {top(o):.2f}; mask {int((m > .5).sum())} px')
NAMED = {'scarab-3': [('violet hair', 3185, 2315), ('false patch', 3832, 2517), ('flat', 4267, 2700), ('flat', 3471, 2563), ('flat', 3972, 2460)], 'scarab-1': [('flat', 4328, 5297), ('flat', 4520, 4609)], 'scarab-2': [('flat', 2162, 3120), ('red px in a core', 2154, 3780)]}
for name in NAMES:
    w, (x0, y0), on, cure = his(name); h, wd = w.shape; m = np.load(R / 'out' / f'mask-{name}.npy'); mix = M.mix(on, cure, m); near = cv2.distanceTransform((m <= .5).astype(np.uint8), cv2.DIST_L2, 5)
    print('##', name, '; '.join(f'{k} {x},{y}: within 15 px {m[y - y0 - 15:y - y0 + 15, x - x0 - 15:x - x0 + 15].mean():.1%}, the mask stands {near[y - y0, x - x0]:.0f} px off' for k, x, y in NAMED[name]))
    # b. single px of a colour that no neighbour has: red+blue over green (violet), or red far over green, in bright light; mix, cure and the shots
    def odd(v):
        c = np.clip(CAM(v), 0, None); g = cv2.medianBlur(c[..., 1].astype(np.float32), 5); lum = c.max(2)
        return (lum > .3) & (c[..., 1] < .55 * np.minimum(c[..., 0] * 1.0, 9)) & (c[..., 1] < .55 * g), (lum > .3) & (np.minimum(v[..., 0], v[..., 2]) > 1.25 * np.maximum(v[..., 1], 0)) & (np.minimum(v[..., 0], v[..., 2]) > .15)
    res = {k: odd(v) for k, v in (('cure', cure), ('on', on), ('mix', mix))}; print('  violet px in bright light: ' + ', '.join(f'{k} {int(v[1].sum())}' for k, v in res.items()) + ' | in the mask: ' + ', '.join(f'{k} {int((v[1] & (m > .5)).sum())}' for k, v in res.items()) + ' | sudden red px in the mask: ' + ', '.join(f'{k} {int((v[0] & (m > .5)).sum())}' for k, v in res.items()))
    q = blur((res['mix'][1] & ~res['cure'][1]).astype(np.float32), 3); at = []
    for _ in range(6):
        a, b = np.unravel_index(q.argmax(), q.shape); at.append((int(b + x0), int(a + y0), round(float(q[a, b] * 56), 1))); q[max(a - 25, 0):a + 25, max(b - 25, 0):b + 25] = 0
    print('   most new violet:', at)
    # c. smeared glints of the cure, by the SHOTS: pieces of the glints of the two shots' cell where the cure lies far off and `on` near; taken or missed
    d = np.load(R / f'out/pairs-{name}.npz'); g = Grid(name, 300); bend = J._steady(w); real = None; P = np.full((h, wd), np.nan, np.float32); g512 = Grid(name, 512); ok = (d['best'] > .5) & (d['alike'] > .85)
    for k in np.flatnonzero(ok):
        y, x = g512.Y[k] - y0 - 20, g512.X[k] - x0 - 20
        if 0 <= y and y + 40 <= h and 0 <= x and x + 40 <= wd: P[y:y + 40, x:x + 40] = ((d['p_a'][k] + d['p_b'][k]) / 2)[12:52, 12:52]
    s = np.isfinite(P); P0 = np.nan_to_num(P); E = {k: np.sqrt(blur(np.where(s, (bend(np.maximum(CAM(v)[..., 1] * 14848, 0)) - P0) ** 2, 0), 2)) for k, v in (('cure', cure), ('on', on))}
    for lim in (12, 25):
        bad = s & (E['cure'] > lim) & (E['on'] < .5 * E['cure']); nn, lab, st, mid = cv2.connectedComponentsWithStats(cv2.dilate(bad.astype(np.uint8), np.ones((5, 5), np.uint8))); ks = [k for k in range(1, nn) if st[k, 4] >= 60]; share = [float(m[lab == k].mean()) for k in ks]
        lost = [(int(mid[k][0] + x0), int(mid[k][1] + y0), int(st[k, 4])) for k, q_ in sorted(zip(ks, share), key=lambda v: -st[v[0], 4]) if q_ < .1]
        print(f'  smears in the judged cells ({s.mean():.0%} of the place), the cure off by over {lim} noises and `on` by under half of that: {len(ks)} pieces; taken (over half covered) {sum(q_ > .5 for q_ in share)}, in part {sum(.1 <= q_ <= .5 for q_ in share)}, missed {len(lost)}: {lost[:7]}')
