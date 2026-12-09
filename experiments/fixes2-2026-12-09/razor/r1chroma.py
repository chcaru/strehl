"""R1 aperture sweeps (rig lane, reduced groups in C:/strehl-scratch/sw/rig/r1/<arm>/): the bevel's
single-exposure chroma (member 0 only: no member mixing, no pipeline) against the f-number.

  python r1chroma.py <r1 dir> <out.json> [--sigma 2]

Per arm, group and edge ROI (edge1..edge5, [top, left, 256, 320]; rois.json of the rig lane): the bevel
band 30-150 photosites right of the cutting edge; chroma rms (ln R/G, ln B/G, mask mean removed) of
member 0 reconstructed per colour by normalised convolution at sigma; the green lattice's fine energy
(focus); median green level; clipped fraction. Prediction if the colour is diffraction by the grind
marks (DERIVED, razor.md): the wavelength band one point sends into the lens narrows as the aperture
closes, so colour saturation rises with N at matched focus; sampling artefacts fall with blur.
"""
import argparse
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rzlib  # noqa: E402

ROIS = {'edge1': [1072, 4994, 256, 320], 'edge2': [2272, 5658, 256, 320], 'edge3': [3472, 6324, 256, 320],
        'edge4': [4672, 6988, 256, 320], 'edge5': [5672, 7542, 256, 320]}
ARMS = ['f56a', 'f63', 'f71', 'f8', 'f11', 'f11iso', 'f56b']

ap = argparse.ArgumentParser()
ap.add_argument('r1')
ap.add_argument('out')
ap.add_argument('--sigma', type=float, default=2.0)
a = ap.parse_args()
r1 = pathlib.Path(a.r1)
rows = []
for arm in ARMS:
    groups = json.loads((r1 / arm / 'groups.json').read_text())
    for gi, g in enumerate(groups):
        f = r1 / arm / ('%04d.npz' % gi)
        if not f.exists():
            continue
        d = np.load(f)
        pattern = [list(r) for r in d['pattern']]
        for roi, (t, l, h, w) in ROIS.items():
            cfa = d['cfa0_' + roi]
            clip = d['clip_' + roi]
            mask = rzlib.bevel_mask((h - 4, w - 4), t, l)
            mask[:8] = mask[-8:] = False
            mask[:, :8] = mask[:, -8:] = False
            rgb = rzlib.single_rgb(cfa, pattern, a.sigma)
            ch = rzlib.chroma(rgb, mask)
            (gy, gx), = rzlib.parity(pattern, 'G1')
            lat = cfa[gy::2, gx::2]
            mk = rzlib.bevel_mask((h, w), t, l, crop=0)[gy::2, gx::2]
            hp = lat - ndimage.gaussian_filter(lat, 1.5)
            rows.append({'arm': arm, 'gi': gi, 'target': g['target'], 'shutter': g['shutter'], 'iso': g['iso'], 'roi': roi,
                         'chroma_rms': rzlib.chroma_rms(ch, mask),
                         'chroma_rms_a': float(np.sqrt((ch[0][mask] ** 2).mean())),
                         'chroma_rms_b': float(np.sqrt((ch[1][mask] ** 2).mean())),
                         'hp': float((hp[mk] ** 2).mean() / max(lat[mk].mean(), 1) ** 2),
                         'level_g': float(np.median(rgb[1][mask])), 'clip': float(clip[2:-2, 2:-2][mask].mean())})
pathlib.Path(a.out).write_text(json.dumps(rows, indent=0))
for arm in ARMS:
    sel = [r for r in rows if r['arm'] == arm]
    last = [r for r in sel if r['target'] >= 62756]   # the sweep's last four positions, nearest the bevel's focus
    print('%-7s chroma rms (last 4 positions, 5 edges) %.4f  hp %.4f  level %.0f  clip %.4f | all positions %.4f' % (
        arm, np.mean([r['chroma_rms'] for r in last]), np.mean([r['hp'] for r in last]),
        np.mean([r['level_g'] for r in last]), np.mean([r['clip'] for r in last]), np.mean([r['chroma_rms'] for r in sel])))
