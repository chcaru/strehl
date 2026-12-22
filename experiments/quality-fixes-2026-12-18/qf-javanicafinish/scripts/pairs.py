"""qf-closeupp0: the owner's pairs (rule 57), the close-up against the published weevil.

    python -I pairs.py control <published full-size HDR avif> <published Web avif> <out txt>
    python -I pairs.py pairs   <close HDR avif> <published HDR avif> <detail.json with M_close_to_wide> <out dir>
                               <cx,cy> [<cx,cy> ...]          (centres in close-up pixels)

Both full-size HDR files (AVIF, Rec.2020, PQ) are decoded to light in nits. Web size is made here as the owner's preset
makes it: Mitchell to a long edge of 2,546, then the preset's output sharpening (amount 0.5, sigma 0.8 px, threshold
0.016 on PQ-coded luminance). `control` makes the published Web file from the published HDR file this way and compares
it with the owner's own published Web file: the route must agree before a pair made with it means anything.

Pairs, every panel through one display transform (Rec.2020 to sRGB, white at 203 nits, the export's reference white, clipped, sRGB coded):
  web-frame    the whole close-up frame at Web size beside the published picture cropped to that frame, at Web size
               (overview, reduced to 640 px wide: orientation only)
  web-<n>      400 px of those two Web pictures round each centre, unresampled
  native-<n>   400 px of the close-up as it is, and the published picture RESAMPLED (Lanczos) to that scale
  hdr-<n>      400 px of each full-size HDR export as it is, round the same point of the animal: the published one
               shows m times more of the animal
"""
import json
import pathlib
import sys

import cv2
import imagecodecs
import numpy as np
from PIL import Image, ImageDraw

M709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]], np.float32)
LUM = np.array([0.2627, 0.6780, 0.0593], np.float32)
m1, m2, c1, c2, c3 = 2610 / 16384, 2523 / 4096 * 128, 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32


def pq_dec(v):
    p = np.power(np.clip(v, 0, 1), 1 / m2)
    return 10000 * np.power(np.maximum(p - c1, 0) / (c2 - c3 * p), 1 / m1)


def pq_enc(y):
    p = np.power(np.clip(y, 0, None) / 10000, m1)
    return np.power((c1 + c2 * p) / (1 + c3 * p), m2)


def load(path):
    a = imagecodecs.avif_decode(pathlib.Path(path).read_bytes())
    lut = pq_dec(np.arange(1024) / 1023.0).astype(np.float32)
    return lut[a]


def mitchell(n_in, n_out):
    """Weights and first taps of one axis, pixel centres, filter widened by the reduction."""
    s = n_in / n_out
    w = max(s, 1.0)
    k = int(np.ceil(4 * w)) + 1
    c = (np.arange(n_out) + 0.5) * s - 0.5
    first = np.ceil(c - 2 * w).astype(int)
    x = np.abs((first[:, None] + np.arange(k)[None] - c[:, None]) / w)
    B = C = 1 / 3
    f = np.where(x < 1, (12 - 9 * B - 6 * C) * x ** 3 + (-18 + 12 * B + 6 * C) * x ** 2 + 6 - 2 * B,
                 np.where(x < 2, (-B - 6 * C) * x ** 3 + (6 * B + 30 * C) * x ** 2 + (-12 * B - 48 * C) * x + 8 * B + 24 * C, 0))
    f = f / f.sum(1, keepdims=True)
    return f.astype(np.float32), np.clip(first[:, None] + np.arange(k)[None], 0, n_in - 1)


def resize(a, w, h):
    f, i = mitchell(a.shape[0], h)
    r = np.empty((h, a.shape[1], 3), np.float32)
    for y in range(h):
        r[y] = np.einsum('k,kxc->xc', f[y], a[i[y]])
    f, i = mitchell(a.shape[1], w)
    out = np.empty((h, w, 3), np.float32)
    for x in range(w):
        out[:, x] = np.einsum('k,ykc->yc', f[x], r[:, i[x]])
    return np.maximum(out, 0)


def sharpen(a):
    y = a @ LUM
    l = pq_enc(y).astype(np.float32)
    d = l - cv2.GaussianBlur(l, (7, 7), 0.8, borderType=cv2.BORDER_REPLICATE)
    cored = np.sign(d) * np.maximum(np.abs(d) - 0.016, 0)
    g = np.where((cored != 0) & (y > 1e-6), np.clip(pq_dec(l + 0.5 * cored) / np.maximum(y, 1e-6), 0.5, 2), 1)
    return a * g[..., None].astype(np.float32)


def show(a):
    v = np.clip(a / 203.0 @ M709.T, 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)
    return Image.fromarray((v * 255 + 0.5).astype(np.uint8))


def side(a, b, la, lb, path):
    w = max(a.width, 200) + 6 + max(b.width, 200)
    im = Image.new('RGB', (w, a.height + 18), (0, 0, 0))
    im.paste(a, (0, 18))
    im.paste(b, (a.width + 6, 18))
    d = ImageDraw.Draw(im)
    d.text((3, 3), la, fill=(255, 255, 255))
    d.text((a.width + 9, 3), lb, fill=(255, 255, 255))
    im.save(path)


def moved(a, o, d, n=400):
    x0, y0 = int(round(o[0] + d[0])), int(round(o[1] + d[1]))
    x0, y0 = min(max(x0, 0), a.shape[1] - n), min(max(y0, 0), a.shape[0] - n)
    return a[y0:y0 + n, x0:x0 + n]


def cut(a, cx, cy, n=400):
    x0, y0 = int(round(cx - n / 2)), int(round(cy - n / 2))
    x0, y0 = min(max(x0, 0), a.shape[1] - n), min(max(y0, 0), a.shape[0] - n)
    return a[y0:y0 + n, x0:x0 + n], (x0, y0)


