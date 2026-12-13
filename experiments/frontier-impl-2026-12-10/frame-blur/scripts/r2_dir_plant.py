"""Lane frame-blur, round 2: the direction fit's own bias, on planted smears of known direction (control).

  python r2_dir_plant.py <codec exe> <dir-pairs.json>

For the three clean n1 control pairs of dir-pairs.json: the 'smeared' member's green lattice is convolved with a
box of 4 photosites (2 lattice pixels) along a known angle (90, 93 and 0 degrees; bilinear sampling of the line),
then fitted against the pair's reference member exactly as r2_dir.py does. A fit without bias returns the planted
angle; the spread over the three pairs shows what two members' different sampling does to the angle.
"""
import json
import pathlib
import sys

import numpy as np
from scipy.ndimage import shift as nd_shift

import r2_dir as rd

codec = sys.argv[1]
pairs = [p for p in json.loads(pathlib.Path(sys.argv[2]).read_text()) if p['label'].startswith('control')]
rd.TMP.mkdir(parents=True, exist_ok=True)
for pr in pairs:
    g, top = rd.plane(codec, pr['smeared'])
    gr, _ = rd.plane(codec, pr['ref'])
    sr = rd.spectra(gr, top)
    for ang in (90.0, 93.0, 0.0):
        a = np.radians(ang)
        acc = np.zeros_like(g, dtype=np.float64)
        steps = np.linspace(-1.0, 1.0, 41)          # 2 lattice pixels end to end
        for s in steps:
            acc += nd_shift(g.astype(np.float64), (s * np.sin(a), s * np.cos(a)), order=1, mode='nearest')
        gp = (acc / len(steps)).astype(np.float32)
        ss = rd.spectra(gp, top)
        strength = np.array([p[rd.SEL].sum() for p, _ in sr])
        ok = np.array([not (x[1] or y[1]) for x, y in zip(ss, sr)])
        idx = np.where(ok)[0]
        idx = idx[np.argsort(-strength[idx])][:16]
        Ps = sum(ss[i][0] for i in idx)
        Pr = sum(sr[i][0] for i in idx)
        b = rd.fit(Ps / np.maximum(Pr, 1e-30), Pr)
        print('%-36s planted %5.1f deg, 4.00 px -> fitted %6.2f [%6.2f, %6.2f], %.2f px' % (
            pr['label'], ang, b['box']['angle'], *b['box']['angle_range'], b['box']['length_px']), flush=True)
