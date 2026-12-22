"""The union with the flake fix against the plain union: the flakes' light, what else changed, and pale patches in dark places.

    python flcompare.py <p1 master> <union> <union with the fix> <union without the 0.6 s groups> <register json, p1 to union> <out recipe> <recipe of the union>

Light is green in the masters over a disc of 3 px; the raws are pass 1's (tables/flakelight.txt). The union without the groups holds the
6 s shots alone, so at places not burnt it is the truth to compare with (all three have the same alignment); it is scaled by the median ratio on lit places.
`pale patch`: at least 40 px in one piece where the fix is over 1.5 times both the plain union and the one without groups, in light under
0.1, within 60 px of light over 0.4. Control: twenty discs of 15 px at three times the light planted at such places must be counted.
Also writes the recipe for the export: the union's, its exposure moved by the two masters' white levels, so equal light stays equal.
"""
import json
import re
import sys

import cv2
import numpy as np
import tifffile

L = np.array([.2126, .7152, .0722], np.float32)
p1, u3, fl, no, reg, out, rec = sys.argv[1:]
m = np.array(json.load(open(reg))['affine'], float)
wt = [json.loads(re.search(r'DisplayBaseline: (\{.*?\})', tifffile.TiffFile(f).pages[0].tags['ImageDescription'].value)[1])['white'] for f in (u3, fl)]
r = json.load(open(rec))
r['global']['exposure'] += float(np.log2(wt[1] / wt[0]))
json.dump(r, open(out, 'w', newline='\n'), indent=1)
print('white levels', wt, 'exposure', round(r['global']['exposure'], 4))
P1, U, F, N = (np.asarray(tifffile.memmap(f)) for f in (p1, u3, fl, no))


def disc(a, x, y):
    x, y = int(round(x)), int(round(y))
    yy, xx = np.mgrid[-3:4, -3:4]
    return float(a[y - 3:y + 4, x - 3:x + 4, 1][np.hypot(yy, xx) <= 3].mean())


print('green light: place on pass 1, 6 s raw of pass 1, 0.6 s raw x10, pass 1, plain union, with the fix, without groups')
for x, y, b, s in ((3310, 5075, .875, .875), (3265, 5030, .738, .740), (3250, 5115, .603, .595), (3260, 5170, .655, .649), (3245, 5145, .538, .539), (3290, 5050, .995, 1.176),
                   (5648, 4850, .257, .256), (2100, 1250, .407, .404), (7300, 900, .056, .056), (1100, 1720, .019, .019)):
    q = m @ [x, y, 1]
    print('  (%d, %d)  %.3f  %.3f | %.3f  %.3f  %.3f  %.3f%s' % (x, y, b, s, disc(P1, x, y), *(disc(a, *q) for a in (U, F, N)), '  burnt' if b > .99 else ''))
u, f, n = (a @ L for a in (U, F, N))
lit = u > .005
sf, sn = (float(np.median((a / u)[lit][::7])) for a in (f, n))
f, n = f / sf, n / sn
print('median ratio to the plain union on lit places: fix %.5f, without groups %.5f' % (sf, sn))
rel = np.abs(f - u) / np.maximum(u, 1e-3)
print('changed by over 1/5/20 %% of the light: %.3f %.3f %.3f %% of the frame; brighter by over 5 %%: %d px, darker: %d px' % (*(100 * (rel > t).mean() for t in (.01, .05, .2)), (f > 1.05 * u + 5e-5).sum(), (f < .95 * u - 5e-5).sum()))
g = cv2.GaussianBlur(n, (0, 0), 1)
d = cv2.distanceTransform((g < .4).astype(np.uint8), cv2.DIST_L2, 5)
for lo, hi in ((0, 0), (.5, 2), (2, 4), (4, 8), (8, 16), (16, 32), (32, 60)):
    k = (d == 0) & (n < .8) if hi == 0 else (d > lo) & (d <= hi)
    e = [np.log2(np.maximum(a[k], 1e-6) / np.maximum(n[k], 1e-6)) for a in (u, f)]
    print('  %s: light over the 6 s shots alone, 10/50/90 %% in stops: plain %.3f %.3f %.3f   fix %.3f %.3f %.3f   (%d px)' % (
        'bright, not burnt' if hi == 0 else '%g to %g px from light over 0.4' % (lo, hi), *np.percentile(e[0], (10, 50, 90)), *np.percentile(e[1], (10, 50, 90)), k.sum()))
zone = (d > 1) & (d <= 60) & (n < .1) & (n > 2e-3)


def patches(a, show=0):
    k = zone & (a > 1.5 * n) & (a > 1.5 * u)
    c, _, st, ce = cv2.connectedComponentsWithStats(k.astype(np.uint8), connectivity=8)
    big = [i for i in range(1, c) if st[i, 4] >= 40]
    for i in sorted(big, key=lambda i: -st[i, 4])[:show]:
        x, y = ce[i].astype(int)
        print('    (%d, %d) %d px: 6 s alone %.4f plain %.4f fix %.4f' % (x, y, st[i, 4], n[y, x], u[y, x], a[y, x]))
    return len(big)


print('pale patches in dark places beside bright ones:', patches(f, 15))
z = np.argwhere(zone & (cv2.boxFilter(zone.astype(np.float32), -1, (17, 17)) > .95))
t = f.copy()
for y, x in z[np.random.default_rng(0).choice(len(z), 20, replace=False)]:
    s = np.s_[max(y - 8, 0):y + 9, max(x - 8, 0):x + 9]
    q = np.hypot(*np.mgrid[-8:9, -8:9])[:t[s].shape[0], :t[s].shape[1]] <= 7.5
    t[s][q] = 3 * np.maximum(u[s], n[s])[q]
print('control, twenty planted:', patches(t))
print('the other way, the plain union judged as if it were the fix against the 6 s shots alone:', (zone & (u > 1.5 * n)).sum(), 'px over 1.5 times; the fix', (zone & (f > 1.5 * n)).sum(), 'px')
print('largest changes, 400 px windows (top left corner):')
q = cv2.boxFilter(np.where(rel > .05, np.abs(f - u), 0).astype(np.float32), -1, (400, 400))[200:-200, 200:-200].copy()
for _ in range(8):
    y, x = np.unravel_index(q.argmax(), q.shape)
    print('  (%d, %d) %.1f' % (x, y, q[y, x] * 160000))
    q[max(y - 200, 0):y + 200, max(x - 200, 0):x + 200] = 0
