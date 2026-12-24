"""Does the computed light belong to this animal? The beetle's own two lamps, put back by the same shine() that puts a chosen light.

    python check.py      -> check.json, check.jpg

The two lamp directions are the only two numbers pairs fitted (each from the place of one reflection). Then: how well the computed light finds the captured light on the
shell (rank correlation on cells; and the area under the curve for the brightest 2 %), with the form turned head to tail, turned left to right and moved by 40 cells as
controls. Also the exact-black count of the ground."""
import json
import sys

import numpy as np
from scipy import ndimage as nd

import jewel as J
import light as lt
from form import way
from kit import OUT, Y, cv2, row, save, show, small
from scene import Scene

s = Scene('st', lam=30.0, seam='smooth' not in sys.argv)
m = nd.binary_erosion(s.m, iterations=4)
L = cv2.resize((s.light @ Y).astype(np.float32), s.m.shape[::-1], interpolation=cv2.INTER_AREA)
L = nd.gaussian_filter(L, 1.5)
sh = cv2.resize(J.shell(s)[..., 0].astype(np.float32), s.m.shape[::-1], interpolation=cv2.INTER_AREA) > .5
yy, xx = np.mgrid[:L.shape[0], :L.shape[1]]
case = m & sh & (yy > 262)                       # the wing cases (rows by hand)
n = lt.calm(s.F, 6.0)


def light(n, p, lobe=7.0):
    r = lt.mirror(n)
    return sum(np.exp((np.clip(r @ way(*p[2 * i:2 * i + 2]), -1, 1) - 1) / np.radians(lobe) ** 2) for i in range(len(p) // 2))


def lamp(q):
    """The direction that lights this reflection's place: brightest place of the half, its facing, mirrored."""
    w = np.where(q, np.maximum(L - np.percentile(L[q], 99), 0), 0)
    d = (w[..., None] * lt.mirror(n)).sum((0, 1))
    d /= np.linalg.norm(d)
    return [float(np.degrees(np.arccos(d[2]))), float(np.degrees(np.arctan2(-d[1], d[0])))]


p = lamp(case & (xx < 208)) + lamp(case & (xx >= 208))
print('lamps zenith, azimuth', np.round(p, 1))


def auc(v, q, b):
    a = np.argsort(np.argsort(v[q])) / q.sum()
    b = b[q]
    k = b.sum()
    return float((a[b].sum() - k * k / q.sum() / 2) / (k * (1 - k / q.sum())))


def rank(a, b):
    f = lambda v: np.argsort(np.argsort(v)).astype(float)      # noqa: E731
    return float(np.corrcoef(f(a), f(b))[0, 1])


neck = m & sh & (yy < 245)                       # the shield behind the head: it had no part in finding the lamps
ntop = neck & (L > np.percentile(L[neck], 98))
top = case & (L > np.percentile(L[case], 98))
res = dict(lamps=p)
for name, f in dict(as_it_is=n, head_to_tail=n[::-1] * [1, -1, 1], left_to_right=n[:, ::-1] * [-1, 1, 1], moved_40_cells=np.roll(n, (40, 40), (0, 1))).items():
    v = light(f, p)
    res[name] = dict(auc=auc(v, case, top), rank=rank(v[case], L[case]), neck_auc=auc(v, neck, ntop), neck_rank=rank(v[neck], L[neck]))
    print(name, res[name])
# the same shine() in the picture: two small lamps at those places
E = J.glow(p[0], p[1], 3, 5) + J.glow(p[2], p[3], 3, 4)
k = s.matte()
own = s.shine(E, lobe=5, s=6, grain=0, law=J.COLOUR) * 2 ** np.clip(s.grain() * .8, -3, 2.4)[..., None] * J.shell(s) * k
own *= np.percentile((s.light @ Y)[::4, ::4], 99.7) / np.percentile((own @ Y)[::4, ::4], 99.7)
save(f'{OUT}/check.jpg', row([small(show(q, J.EV), 1188) for q in (s.light * k, own)]))
c = J.arms(s, ['quiet'])['quiet']
g = ~nd.binary_dilation(s.m, iterations=3)
g = cv2.resize(g.astype(np.uint8), s.shape[::-1], interpolation=cv2.INTER_NEAREST) > 0
res['ground pixels over 0'] = dict(captured_no_key=int((show(s.light, J.EV)[g] * 255 + .5 >= 1).any(-1).sum()), captured_keyed=int(((s.light * k)[g] > 0).any(-1).sum()),
                                   quiet=int((c[g] > 0).any(-1).sum()), of=int(g.sum()))
print(res['ground pixels over 0'])
json.dump(res, open('check.json', 'w'), indent=1)
