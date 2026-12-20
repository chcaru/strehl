"""qf-veilseam, step 2 (rule 57): read the product's exports of today's master and the cured masters, and make the
owner's pairs.

    python -I pairs.py <desk dir> <out dir>

Inputs: <desk>/<name>-result.json (desk.py) for today, cured-plain and cured: each names its two exports, the
owner's Web preset (AVIF, Rec.2020 PQ, 10-bit, long edge 2546, Mitchell, sharpening) and HDR preset (AVIF,
Rec.2020 PQ, 10-bit, full size). Decoded with libavif (imagecodecs), which applies each file's nclx: the values
are R'G'B' PQ codes 0..1023 in Rec.2020.

Measured on the decoded exports (not the masters):
  lift     along rows 4100..4250 (master rows; the Web file read at the same places scaled by 2546/9504), at
           16, 24, 32, 48 px (master px) into the eye from the eye/bright edge (the edge found on the eye frames'
           render, as the masters were made): luminance in nits (Rec.2020 Y), median over rows; as a share of
           R, the cured export's median level 100..150 px into the eye (the stand-in's eye level)
  bright   today and cured luminance over +4..+40 px beyond the edge (median of row means), and the ratio
  holes    in the eye and step region (rows 3990..4400, columns 300..900): pixels where an export's luminance is
           under half of today's and today's is above its 20th percentile there; components and the largest
  far      pixels whose codes differ from today's anywhere farther than 64 px (master px) from the box of the
           master's changed pixels (rows 3990..4394, columns 322..806): count and largest code difference
  ground   the four 256 px corners of each export: mean nits and the share of pixels at code 0 in all channels
Pairs: for each window, one AVIF holding today's decoded codes on the left and the cured export's on the right,
an 8 px black gap (code 0), native pixels of the export, written LOSSLESS by libavif (CICP 9/16/0, 4:4:4, 10-bit:
identity matrix, so the codes are the export's own), and a PNG of the same window in one fixed display transform:
nits -> Rec.2020 linear over WHITE_NITS -> BT.709 linear (clipped) -> sRGB curve. Windows are chosen by rule from
the HDR exports before any picture is looked at (see choose()).
"""
import json
import os
import pathlib
import sys

import imagecodecs
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import tifffile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seam_lib as S  # noqa: E402

desk, outd = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
# qf-veilbuild (stage C): an optional third argument names the engine's run (e.g. v6) in place of the stand-ins;
# then 'cured' below is that run, there is no plain form, and a sixth window holds the seam at (536, 6242).
CURED = sys.argv[3] if len(sys.argv) > 3 else 'cured'
outd.mkdir(parents=True, exist_ok=True)
txt = open(outd / 'exports-measured.txt', 'w', encoding='utf-8')
M1, M2 = 2610 / 16384, 2523 / 4096 * 128
C1, C2, C3 = 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
WHITE_NITS = 20.0
R2020_TO_709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])
EYE = 'C:/strehl-scratch/impl/qf-review-depthwin/work/P41to52/master.tiff'
DX, DY = 18, -4
BOX = (3990, 4394, 322, 806)  # changed pixels of the cured masters (make_masters.py)


def say(s):
    print(s, flush=True)
    txt.write(s + '\n')


def nits(codes):
    e = np.clip(codes.astype(np.float64) / 1023.0, 0, 1)
    p = e ** (1 / M2)
    return 10000.0 * (np.maximum(p - C1, 0.0) / (C2 - C3 * p)) ** (1 / M1)


def lum(codes):
    n = nits(codes)
    return 0.2627 * n[..., 0] + 0.6780 * n[..., 1] + 0.0593 * n[..., 2]


