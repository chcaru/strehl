"""Lane frame-blur, round 14: night 5's smear blocks and still arms in two absolute measures, plane by plane.

  python r14_abs.py <codec exe> <out.json> <night5 folder>

Night 5's two smear blocks (S-on, S-after) are 16 planes at 62 599..62 734, step 9: the first 16 planes of the still
arms A1, A2 and A3 (shot under the standing hold, 15 to 33 min after the furnace stopped). Per plane, the reference
is the still member 1 of A1 and A3 at that plane (their mean image and mean spectra). Scored against it: every
member of S-on, S-after, and of A2 (the still null, not in the reference), and the ordinary Start (`stack-...726810`,
its 8 planes are A's first 8; shot 15 min after a furnace run under a fresh hold).

1. **Qa** (the blur reviewer's absolute measure, his code imported unchanged: `rb_measure.my_measure`,
   `rb_analyse`; the rig lane's n4score.py logic): per colour plane, the 16 reference tiles with the most green
   detail (no clipped site), sqrt((Y / Y_ref) / (X / X_ref)), median over the four colour planes; theta the loss's
   direction (90 = along the sensor's y). Smeared under 0.970 (the reviewer's still line).
2. **Points** (the blur reviewer's rb_n4points.py, its functions imported unchanged): at the reference's 150
   strongest isolated bright points, the second moments of the frame (after its shift is removed) less the
   reference's: the smear's direction and length in photosites (a lower bound past about 8).

Each RAW is restored by the codec into a temporary folder, read with rawpy (`raw_image_visible` copied inside the
context) and deleted. Captures read only.
"""
import json
import pathlib
import subprocess
import sys
import tempfile

import numpy as np
import rawpy
from scipy.ndimage import binary_dilation, maximum_filter, uniform_filter

HERE = pathlib.Path(__file__).resolve()
RB = HERE.parents[2] / 'reviews' / 'frame-blur'
sys.path.insert(0, str(RB))
import rb_analyse  # noqa: E402
import rb_measure  # noqa: E402
import rb_n4points as P  # noqa: E402

COL = rb_analyse.COL
TMP = pathlib.Path('C:/strehl-scratch/impl/frame-blur/tmp')
codec, outp, root = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
STACKS = {'A1': 'stack-1797245186087-52011', 'A2': 'stack-1797246709362-52011', 'A3': 'stack-1797247185209-52011',
          'S-on': 'stack-1797247975739-52011', 'S-after': 'stack-1797248580275-52011',
          'ordinary': 'stack-1797248726810-52011'}
FOCI = [62599 + 9 * k for k in range(16)]


def read(path):
    TMP.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=str(TMP)) as td:
        out = subprocess.run([codec, 'restore', str(path), '--output-dir', td], capture_output=True, text=True)
        assert out.returncode == 0, out.stderr
        arw = next(pathlib.Path(td).glob('*.ARW'))
        with rawpy.imread(str(arw)) as r:
            img = r.raw_image_visible.copy()
            pat = r.raw_pattern.copy()
            desc = r.color_desc.decode()
            black = float(np.mean(r.black_level_per_channel))
            white = float(r.white_level)
        arw.unlink()
    m = rb_measure.my_measure(img, pat, desc, black, white)
    spec = {}
    for c in COL:
        sp, mu = m[c]['spec'].astype(np.float64), m[c]['mean'].astype(np.float64)
        noise = 64 * rb_analyse.W2 * (0.404 * np.maximum(mu, 0) + 1.78)
        spec[c] = dict(norm=(sp - noise[:, None, None]) / np.maximum(mu, 1.0)[:, None, None] ** 2, clip=m[c]['clip'])
    for dy in range(2):
        for dx in range(2):
            if desc[pat[dy, dx]] == 'G':
                g = img[dy::2, dx::2].astype(np.float32) - black
                return spec, g, 0.98 * (white - black)


def frames(name):
    folder = root / name
    ident = rb_measure.identity(folder)
    rows = [dict(name=k, **v) for k, v in ident.items() if (folder / k).exists() and v['tier'] == 'base']
    return folder, sorted(rows, key=lambda r: (r['ordinal'], r['member'] or 0))


