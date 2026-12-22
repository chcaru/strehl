"""The pairs for the owner. After qf-closeupp0's pairs.py (its decoder, its Mitchell and sharpening route for the Web size,
its registration), with the real Web export on the close-up's side.

    python ownerpairs.py whole <close Web avif> <published HDR avif> <out png>
    python ownerpairs.py place <close HDR avif> <published HDR avif> <out png> <cx,cy> <size>

Left the close-up, right the published weevil turned to the same frame. One display transform on both sides: Rec.2020 to
sRGB, white at 203 nits, clipped, sRGB coded. whole: both at Web size (2,546 px wide); the published side is its crop of the
same frame, reduced as the owner's Web preset does. place: the close-up as exported, the published one enlarged 2.85 times
(Lanczos), after the local correction of the registration."""
import json, sys
sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-closeupfinish/experiments/quality-fixes-2026-12-18/qf-closeupp0/scripts')
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import pairs as P
M = np.array(json.load(open('C:/strehl-scratch/impl/wt/qf-closeupfinish/experiments/quality-fixes-2026-12-18/qf-closeupp0/tables/reg-survey-published.json'))['M_close_to_wide'])
W, H = 9504, 6336
m = 1 / abs(np.linalg.det(M[:, :2])) ** .5


def side(a, b, la, lb, path, bar=34, size=22):
    f = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', size)
    s = Image.new('RGB', (a.width + b.width + 8, a.height + bar))
    s.paste(a, (0, bar)); s.paste(b, (a.width + 8, bar)); d = ImageDraw.Draw(s)
    d.text((6, 2), la, fill=(255, 255, 255), font=f); d.text((a.width + 14, 2), lb, fill=(255, 255, 255), font=f)
    s.save(path); print(path, s.size)


kind, close, pub, out = sys.argv[1:5]
A, B = P.load(close), P.load(pub)
if kind == 'whole':
    assert A.shape == (1697, 2546, 3), A.shape
    fw, fh = int(round(W / m)), int(round(H / m))
    S = np.diag([W / fw, H / fh, 1.0]); S[0, 2], S[1, 2] = .5 * W / fw - .5, .5 * H / fh - .5
    c = np.maximum(cv2.warpAffine(B, M @ S, (fw, fh), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP), 0)
    b = P.sharpen(P.resize(c, 2546, 1697))
    side(P.show(A), P.show(b), 'New close-up, your Web size', 'Your published weevil, cropped to the same frame, Web size', out, 48, 32)
    lum = lambda v: cv2.resize(v @ P.LUM, (149, 99), interpolation=cv2.INTER_AREA)
    x, y = lum(A), lum(b); q = (x > 2) & (y > 2); e = np.log2(x[q] / y[q])
    print('light of the close-up over the published, %d cells lit in both: median %+.2f stops, of the sums %+.2f' % (q.sum(), np.median(e), np.log2(x[q].sum() / y[q].sum())))
else:
    cx, cy = (float(v) for v in sys.argv[5].split(',')); n = int(sys.argv[6])
    C, how = P.local(A, B, M, cx, cy, m)
    a, o = P.cut(A, cx, cy, n)
    b = np.maximum(cv2.warpAffine(B, C @ np.array([[1, 0, o[0]], [0, 1, o[1]], [0, 0, 1.0]]), (n, n), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP), 0)
    side(P.show(a), P.show(b), 'New close-up, full size', 'Published, enlarged 2.85 times', out, 30, 18)
    print('origin', o, 'size', n, how)
