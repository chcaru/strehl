"""No finish at all: the fallen lights in the merge, the mend and the planes themselves, root of the light in the camera's colours. Height over the ring at the place (within 1.6 px),
the planes as the middle of three. A real light that the mend holds lower than its own best plane near the mend (6 planes about its shot) would show here."""
from base import *
yy, xx = np.mgrid[-15:16, -15:16]; rr = np.hypot(yy, xx); ring = (rr > 2.8) & (rr < 5.6); M = {(r['x'], r['y']): r for r in json.loads((O / 'match.json').read_text())}; out = []
def h(p, dy=0, dx=0): m = cv2.GaussianBlur(np.sqrt(np.maximum(p, 0)).max(2), (0, 0), .5); r = np.hypot(yy - dy, xx - dx); return float(m[r < 1.6].max() - np.median(m[(r > 2.8) & (r < 5.6)]))
for n in WINDOWS:
    q = np.load(A / f'out/mends-{n}-chosen.npz'); light, laid = q['light'], q['laid']; base_ = np.load(A / f'out/base-{n}.npy', mmap_mode='r'); x0, y0 = CORNER[n]; z = np.load(O / f'planes-{n}.npz'); V = z['light']
    for (x, y, _), v in zip(z['at'].tolist(), V):
        r = M[x, y]
        if r['window'] != n: continue
        s = np.s_[y - y0 - 15:y - y0 + 16, x - x0 - 15:x - x0 + 16]; b, m = np.array(base_[s]), light[s]; k0 = r['its shot']; ks = range(max(k0 - 6, 1), min(k0 + 7, len(v) - 1)); p = np.array([h(np.median(v[k - 1:k + 2], 0)) for k in ks]); noise = float(np.std([h(np.median(v[k0 - 1:k0 + 2], 0), int(dy), int(dx)) for dy, dx in np.random.default_rng(1).integers(-6, 7, (30, 2))]))
        out.append((x, y, n, h(b), h(m), float(p[6 if len(p) == 13 else len(p) // 2]), float(p.max()), list(ks)[int(p.argmax())], k0, r['hat']))
b, m, p0, pm = (np.array([o[i] for o in out]) for i in (3, 4, 5, 6)); print(len(out), 'lights; in root units, middles: merge', np.median(b).round(2), 'mend', np.median(m).round(2), "the mend's shots", np.median(p0).round(2))
low = [o for o in out if o[4] < .8 * o[3] and o[5] > 1.25 * max(o[4], .1) and o[5] > 1.5]; print('lower than the merge of today by a fifth, and than the shots of the mend by a fifth:', len(low))
for o in low: print(o[:2], o[2], 'merge %.1f mend %.1f shots %.1f best near %.1f at %d (shot %d)' % (*o[3:7], o[7], o[8]), o[9])
print('the known ones:'); [print(o[:2], 'merge %.1f mend %.1f shots %.1f best near %.1f at %d (shot %d)' % (*o[3:7], o[7], o[8]), o[9]) for o in out if o[:2] in ((4035, 2605), (3670, 2620), (2083, 3627), (3412, 2666), (4259, 5323), (3937, 2672), (4332, 5177), (3325, 1846), (4284, 4691), (4125, 5310), (2114, 3456))]
