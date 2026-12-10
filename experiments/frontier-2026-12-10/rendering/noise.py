"""Noise in the master against level, and what it becomes on screen under the default and the lifted view.

  python noise.py <name> <scene pickle>

Estimator: 16 x 16 blocks inside the subject; per block the rms of the finest band (I - Gaussian 1) of each
channel and of luminance (master units), and the block's mean luminance. Blocks are binned by level in half
stops; the noise at a level is the 5th percentile of the block rms there (the smoothest blocks: a floor that
texture cannot go under, so an upper bound on noise only where every block has texture). A white-noise plant
of known sigma through the same code gives the factor from band rms to sigma (the band keeps 0.79 of white
noise). Then the display: sigma in 8-bit codes = sigma_L x d(code)/dL of each chain at that level.
"""
import json, pathlib, pickle, sys
import numpy as np
from scipy import ndimage as ndi
import rl, matte, pipe

name, scp = sys.argv[1], sys.argv[2]
d = rl.SCRATCH / 'm' / name
m = rl.Master(d / 'master.tiff')
mt = matte.Matte(d / 'key-on.tiff', d / 'key-off.tiff')
S = pickle.load(open(scp, 'rb'))
rng = np.random.default_rng(2)
w = rng.normal(0, 1, (512, 512)).astype(np.float32)
keep = float((w - ndi.gaussian_filter(w, 1)).std())
print('plant: band rms of unit white noise %.3f' % keep)
B = 16
rows = []
for y0 in range(0, m.H - 1024 + 1, 1024):
    v = np.asarray(m.px[y0:y0 + 1024], np.float32)
    k = mt.rows(y0, y0 + 1024)
    y = rl.luma(v)
    hp = y - ndi.gaussian_filter(y, 1)
    hc = [v[..., c] - ndi.gaussian_filter(v[..., c], 1) for c in range(3)]
    hh, ww = 1024 // B, m.W // B
    blk = lambda a: a[:hh * B, :ww * B].reshape(hh, B, ww, B)
    lv = blk(y).mean((1, 3))
    rm = np.sqrt((blk(hp) ** 2).mean((1, 3)))
    rc = [np.sqrt((blk(h) ** 2).mean((1, 3))) for h in hc]
    kk = blk(k).min((1, 3)) > 0.99
    rows.append(np.stack([lv[kk], rm[kk], rc[0][kk], rc[1][kk], rc[2][kk]], 1))
R = np.concatenate(rows)
lv = R[:, 0]
edges = 2.0 ** np.arange(-12, 3.01, 0.5)
out = {'name': name, 'keep': keep, 'levels': []}
gainB = S['gain']
print('master level | sigma Y (master) | SNR | R G B sigma | default: placed, code, sigma codes | lifted: placed, code, sigma codes')
for lo, hi in zip(edges[:-1], edges[1:]):
    s = (lv >= lo) & (lv < hi)
    if s.sum() < 400:
        continue
    L = float(np.median(lv[s]))
    sig = np.percentile(R[s, 1], 5) / keep
    sc_ = [float(np.percentile(R[s, 2 + c], 5) / keep) for c in range(3)]

    def codes(chain, L, dL):
        a = chain(np.array([[L, L, L]], np.float32) * np.array([1.0, 1.0, 1.0], np.float32))
        b = chain(np.array([[L + dL, L + dL, L + dL]], np.float32))
        return float(rl.luma(a)[0]) * 255, float((rl.luma(b)[0] - rl.luma(a)[0]) / dL * 255)
    A = lambda u: m.display(u)
    C = lambda u: pipe.finish_lum(pipe.deveil(u + S['ped'] * 0 , np.zeros(3, np.float32), 0.0) * np.float32(gainB), 0.5, S['top'] * gainB, m.limit(), m.contrast)
    ca, sa = codes(A, L, max(sig, 1e-6))
    cc, sc2 = codes(C, max(L - float(rl.luma(S['ped'][None, :])[0]), 1e-6), max(sig, 1e-6))
    out['levels'].append({'level': L, 'sigma_y': float(sig), 'sigma_rgb': sc_, 'blocks': int(s.sum()), 'default_code': ca, 'default_sigma_codes': float(sa * sig),
                          'lifted_code': cc, 'lifted_sigma_codes': float(sc2 * sig)})
    print('  %.5f | %.2e | %5.1f | %.1e %.1e %.1e | code %5.1f sigma %.2f | code %5.1f sigma %.2f  (%d blocks)'
          % (L, sig, L / sig, sc_[0], sc_[1], sc_[2], ca, sa * sig, cc, sc2 * sig, s.sum()))
(pathlib.Path(__file__).resolve().parent / 'results' / ('noise-%s.json' % name)).write_text(json.dumps(out, indent=1))
