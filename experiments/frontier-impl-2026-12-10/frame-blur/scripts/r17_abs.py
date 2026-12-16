"""Lane frame-blur, round 17: the product path's first planes against a still survey at the same focus and exposure.

  python r17_abs.py <codec exe> <out.json> <night5 folder>

Night 5's product D1 (`stack-1797247677323-52011`, 03:28, a Start that took the standing hold over, 5 s, 8 planes at
62 669..62 809 step 20) begins as the ordinary Start does: a 128-unit approach, then the first exposure about 25 ms
after the focus move. The survey arm D1 (`stack-1797245933749-52011`, 02:58, the same planes and exposure) is the
reference: per plane its member 1's spectra. Scored against it: every base member of the product D1, and of D3
(`stack-1797246949349-52011`, 03:15, the same planes and exposure; the still null). The measure is round 14's (the blur
reviewer's Qa, his code imported unchanged): detail along y against x relative to the reference, median over the four
colour planes; under 0.970 is soft; theta the direction of the loss (90 = along the sensor's y). Base groups only
(the rungs' 1.6 s groups are left out by their tier).
"""
import json
import pathlib
import subprocess
import sys
import tempfile

import numpy as np
import rawpy

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'reviews' / 'frame-blur'))
import rb_analyse  # noqa: E402
import rb_measure  # noqa: E402

COL = rb_analyse.COL
TMP = pathlib.Path('C:/strehl-scratch/impl/frame-blur/tmp')
codec, outp, root = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
STACKS = {'D1 survey': 'stack-1797245933749-52011', 'product D1': 'stack-1797247677323-52011',
          'D3': 'stack-1797246949349-52011'}


def spectra(path):
    TMP.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=str(TMP)) as td:
        r = subprocess.run([codec, 'restore', str(path), '--output-dir', td], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        arw = next(pathlib.Path(td).glob('*.ARW'))
        with rawpy.imread(str(arw)) as raw:
            img = raw.raw_image_visible.copy()
            pat = raw.raw_pattern.copy()
            desc = raw.color_desc.decode()
            black = float(np.mean(raw.black_level_per_channel))
            white = float(raw.white_level)
        arw.unlink()
    m = rb_measure.my_measure(img, pat, desc, black, white)
    out = {}
    for c in COL:
        sp, mu = m[c]['spec'].astype(np.float64), m[c]['mean'].astype(np.float64)
        noise = 64 * rb_analyse.W2 * (0.404 * np.maximum(mu, 0) + 1.78)
        out[c] = dict(norm=(sp - noise[:, None, None]) / np.maximum(mu, 1.0)[:, None, None] ** 2, clip=m[c]['clip'])
    return out


def frames(name):
    folder = root / name
    ident = rb_measure.identity(folder)
    rows = [dict(name=k, **v) for k, v in ident.items() if (folder / k).exists() and v['tier'] == 'base']
    return folder, sorted(rows, key=lambda r: (r['ordinal'], r['member'] or 0))


rows = {k: frames(v) for k, v in STACKS.items()}
foci = sorted({r['focus'] for r in rows['D1 survey'][1]})
out = dict(stacks=STACKS, planes=[])
for k, focus in enumerate(foci):
    folder, rr = rows['D1 survey']
    ref = spectra(folder / [r for r in rr if r['focus'] == focus and r['member'] == 1][0]['name'])
    G = sum(ref[c]['norm'][:, rb_analyse.SEL].sum(1) for c in ('G1', 'G2'))
    clip = np.max([ref[c]['clip'] for c in COL], 0)
    tiles = np.argsort(-np.where(clip > 0, -np.inf, G))[:16]
    S_ref = np.array([ref[c]['norm'][tiles].sum(0) for c in COL])
    plane = dict(plane=k + 1, focus=focus, frames=[])
    for tag in ('product D1', 'D3'):
        folder, rr = rows[tag]
        for r in [x for x in rr if x['focus'] == focus]:
            sp = spectra(folder / r['name'])
            Sr = np.array([sp[c]['norm'][tiles].sum(0) for c in COL])
            Yr, Xr = S_ref[:, rb_analyse.YS].sum(-1), S_ref[:, rb_analyse.XS].sum(-1)
            q = np.sqrt(np.maximum((Sr[:, rb_analyse.YS].sum(-1) / Yr) / (Sr[:, rb_analyse.XS].sum(-1) / Xr), 1e-6))
            th, _, _ = rb_analyse.direction(Sr[1] + Sr[2], S_ref[1] + S_ref[2])
            plane['frames'].append(dict(stack=tag, frame=r['name'], group=r['group'], member=r['member'],
                                        t_ms=r['t_ms'], Qa=float(np.median(q)), theta=float(th)))
    out['planes'].append(plane)
    print('plane %d focus %d: %s' % (k + 1, focus, {t: ' '.join('%.2f' % f['Qa'] for f in plane['frames'] if f['stack'] == t)
                                                    for t in ('product D1', 'D3')}), flush=True)
outp.write_text(json.dumps(out))
