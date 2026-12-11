"""Review of p4-proto, question 5: do member positions vary across the field (rotation, scale, shear)?
Per group and member 2-4: fit d_k(tile) = a + J (p - pbar) over the 14 textured tiles (per-tile binned phase
correlation from the lane's results/positions.json, or per-tile model fits from a fitted/ dir).
Reports the gradient terms, rotation (antisymmetric part), the residual scatter, and the extrapolated change
from the tiles' centroid to the frame's corners (active area about 6336 x 9504 photosites).
"""
import json
import pathlib
import sys

import numpy as np

src = sys.argv[1]
tiles = json.load(open(sys.argv[2]))['tiles']
if src.endswith('.json'):
    d = json.load(open(src))
    tex = d['tex']
    P = np.array([[r['raw'] for r in g['tiles']] for g in d['groups']])        # (30, 14, 4, 2)
else:
    tex = [t for t, k in enumerate(json.load(open(sys.argv[2]))['kind']) if k == 'textured']
    P = np.array([np.load(pathlib.Path(src) / ('g%02d-d.npy' % g))[tex] for g in range(30)])
# tile centre in photosites of the active area (tile corner + 192 of the 384 crop)
C = np.array([[tiles[t][0] + 192.0, tiles[t][1] + 192.0] for t in tex])
cbar = C.mean(0)
X = np.hstack([np.ones((len(tex), 1)), (C - cbar) / 1000.0])           # per 1000 photosites
H, W = 6336, 9504
corners = np.array([[0, 0], [0, W], [H, 0], [H, W]], float)
print('tile centroid', cbar.round(0), 'tile span y', C[:, 0].min(), C[:, 0].max(), 'x', C[:, 1].min(), C[:, 1].max())
rows = []
for g in range(P.shape[0]):
    for k in (1, 2, 3):
        Y = P[g, :, k, :]                                               # (14, 2)
        coef, *_ = np.linalg.lstsq(X, Y, rcond=None)                    # (3, 2): a; d/dy; d/dx
        res = Y - X @ coef
        J = coef[1:].T                                                  # J[i, j] = d d_i / d p_j, per 1000 px
        rot = 0.5 * (J[0, 1] - J[1, 0])                                 # d dy/dx - d dx/dy
        scale = 0.5 * (J[0, 0] + J[1, 1])
        ext = (corners - cbar) / 1000.0 @ J.T                           # change at the corners, photosites
        rows.append(dict(g=g, k=k + 1, J=J, rot=rot, scale=scale, res=np.sqrt((res ** 2).mean(0)), corner=np.abs(ext).max(),
                         tiles_range=np.ptp(Y, 0)))
J = np.array([r['J'] for r in rows])
rot = np.array([r['rot'] for r in rows])
sc = np.array([r['scale'] for r in rows])
res = np.array([r['res'] for r in rows])
cor = np.array([r['corner'] for r in rows])
rng = np.array([r['tiles_range'] for r in rows])
print('per member-group fits: %d' % len(rows))
print('gradient terms, photosite per 1000 photosites: median |J| [[dy/dy, dy/dx],[dx/dy, dx/dx]]', np.median(np.abs(J), 0).round(4).tolist(),
      ' 90th pct', np.percentile(np.abs(J), 90, 0).round(4).tolist())
print('rotation (antisym), per 1000: median %.4f, rms %.4f, max |.| %.4f' % (np.median(rot), np.sqrt((rot ** 2).mean()), np.abs(rot).max()))
print('scale (sym trace/2), per 1000: median %.4f, rms %.4f, max |.| %.4f' % (np.median(sc), np.sqrt((sc ** 2).mean()), np.abs(sc).max()))
print('residual about the affine fit, rms (y, x): median %s  max %s' % (np.median(res, 0).round(4).tolist(), res.max(0).round(4).tolist()))
print('range over the 14 tiles (y, x): median %s, max %s' % (np.median(rng, 0).round(3).tolist(), rng.max(0).round(3).tolist()))
print('extrapolated largest change at a frame corner from the tile centroid: median %.3f, 90th %.3f, max %.3f photosite' % (
    np.median(cor), np.percentile(cor, 90), cor.max()))
# significance: is the gradient larger than its own fit error? bootstrap-free estimate: sigma_J = res_rms / sqrt(sum x^2)
sx = np.sqrt(((C - cbar) / 1000.0) ** 2).sum(0) ** 0.5
for r in sorted(rows, key=lambda r: -r['corner'])[:8]:
    print('  g%02d m%d corner change %.3f  J %s  resid %s' % (r['g'], r['k'], r['corner'], r['J'].round(4).tolist(), r['res'].round(4).tolist()))
# per member, mean over groups (systematic field term common to every group)
for k in (2, 3, 4):
    Jk = np.array([r['J'] for r in rows if r['k'] == k])
    print('member %d: mean J over groups %s, sd %s' % (k, Jk.mean(0).round(4).tolist(), Jk.std(0).round(4).tolist()))