def display(codes):
    lin = nits(codes) / WHITE_NITS
    v = np.clip(lin @ R2020_TO_709.T, 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
    return (v * 255 + 0.5).astype(np.uint8)


def exports(name):
    r = json.loads((desk / ('%s-result.json' % name)).read_text(encoding='utf-8'))
    got = {}
    for x in r['exports']:
        p = x['path']
        kind = 'Web' if 'Web' in os.path.basename(p) else 'HDR' if 'HDR' in os.path.basename(p) else None
        if kind:
            got[kind] = p
    return got


names = ('today', 'cured-plain', 'cured') if CURED == 'cured' else ('today', CURED)
files = {n: exports(n) for n in names}
dec = {}
for n in names:
    for kind, p in files[n].items():
        a = imagecodecs.avif_decode(open(p, 'rb').read())
        dec[(n, kind)] = a
        say('%s %s: %s %dx%d %s max code %d' % (n, kind, os.path.basename(p), a.shape[1], a.shape[0], a.dtype,
                                               int(a.max())))

# the eye/bright edge per row, from the eye frames' render (as make_masters.py)
em = tifffile.memmap(EYE, mode='r')
rows_all = np.arange(4060, 4321)
el = np.asarray(em[4060 + DY:4321 + DY, DX:DX + 1400, :3], dtype=np.float64) @ np.array([0.2126, 0.7152, 0.0722])
edges = S.row_edges(el, np.arange(len(rows_all)), 700, 800)
edge_of = dict(zip(rows_all, edges))
ROWS = np.arange(4100, 4251)
DS = (8, 16, 24, 32, 48, 64, 96)

for kind in ('HDR', 'Web'):
    if ('today', kind) not in dec:
        continue
    s = dec[('today', kind)].shape[1] / 9504.0
    L = {n: lum(dec[(n, kind)]) for n in names if (n, kind) in dec}
    say('-- %s export (scale %.5f of master px)' % (kind, s))

    def at(img, r, c):
        return img[int(round(r * s)), int(round(c * s))]

    def band(img, r, lo, hi):
        return np.mean([at(img, r, edge_of[r] - d) for d in range(lo, hi + 1)])

    # one statistic for the profile and its reference: per row the mean over a band of distances, then the
    # median over rows (a single pixel's median against a band mean is biased by the eye's bright granules)
    ref = np.median([band(L[CURED], r, 100, 150) for r in ROWS])
    say('R (cured export, mean of 100..150 px into the eye, median over rows): %.4f nits; profile bands d-4..d+4'
        % ref)
    for n in L:
        prof = [np.median([band(L[n], r, d - 4, d + 4) for r in ROWS]) for d in DS]
        br = np.median([np.mean([at(L[n], r, edge_of[r] + d) for d in range(4, 41, 2)]) for r in ROWS])
        say('%-12s nits at %s px: %s | share of R: %s | bright +4..+40: %.3f nits' % (
            n, ','.join(map(str, DS)), ' '.join('%.4f' % v for v in prof),
            ' '.join('%+.3f' % ((v - ref) / ref) for v in prof), br))
    # holes
    y0, y1, x0, x1 = [int(round(v * s)) for v in (3990, 4400, 300, 900)]
    t = L['today'][y0:y1, x0:x1]
    p20 = np.percentile(t, 20)
    for n in L:
        if n == 'today':
            continue
        vm = (L[n][y0:y1, x0:x1] < 0.5 * t) & (t > p20)
        lbl, k = ndi.label(vm, np.ones((3, 3)))
        sizes = ndi.sum(vm, lbl, range(1, k + 1)) if k else np.array([0])
        say('%-12s holes (under half of today, today above its 20th percentile): %d px in %d components, largest %d'
            % (n, int(vm.sum()), k, int(sizes.max())))
    # far from the step
    a = dec[('today', kind)].astype(np.int32)
    far = np.ones(a.shape[:2], bool)
    m = int(round(64 * s))
    far[max(int(BOX[0] * s) - m, 0):int(BOX[1] * s) + m + 1, max(int(BOX[2] * s) - m, 0):int(BOX[3] * s) + m + 1] = False
    for n in L:
        if n == 'today':
            continue
        d = np.abs(dec[(n, kind)].astype(np.int32) - a).max(axis=2)
        ys, xs = np.nonzero((d > 0) & far)
        ext = ('rows %d..%d, columns %d..%d (master px)' % (ys.min() / s, ys.max() / s, xs.min() / s, xs.max() / s)
               if len(ys) else 'none')
        say('%-12s far from the step (outside the changed box + 64 px): %d pixels differ, largest %d codes, '
            'over %s; inside: %d differ' % (n, len(ys), int(d[far].max()), ext, int((d[~far] > 0).sum())))
    # ground corners
    for n in L:
        c = dec[(n, kind)]
        h, w = c.shape[:2]
        k = int(round(256 * s))
        parts = []
        for (yy, xx) in ((0, 0), (0, w - k), (h - k, 0), (h - k, w - k)):
            blk = c[yy:yy + k, xx:xx + k]
            parts.append('%.4f nits / %.2f zero' % (float(lum(blk).mean()), float((blk.max(axis=2) == 0).mean())))
        say('%-12s ground corners: %s' % (n, '; '.join(parts)))


def choose():
    """Windows by rule, on the HDR exports, before looking."""
    Lt, Lc = lum(dec[('today', 'HDR')]), lum(dec[(CURED, 'HDR')])
    Lp = lum(dec[('cured-plain', 'HDR')]) if CURED == 'cured' else Lc
    rem = Lt - Lc
    # the acted rows 4060..4320 split in two halves of 128 rows; the stronger (light removed 16..48 px in) first
    halves = []
    for y in (4060, 4192):
        v = np.mean([rem[r, edge_of[r] - 48:edge_of[r] - 16].mean() for r in range(y, y + 128)])
        halves.append((v, y))
    halves.sort(reverse=True)
    (v1, y1), (v2, y2) = halves
    say('light removed 16..48 px in, rows %d..%d: %.4f nits; rows %d..%d: %.4f nits' % (
        y1, y1 + 127, v1, y2, y2 + 127, v2))
    e1 = int(np.median([edge_of[r] for r in range(y1, y1 + 128)]))
    e2 = int(np.median([edge_of[r] for r in range(y2, y2 + 128)]))
    w = {'1-eye-strongest': (y1, e1 - 280, 128, 320), '2-eye-second': (y2, e2 - 280, 128, 320),
         '3-bright-side': (y1, e1 - 40, 128, 320)}
    # the largest hole of the plain form against today
    t = Lt[3990:4400, 300:900]
    vm = (Lp[3990:4400, 300:900] < 0.5 * t) & (t > np.percentile(t, 20))
    lbl, k = ndi.label(vm, np.ones((3, 3)))
    if k:
        sizes = ndi.sum(vm, lbl, range(1, k + 1))
        cy, cx = ndi.center_of_mass(vm, lbl, int(np.argmax(sizes)) + 1)
        w['4-hole'] = (int(cy) + 3990 - 100, int(cx) + 300 - 100, 200, 200)
    w['5-far'] = (3068, 4652, 200, 200)
    if CURED != 'cured':
        w['6-seam'] = (6120, 448, 200, 200)  # inside the frame at Web scale too; the seam at (536, 6242) the close-up's audit found (stage C)
    w['0-step-overview'] = (3700, 300, 900, 1200)  # Web only: about 322 x 241 Web px round the whole step
    return w


wins = choose()
say('windows (y, x, height, width) in master px, chosen by rule on the HDR exports: %s' % json.dumps(wins))
rows = []
for kind in ('HDR', 'Web'):
    if ('today', kind) not in dec:
        continue
    s = dec[('today', kind)].shape[1] / 9504.0
    for wn, (y, x, h, w) in wins.items():
        rights = [(CURED, CURED)] + ([('cured-plain', 'cured-plain')] if wn == '4-hole' and CURED == 'cured' else [])
        yy, xx, hh, ww = [int(round(v * s)) for v in (y, x, h, w)]
        if hh < 8 or ww < 8 or hh > 400 or ww > 400:
            continue
        left = dec[('today', kind)][yy:yy + hh, xx:xx + ww]
        for rn, tag in rights:
            right = dec[(rn, kind)][yy:yy + hh, xx:xx + ww]
            gap = np.zeros((hh, 8, 3), left.dtype)
            pair = np.ascontiguousarray(np.concatenate([left, gap, right], axis=1))
            base = '%s-%s-today-vs-%s-x%d-y%d-%dx%d' % (kind, wn, tag, xx, yy, ww, hh)
            enc = imagecodecs.avif_encode(pair, level=100, bitspersample=10, pixelformat='444', primaries=9,
                                          transfer=16, matrix=0)
            (outd / (base + '.avif')).write_bytes(enc)
            back = imagecodecs.avif_decode(enc)
            exact = bool(np.array_equal(back, pair))
            Image.fromarray(display(pair)).save(outd / (base + '.png'))
            dl = lum(right).mean() - lum(left).mean()
            rows.append('%s: lossless round trip %s; mean luminance today %.4f, right %.4f nits (%+.4f)' % (
                base, exact, lum(left).mean(), lum(right).mean(), dl))
for r in rows:
    say(r)
txt.close()
