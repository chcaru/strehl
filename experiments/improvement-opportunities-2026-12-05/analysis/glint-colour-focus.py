"""Does a glint's colour predict how far its red image focuses from its green image?

  python glint-colour-focus.py <glints.npz> <out.json>

A lens with axial colour focuses each wavelength at its own depth. A glint on structurally coloured
cuticle is a narrow-band source, so the red photosites see the long edge of the same band the green
ones see. The prediction written before the run was that the red-minus-green focus difference grows
with the glint's red/green ratio. It FAILED in sign: the difference falls from 9.5 to 7.0 units from
the greenest to the reddest quartile (Spearman -0.11; shuffled placebo 0.03 at 95 %). A reading made
afterwards (ARGUED, not a confirmed prediction): for a green band the red sites see only its far
edge, well away from where the green sites see it, while for an orange band both lattices see nearly
the same wavelengths. Either way the differences are a third of the 21 to 42 units recorded on
broadband texture, so glints are close to monochromatic probes of the lens.

Per track: best focus of the red-site and green-site sizes (defocused wings only, as glint-fit.py),
and the raw red/green ratio. Reported by ratio quartile, with a shuffled-ratio placebo and the
Spearman rank correlation.
"""
import json
import sys

import numpy as np
from scipy import stats

d = np.load(sys.argv[1])
z = d['offsets'].astype(float) * float(np.median(np.diff(d['focus'])))
Cc, okc, gain = d['Cc'].astype(float), d['okc'], d['gain']
cs = 0.5 * (Cc[:, :, :, 0] + Cc[:, :, :, 1])
wing = okc[:, :, :2].all(2) & (cs[:, :, :2] > 3.0).all(2) & (cs[:, :, :2] < 30).all(2)


def z0(s, m):
    w = m.astype(float)
    Z = np.stack([np.ones_like(z), z, z * z], 1)
    A = np.einsum('no,oi,oj->nij', w, Z, Z)
    b = np.einsum('no,oi->ni', w * np.where(m, s, 0), Z)
    good = m.sum(1) >= 5
    A[~good] = np.eye(3)
    sol = np.linalg.solve(A + 1e-9 * np.eye(3), b[..., None])[..., 0]
    with np.errstate(invalid='ignore', divide='ignore'):
        v = -sol[:, 1] / (2 * sol[:, 2])
    lo = np.where(m, z[None], np.inf).min(1)
    hi = np.where(m, z[None], -np.inf).max(1)
    return v, good & (sol[:, 2] > 1e-6) & (v > lo) & (v < hi)


zr, gr = z0(cs[:, :, 0], wing)
zg, gg = z0(cs[:, :, 1], wing)
ok = gr & gg & np.isfinite(gain[:, 0])
dz, ratio = (zr - zg)[ok], gain[ok, 0]
keep = np.abs(dz - np.median(dz)) < 40
dz, ratio = dz[keep], ratio[keep]
rho, p = stats.spearmanr(ratio, dz)
rng = np.random.default_rng(2)
null = [stats.spearmanr(rng.permutation(ratio), dz)[0] for _ in range(2000)]
qs = np.quantile(ratio, [0, 0.25, 0.5, 0.75, 1])
rows = []
for a, b in zip(qs[:-1], qs[1:]):
    m = (ratio >= a) & (ratio <= b)
    v = dz[m]
    rows.append({'red_over_green': [round(float(a), 3), round(float(b), 3)], 'n': int(m.sum()),
                 'median_units': round(float(np.median(v)), 2),
                 'se': round(float(1.2533 * 1.4826 * np.median(np.abs(v - np.median(v))) / np.sqrt(len(v))), 2)})
out = {'tracks': int(len(dz)), 'spearman': round(float(rho), 3), 'p': float(p),
       'placebo_abs_rho_95': round(float(np.percentile(np.abs(null), 95)), 3), 'by_quartile': rows}
json.dump(out, open(sys.argv[2], 'w'), indent=1)
print(json.dumps(out, indent=1))
