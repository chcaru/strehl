"""Night 6 analysis: a native crop set, a still block against the probe's blocks at two times after the stop.

  python n6_crop.py <settle.json> <out dir>

A: P5 (15.2 min after the stop, still), group 1, member 1: the reference.
B: P4 (13.2 min), group 1, member 1: the first frame of a capture started 13 minutes after the stop.
C: P2 (9.2 to 10.1 min), the member-1 frame whose Qa (against tonight's late blocks) is nearest P2's median.
D: the deepest smear of P1 and P2 (lowest Qa, any member).
Window by rule on A alone, before B and C were looked at: on A's first green lattice, black subtracted, the 400 x 400
window (200 px steps, 100 px from the edges, no site at or above 98 % of white) with the most detail along y (mean
square of the vertical difference of a Gaussian 1-px-smoothed image less a 6-px one). B and C are cut at the same
window moved by their integer shift against A (band-pass cross-correlation of a 1024 px region around the window).
One display transform for all three: linear over A's 99.9th percentile in the window, clipped, the sRGB curve.
Written: `crop-<name>.png` (native, the three side by side, 8 px gaps), `crop-<name>-2x.png` (nearest-neighbour 2x,
for viewing only) and `crop-<name>.json` (frames, Qa, origins, sizes, transform).
"""
import json
import pathlib
import subprocess
import sys
import tempfile

import numpy as np
import rawpy
from PIL import Image
from scipy.ndimage import gaussian_filter
from skimage.registration import phase_cross_correlation

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import n6_common as C  # noqa: E402

settle, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
CODEC = 'C:/strehl-scratch/impl/integration/c10/strehl-raw-archive.exe'
CAPS = pathlib.Path('C:/strehl-scratch/impl/rig/caps/night6')
TMP = pathlib.Path('C:/strehl-scratch/impl/night6-analysis/tmp')
S = json.load(open(settle))


def lattice(r):
    with tempfile.TemporaryDirectory(dir=str(TMP)) as td:
        p = subprocess.run([CODEC, 'restore', str(CAPS / r['stack'] / r['frame']), '--output-dir', td],
                           capture_output=True, text=True)
        assert p.returncode == 0, p.stderr
        arw = next(pathlib.Path(td).glob('*.ARW'))
        with rawpy.imread(str(arw)) as raw:
            im = raw.raw_image_visible.copy()
            pat = raw.raw_pattern.copy()
            desc = raw.color_desc.decode()
            black = float(np.mean(raw.black_level_per_channel))
            white = float(raw.white_level)
        arw.unlink()
    g = [(dy, dx) for dy in range(2) for dx in range(2) if desc[pat[dy, dx]] == 'G'][0]
    return im[g[0]::2, g[1]::2].astype(np.float64) - black, white - black, g


def first(tag):
    gs = C.groups(C.rows(tag))
    k = min(gs, key=lambda k: gs[k][0]['t_ms'])
    return gs[k][0]


q = {(f['block'], f['frame']): f for f in S['frames']}
a_row, b_row = first('P5'), first('P4')
p2 = [f for f in S['frames'] if f['block'] == 'P2' and f['member'] == 1]
med = np.median([f['Qa_late'] for f in S['frames'] if f['block'] == 'P2'])
c_pick = min(p2, key=lambda f: abs(f['Qa_late'] - med))
c_row = [r for r in C.rows('P2') if r['frame'] == c_pick['frame']][0]
# D: the probe's deepest smear (lowest Qa of P1 and P2, any member; a member other than 1 sits one photosite away)
d_pick = min([f for f in S['frames'] if f['block'] in ('P1', 'P2')], key=lambda f: f['Qa_late'])
d_row = [r for r in C.rows(d_pick['block']) if r['frame'] == d_pick['frame']][0]

A, white, ph = lattice(a_row)
h, w = A.shape
hp = gaussian_filter(A, 1.0) - gaussian_filter(A, 6.0)
dy2 = np.zeros_like(A)
dy2[1:] = np.diff(hp, axis=0) ** 2
best = None
for y in range(100, h - 500, 200):
    for x in range(100, w - 500, 200):
        if (A[y:y + 400, x:x + 400] >= 0.98 * white).any():
            continue
        e = dy2[y:y + 400, x:x + 400].mean()
        if best is None or e > best[0]:
            best = (e, y, x)
_, Y, X = best
top = float(np.percentile(A[Y:Y + 400, X:X + 400], 99.9))


def bp(g):
    g = g / max(g.mean(), 1.0)
    return (gaussian_filter(g, 1.5) - gaussian_filter(g, 8.0)) * np.outer(np.hanning(g.shape[0]), np.hanning(g.shape[1]))


ry, rx = max(0, Y - 312), max(0, X - 312)
reg = A[ry:ry + 1024, rx:rx + 1024]
tiles, meta = [], []
for name, row in (('A', a_row), ('B', b_row), ('C', c_row), ('D', d_row)):
    G = A if name == 'A' else lattice(row)[0]
    if name == 'A':
        sy = sx = 0
    else:
        s, _, _ = phase_cross_correlation(bp(reg), bp(G[ry:ry + 1024, rx:rx + 1024]), upsample_factor=10)
        sy, sx = int(round(-s[0])), int(round(-s[1]))
    oy, ox = Y + sy, X + sx
    cut = G[oy:oy + 400, ox:ox + 400]
    v = np.clip(cut / top, 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
    tiles.append(v)
    f = q[(('P5', 'P4', 'P2', d_pick['block'])['ABCD'.index(name)], row['frame'])]
    meta.append(dict(panel=name, block=f['block'], frame=row['frame'], group=row['group'], member=row['member'],
                     minutes_since_stop=round(f['min_since_stop'], 2), Qa_late=round(f['Qa_late'], 4),
                     origin_yx=[oy, ox], shift_against_A=[sy, sx]))
gap = np.ones((400, 8))
strip = np.concatenate([tiles[0], gap, tiles[1], gap, tiles[2], gap, tiles[3]], 1)
name = 'P5-P4-P2-worst'
Image.fromarray((strip * 255 + 0.5).astype(np.uint8)).save(out / ('crop-%s.png' % name))
Image.fromarray((np.kron(strip, np.ones((2, 2))) * 255 + 0.5).astype(np.uint8)).save(out / ('crop-%s-2x.png' % name))
info = dict(lattice='first green site lattice (one site per 2 x 2 photosites), phase %s' % (list(ph),), size=[400, 400],
            window_rule='most y detail on A, 400 px windows at 200 px steps, no clipped site',
            transform='linear over A window 99.9th percentile (%.1f DN above black), clipped, sRGB curve' % top,
            panels=meta, P2_block_median_Qa=float(med))
(out / ('crop-%s.json' % name)).write_text(json.dumps(info, indent=1))
print(json.dumps(info, indent=1))
