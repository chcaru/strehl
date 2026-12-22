"""One pass against the union of the three, at the same places of the animal: counts, light and native pairs.

    python compare5.py <p1 HDR> <union HDR> <p1 master> <union master> <register json, p1 to union> <crops folder> <label of the union> [<suffix>]

Every place is given in pass 1's pixels and moved to the union by the affine map, to the nearest whole pixel; neither side is resampled.
`light` map: both luminances blurred by 24 px on every 8th pixel, union over pass 1; its spread within one smooth region would show
steps between planes of different brightness as contour bands. Control: the same with 3 % steps planted along the union's own rows.
"""
import json
import pathlib
import sys

import cv2
import numpy as np
import tifffile
from PIL import Image, ImageDraw, ImageFont

import pairs as P
import pairsheet as Q

h1, h3, m1, m3, reg, out, label = sys.argv[1:8]
suf = sys.argv[8] if len(sys.argv) > 8 else ''
a, b = Q.load(h1), Q.load(h3)
A, B = tifffile.memmap(m1), tifffile.memmap(m3)
m = np.array(json.load(open(reg))['affine'])
L709 = np.array([.2126, .7152, .0722], np.float32)


def to(x, y):
    q = m @ [x, y, 1]
    return int(round(q[0])), int(round(q[1]))


def cut(im, cx, cy, n):
    x0, y0 = min(max(cx - n // 2, 0), im.shape[1] - n), min(max(cy - n // 2, 0), im.shape[0] - n)
    return np.array(im[y0:y0 + n, x0:x0 + n]), (x0, y0)


def pair(name, cx, cy, n=400, scale=1, ev=0):
    p, o1 = cut(a, cx, cy, n)
    q, o3 = cut(b, *to(cx, cy), n)
    s = n * scale
    sheet = Image.new('RGB', (2 * s + 6, s + 22), (40, 40, 40))
    d, f = ImageDraw.Draw(sheet), ImageFont.load_default(13)
    for i, (c, t) in enumerate(((p, 'one pass, 107 planes'), (q, label))):
        im = Q.tone(c) if ev == 'tone' else P.show(c * 2 ** float(ev))
        sheet.paste(im.resize((s, s), Image.NEAREST), (i * (s + 6), 22))
        d.text((i * (s + 6) + 4, 3), t, (230, 230, 230), font=f)
    n2 = 'union%s-%s_p1-x%d-y%d_union-x%d-y%d_%dx%d_%s.png' % (suf, name, *o1, *o3, n, scale, ev if ev == 'tone' else '%dstops' % ev)
    sheet.save(pathlib.Path(out) / n2)
    print('pair', n2)


for v in (('glints', 5429, 1925), ('eye', 7680, 1080), ('eye', 7680, 1080, 400, 1, 'tone'), ('eye-middle', 7350, 1350, 400, 1, 'tone'), ('pits', 800, 1850), ('dark-body', 2600, 3700),
          ('dark-body', 2600, 3700, 400, 1, 2), ('dark-pronotum', 5000, 2900), ('dark-pronotum', 5000, 2900, 400, 1, 1), ('flakes', 3300, 5100, 400, 1, 'tone'), ('rim', 2150, 1250, 400, 1, 'tone'),
          ('red-line', 9300, 1130), ('green-line', 1358, 4950), ('antenna-edge', 8760, 5500), ('head-edge', 8000, 4300), ('facets', 7250, 1100, 100, 4)):
    pair(*v)

print('one-shot hits: brightest luminance in nits within 6 px, pass 1 and union')
for x, y in ((9024, 5575), (8439, 5021), (8329, 5396), (9051, 5108), (6268, 6058), (7214, 4694)):
    print('  (%d, %d): %.2f  %.2f' % (x, y, (cut(a, x, y, 13)[0] @ P.LUM).max(), (cut(b, *to(x, y), 13)[0] @ P.LUM).max()))

print('hot-site lines: light over the median of the ground or body beside them, in the masters (luminance x 1e6)')
for n, p0, p1, c in (('red', (9190, 1195), (9500, 1060), 0), ('green', (1260, 5000), (1455, 4901), 1)):
    for t, im, f in (('pass 1', A, lambda *v: v), ('union', B, to)):
        (x0, y0), (x1, y1) = f(*p0), f(*p1)
        k = int(np.hypot(x1 - x0, y1 - y0))
        d = np.array([(y1 - y0), -(x1 - x0)]) / k
        r = []
        for j in range(k):
            x, y = x0 + (x1 - x0) * j / k, y0 + (y1 - y0) * j / k
            r.append([im[min(max(int(round(y + d[1] * o)), 0), im.shape[0] - 1), min(max(int(round(x + d[0] * o)), 0), im.shape[1] - 1), c] for o in range(-14, 15)])
        r = np.array(r)
        e = r[:, 9:20].max(1) - np.median(r, 1)
        s = e > .35 * np.percentile(e, 95)
        dots = int((np.diff(np.r_[0, s.astype(int)]) == 1).sum())
        print('  %s, %s: sum along the line %.0f, 95 %% of the peaks %.0f, separate dots over a third of that %d, share of the line lit %.2f' % (n, t, 1e6 * e.sum(), 1e6 * np.percentile(e, 95), dots, s.mean()))

print('flakes: green in the masters (disc of 3 px), pass 1 and union; the 6 s raw of pass 1 for comparison')
for x, y, raw in ((3310, 5075, .875), (3265, 5030, .738), (3250, 5115, .603), (3260, 5170, .655), (3245, 5145, .538), (7300, 900, .056)):
    u, v = to(x, y)
    print('  (%d, %d): raw %.3f  pass 1 %.3f  union %.3f' % (x, y, raw, A[y - 3:y + 4, x - 3:x + 4, 1].mean(), B[v - 3:v + 4, u - 3:u + 4, 1].mean()))

ya, yb = (np.asarray(im) @ P.LUM for im in (a, b))
w = cv2.warpAffine(yb.astype(np.float32), m, (ya.shape[1], ya.shape[0]), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=np.nan)
ga, gb = (cv2.GaussianBlur(np.minimum(v, 30), (0, 0), 24)[::8, ::8] for v in (ya.astype(np.float32), np.nan_to_num(w)))
ok = (ga > .3)
r = np.where(ok, np.log2(np.maximum(gb, 1e-6) / np.maximum(ga, 1e-6)), 0)
print('light of the union over pass 1, blurred by 24 px: median %.3f stops, 10 to 90 %% %.3f to %.3f' % (np.median(r[ok]), *np.percentile(r[ok], (10, 90))))
fine = r - cv2.GaussianBlur(r.astype(np.float32), (0, 0), 25)
print('  after removing changes wider than 200 px: deviation %.4f stops (%.2f %%)' % (1.4826 * np.median(np.abs(fine[ok])), 100 * (2 ** (1.4826 * np.median(np.abs(fine[ok]))) - 1)))
Image.fromarray(np.where(ok, np.clip(128 + r * 127 / .3, 0, 255), 0).astype(np.uint8)).save(pathlib.Path(out).parent.parent / ('ratio%s.png' % suf) if False else 'C:/strehl-scratch/impl/qf-javanicafinish/work/ratio%s.png' % suf)