def local(A, B, M, cx, cy, m, n=2000):
    """Correction (published px) of the fitted similarity round one point: the animal was mounted afresh between the
    two captures, so one similarity leaves some px. Normalised correlation of the log luminance, 2,000 close px."""
    k = int(n / m)
    x0, y0 = min(max(cx - n / 2, 0), A.shape[1] - n), min(max(cy - n / 2, 0), A.shape[0] - n)
    a = cv2.resize(np.log(A[int(y0):int(y0) + n, int(x0):int(x0) + n] @ LUM + 1), (k, k), interpolation=cv2.INTER_AREA)
    pad = 40
    T = M @ np.array([[n / k, 0, int(x0) + 0.5 * n / k - 0.5 - pad * n / k], [0, n / k, int(y0) + 0.5 * n / k - 0.5 - pad * n / k], [0, 0, 1.0]])
    b = cv2.warpAffine(np.log(B @ LUM + 1), T, (k + 2 * pad, k + 2 * pad), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
    hp = [np.float32(v - cv2.GaussianBlur(v, (0, 0), 8)) for v in (a, b)]
    r = cv2.matchTemplate(hp[1], hp[0], cv2.TM_CCOEFF_NORMED)
    _, best, _, loc = cv2.minMaxLoc(r)
    r2 = r.copy()
    cv2.circle(r2, loc, 6, -1, -1)
    d = M[:, :2] @ (np.array(loc, float) - pad) * (n / k)
    C = M.copy()
    C[:, 2] += d
    return C, dict(shift_published_px=[round(float(v), 2) for v in d], correlation=round(best, 3), next_best=round(float(r2.max()), 3))


def control(hdr, web, out):
    a, b = load(hdr), load(web)
    mine = sharpen(resize(a, b.shape[1], b.shape[0]))
    lines = []
    for name, x in (('this route', mine), ('this route without the sharpening', resize(a, b.shape[1], b.shape[0])),
                    ('failing input: this route moved by one pixel', np.roll(mine, 1, 1))):
        d = np.abs(pq_enc(x @ LUM) - pq_enc(b @ LUM))[(b @ LUM) > 2]
        lines.append('%-50s PQ luminance difference on lit pixels: median %.5f, 99th percentile %.5f' % (name, np.median(d), np.percentile(d, 99)))
    print('\n'.join(lines))
    pathlib.Path(out).write_text('\n'.join(lines) + '\n', newline='\n')


def pairs(close, pub, detail, out, *centres):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    M = np.asarray(json.loads(pathlib.Path(detail).read_text())['M_close_to_wide'], np.float64)
    m = 1 / abs(np.linalg.det(M[:, :2])) ** 0.5
    A, B = load(close), load(pub)
    H, W = A.shape[:2]
    rec = {'m': m, 'close': close, 'published': pub, 'crops': []}
    # the published picture on the close-up's frame at its own sampling (rotation and the crop only), then to Web size
    fw, fh = int(round(W / m)), int(round(H / m))
    S = np.diag([W / fw, H / fh, 1.0])
    S[0, 2], S[1, 2] = 0.5 * W / fw - 0.5, 0.5 * H / fh - 0.5
    N = M @ S
    crop = np.maximum(cv2.warpAffine(B, N, (fw, fh), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP), 0)
    ww, wh = 2546, int(round(2546 * H / W))
    wa, wb = sharpen(resize(A, ww, wh)), sharpen(resize(crop, ww, wh))
    rec['web'] = dict(close_reduced=W / ww, published_reduced=fw / ww, published_crop=[fw, fh])
    side(show(cv2.resize(wa, (640, 640 * wh // ww), interpolation=cv2.INTER_AREA)),
         show(cv2.resize(wb, (640, 640 * wh // ww), interpolation=cv2.INTER_AREA)),
         'close-up, whole frame (overview)', 'published weevil, same frame (overview)', out / 'web-frame.png')
    show(wa).save(out / 'web-whole-closeup.png')            # the two Web-size pictures themselves
    show(wb).save(out / 'web-whole-published.png')
    for n, c in enumerate(centres):
        cx, cy = (float(v) for v in c.split(','))
        Mc, how = local(A, B, M, cx, cy, m)
        d = np.linalg.solve(M[:, :2], Mc[:, 2] - M[:, 2]) * ww / W      # the same correction in Web px
        a, o1 = cut(wa, cx * ww / W, cy * wh / H)
        side(show(a), show(moved(wb, o1, d)), 'close-up, Web size', 'published weevil cropped to that frame, Web size', out / ('web-%d.png' % n))
        a, o2 = cut(A, cx, cy)
        T = Mc @ np.array([[1, 0, o2[0]], [0, 1, o2[1]], [0, 0, 1.0]])
        b = np.maximum(cv2.warpAffine(B, T, (400, 400), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP), 0)
        side(show(a), show(b), 'close-up, native', 'published weevil, RESAMPLED x%.2f to that scale' % m, out / ('native-%d.png' % n))
        q = Mc @ np.array([o2[0] + 199.5, o2[1] + 199.5, 1.0])
        b, o3 = cut(B, q[0] + 0.5, q[1] + 0.5)
        side(show(a), show(b), 'close-up, HDR export as it is', 'published weevil, HDR export as it is', out / ('hdr-%d.png' % n))
        rec['crops'].append(dict(n=n, centre=[cx, cy], web_origin=o1, native_origin=o2, published_origin=o3, size=400, local=how))
    (out / 'pairs.json').write_text(json.dumps(rec, indent=1) + '\n', newline='\n')
    print(json.dumps(rec))


if __name__ == '__main__':
    dict(control=control, pairs=pairs)[sys.argv[1]](*sys.argv[2:])
