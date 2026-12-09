"""Flat-ROI control: on unlit ground, the cross-spectrum must read zero against the auto-spectrum.

  python probe_ground.py <stack> <group index>

Reports, for the darkest tiles, cross/auto per profile ring for (a) the four-shot pair (greens from
different members), (b) one member's two green lattices, (c) a placebo: the pair with green_b moved by
one tile (no common scene, same noise statistics). Also the measured noise power against the injected
model (strehl-core A7CR profile: var = 0.404 DN/e * S + 1.334^2 DN^2).
"""
import sys

import numpy as np

import bands
import common
import register

stack, gi = sys.argv[1], int(sys.argv[2])
g = common.groups(stack)[gi]
cfas, clips = [], []
for name in g['files']:
    c, k, pattern, meta = common.decode(stack, name)
    cfas.append(c)
    clips.append(k)
offs = [(0, 0)] + [register.integer_offset(cfas[0], cfas[m])[0] for m in range(1, 4)]
ga, gb, sa, sb = bands.assemble_greens(cfas, offs, pattern)
pp = bands.pair_powers(ga, gb)
pl = bands.pair_powers(ga[:, :-256], gb[:, 256:])
lvl = pp['level']
order = np.argsort(lvl.ravel())
dark = np.zeros(lvl.size, bool)
dark[order[:60]] = True
dark = dark.reshape(lvl.shape)
print(g['group'], 'shutter', g['shutter'], 'dark tiles level DN min/median/max', np.round([lvl[dark].min(), np.median(lvl[dark]), lvl[dark].max()], 2))
g1, _ = common.lattice(cfas[0], pattern, 'G1')
g2, _ = common.lattice(cfas[0], pattern, 'G2')
lp = bands.lattice_powers(g1, g2, (0.5, -0.5))
dl = dark[:lp['level'].shape[0], :lp['level'].shape[1]]
dpl = dark[:, :pl['level'].shape[1]]
print('ring   pair c/a   lattice c/a   placebo c/a   pair auto / model')
for k in range(len(bands.PROFILE_EDGES) - 1):
    r = np.median(pp['prof_cross'][..., k][dark] / pp['prof_auto'][..., k][dark])
    rl = np.median(lp['prof_cross'][..., k][dl] / lp['prof_auto'][..., k][dl]) if bands.PROFILE_EDGES[k] < 0.25 else np.nan
    rp = np.median(pl['prof_cross'][..., k][dpl] / pl['prof_auto'][..., k][dpl])
    print('%.2f  %+.4f   %+.4f   %+.4f' % (bands.PROFILE_EDGES[k], r, rl, rp))
# noise against the model, over all dark tiles: auto - cross is the noise power, white noise spreads
# var/m^2 over the frequency plane evenly; ring k holds a fraction (bins in ring)/n^2.
s = bands._setup(256, 1.0)
nbins = np.bincount(s['prof'].ravel()[s['prof'].ravel() >= 0], minlength=len(bands.PROFILE_EDGES) - 1)
for name, P in (('pair', pp),):
    for k in (3, 10, 18, 22):
        noise = (P['prof_auto'][..., k] - P['prof_cross'][..., k])
        model = (common.GAIN_DN_PER_E * np.maximum(lvl, 0) + common.READ_DN ** 2) / np.maximum(lvl, 1e-3) ** 2 * nbins[k] / 256 ** 2
        for sel_name, sel in (('dark', dark), ('mid', (lvl > np.percentile(lvl, 45)) & (lvl < np.percentile(lvl, 55)))):
            print('%s ring %.2f %s: measured noise / model median %.3f' % (name, bands.PROFILE_EDGES[k], sel_name, np.median(noise[sel] / model[sel])))
