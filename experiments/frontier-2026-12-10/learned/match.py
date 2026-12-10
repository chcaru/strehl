"""Bring a picture to the engine's restored spectrum with a LINEAR, radial filter: the "matched delivered
spectrum" arm.

  python match.py <gain.json> <in picture> <out.npy> [--stratum body]

gain.json comes from  score2.py gain.json --train --x fold-odd --y fold-even --est def=def-odd : its
`ring_kept` of `def` is cross(restored odd, fold even) / cross(fold odd, fold even) per 0.02 cy/px ring, the
amplitude gain the engine's restoration applied (measured against the independent half, so noise does not
inflate it; TRAIN blocks). The gain is interpolated over radius (1 below the first ring, held above 0.5),
and applied to every channel by FFT of the whole picture.
This is the linear equivalent of "restore after the network"; the engine's own restoration also gates on
noise and carries glints, which a radial filter does not.
"""
import argparse
import json

import numpy as np
import torch

import lib

ap = argparse.ArgumentParser()
ap.add_argument('gain')
ap.add_argument('src')
ap.add_argument('out')
ap.add_argument('--stratum', default='body')
a = ap.parse_args()
r = json.load(open(a.gain))
g = np.array(r['strata'][a.stratum]['est']['def']['ring_kept'])
c = 0.5 * (lib.RING_EDGES[:-1] + lib.RING_EDGES[1:])
print('gain by ring:', ' '.join('%.2f' % v for v in g))
x = lib.to_t(lib.load(a.src))
_, H, W = x.shape
fy = torch.fft.fftfreq(H, device=x.device)[:, None]
fx = torch.fft.rfftfreq(W, device=x.device)[None, :]
fr = torch.hypot(fy, fx).cpu().numpy()
G = torch.from_numpy(np.interp(fr, np.concatenate([[0.0, 0.02], c]), np.concatenate([[1.0, 1.0], g])).astype(np.float32)).to(x.device)
out = torch.empty_like(x)
for ch in range(3):
    out[ch] = torch.fft.irfft2(torch.fft.rfft2(x[ch]) * G, s=(H, W))
np.save(a.out, lib.to_n(out))
print('wrote', a.out)