def qa(spec, S_ref, tiles):
    Sr = np.array([spec[c]['norm'][tiles].sum(0) for c in COL])
    Yr, Xr = S_ref[:, rb_analyse.YS].sum(-1), S_ref[:, rb_analyse.XS].sum(-1)
    q = np.sqrt(np.maximum((Sr[:, rb_analyse.YS].sum(-1) / Yr) / (Sr[:, rb_analyse.XS].sum(-1) / Xr), 1e-6))
    th, _, _ = rb_analyse.direction(Sr[1] + Sr[2], S_ref[1] + S_ref[2])
    return float(np.median(q)), float(th)


rows = {k: frames(v) for k, v in STACKS.items()}
out = dict(stacks=STACKS, planes=[])
for k, focus in enumerate(FOCI):
    ref = []
    for tag in ('A1', 'A3'):
        folder, rr = rows[tag]
        r = [x for x in rr if x['focus'] == focus and x['member'] == 1][0]
        ref.append(read(folder / r['name']))
    G = np.mean([sum(s[c]['norm'][:, rb_analyse.SEL].sum(1) for c in ('G1', 'G2')) for s, _, _ in ref], 0)
    clip = np.max([np.max([s[c]['clip'] for c in COL], 0) for s, _, _ in ref], 0)
    tiles = np.argsort(-np.where(clip > 0, -np.inf, G))[:16]
    S_ref = np.mean([[s[c]['norm'][tiles].sum(0) for c in COL] for s, _, _ in ref], 0)
    M = np.mean([g for _, g, _ in ref], 0)
    top = ref[0][2]
    d = (ref[0][1] - ref[1][1]) / np.sqrt(2)
    dark = M < np.percentile(M, 25)
    noise = 1.4826 * float(np.median(np.abs(d[dark] - np.median(d[dark]))))
    clipm = binary_dilation(np.max([g for _, g, _ in ref], 0) >= top, iterations=8)
    s = uniform_filter(M, 3)
    mx = maximum_filter(s, size=25)
    h, w = M.shape
    ys, xs = np.where((s == mx) & ~clipm)
    keep = (ys >= 60) & (ys < h - 60) & (xs >= 60) & (xs < w - 60)
    cand = sorted(((float(M[y, x] - np.median(M[y - 12:y + 13, x - 12:x + 13][P.RING])), int(y), int(x))
                   for y, x in zip(ys[keep], xs[keep])), reverse=True)
    pts = [(y, x) for a, y, x in cand[:150] if a >= 25 * noise]
    ref_m = [P.moments(M, y, x) for y, x in pts]
    cM = P.centre(M)
    plane = dict(plane=k + 1, focus=focus, points=len(pts), noise=noise, frames=[])
    for tag in ('S-on', 'S-after', 'A2', 'ordinary'):
        folder, rr = rows[tag]
        for r in [x for x in rr if x['focus'] == focus]:
            spec, g, _ = read(folder / r['name'])
            q, th = qa(spec, S_ref, tiles)
            sy, sx = P.shift(P.centre(g), cM)
            iy, ix = int(round(sy)), int(round(sx))
            dd = []
            for (y, x), m0 in zip(pts, ref_m):
                m = P.moments(g, y + iy, x + ix)
                if m is not None and m0 is not None:
                    dd.append([m[0] - m0[0], m[1] - m0[1], m[2] - m0[2]])
            row = dict(stack=tag, frame=r['name'], group=r['group'], member=r['member'], t_ms=r['t_ms'], Qa=q,
                       theta=th, shift_yx=[float(sy), float(sx)], n=len(dd))
            if len(dd) >= 10:
                dxx, dyy, dxy = (float(v) for v in np.median(np.array(dd), axis=0))
                lam = np.linalg.eigvalsh(np.array([[dxx, dxy], [dxy, dyy]]))
                row.update(point_theta=float(0.5 * np.degrees(np.arctan2(2 * dxy, dxx - dyy)) % 180),
                           L_photosites=2 * float(np.sqrt(12 * max(lam[-1], 0.0))),
                           across=2 * float(np.sqrt(12 * max(lam[0], 0.0))))
            plane['frames'].append(row)
    out['planes'].append(plane)
    summ = {t: np.median([f['Qa'] for f in plane['frames'] if f['stack'] == t] or [np.nan]) for t in
            ('S-on', 'S-after', 'A2', 'ordinary')}
    print('plane %2d points %3d Qa median %s' % (k + 1, len(pts), {t: round(float(v), 3) for t, v in summ.items()}),
          flush=True)
    outp.write_text(json.dumps(out))
