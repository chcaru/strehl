"""Probe one four-shot group: offsets, residuals, assembly, powers; plus the estimator controls.

  python probe_group.py <stack> <group index in journal order> [--controls]
"""
import sys
import time

import numpy as np
from scipy import ndimage

import bands
import common
import register

stack, gi = sys.argv[1], int(sys.argv[2])
controls = '--controls' in sys.argv
G = common.groups(stack)
g = G[gi]
print(g['group'], g['plane'], g['tier'], g['shutter'], g['files'])
t0 = time.time()
cfas, clips = [], []
for name in g['files']:
    c, k, pattern, meta = common.decode(stack, name)
    cfas.append(c)
    clips.append(k)
print('decoded', round(time.time() - t0, 1), 's', pattern, meta)
t0 = time.time()
reg = register.member_residuals(cfas, clips, pattern)
print('registered', round(time.time() - t0, 1), 's')
print('offsets', reg['offsets'], 'luma', [tuple(round(v, 3) for v in s) for s in reg['luma_shift']])
for (m, c), v in sorted(reg['global'].items()):
    r = reg['regional'][(m, c)]
    ok = np.isfinite(r[..., 0])
    print('member', m, c, 'global', np.round(v, 3), 'regional n', ok.sum(), 'sd y,x', np.round(np.nanstd(r[..., 0]), 3), np.round(np.nanstd(r[..., 1]), 3))
t0 = time.time()
ga, gb, sa, sb = bands.assemble_greens(cfas, reg['offsets'], pattern)
pp = bands.pair_powers(ga, gb)
g1, _ = common.lattice(cfas[0], pattern, 'G1')
g2, _ = common.lattice(cfas[0], pattern, 'G2')
oy = [(y, x) for y in (0, 1) for x in (0, 1) if pattern[y][x] == 'G1'][0]
o2 = [(y, x) for y in (0, 1) for x in (0, 1) if pattern[y][x] == 'G2'][0]
delta = ((o2[0] - oy[0]) / 2.0, (o2[1] - oy[1]) / 2.0)
lp = bands.lattice_powers(g1, g2, delta)
print('powers', round(time.time() - t0, 1), 's; delta', delta)
lvl = pp['level']
subj = lvl > np.percentile(lvl, 60)
clipt = np.zeros_like(subj)
cl = np.zeros(ga.shape, bool)
for k in clips:
    cl |= k[2:-2, 2:-2]
ny, nx = clipt.shape
clipt = cl[:ny * 256, :nx * 256].reshape(ny, 256, nx, 256).any((1, 3))
clean = ~clipt
use = subj & clean
print('tiles', lvl.shape, 'subject', subj.sum(), 'clean subject', use.sum(), 'level p50/p99', np.percentile(lvl, [50, 99]).round(1))
for b in range(3):
    c = pp['cross'][..., b][use]
    a = pp['auto'][..., b][use]
    print('pair B%d cross median %.3g auto %.3g snr(cross/(auto-cross)) median %.3g' % (b + 1, np.median(c), np.median(a), np.median(c / np.maximum(a - c, 1e-12))))
lu = use[:lp['cross'].shape[0], :lp['cross'].shape[1]]
for b in range(2):
    c = lp['cross'][..., b][lu]
    a = lp['auto'][..., b][lu]
    print('lattice B%d cross median %.3g auto %.3g' % (b + 1, np.median(c), np.median(a)))
pc = np.median(pp['prof_cross'][use], 0)
pa = np.median(pp['prof_auto'][use], 0)
print('profile (ring lo, cross, auto):')
for k in range(len(pc)):
    print('  %.2f %.3e %.3e' % (bands.PROFILE_EDGES[k], pc[k], pa[k]))
if controls:
    # control 1: flat ground tiles read ~0 in the cross-spectrum relative to auto
    ground = lvl < np.percentile(lvl, 10)
    for b in range(3):
        r = pp['cross'][..., b][ground] / pp['auto'][..., b][ground]
        print('ground B%d cross/auto median %.3f q25 %.3f q75 %.3f (n %d)' % (b + 1, np.median(r), *np.percentile(r, [25, 75]), ground.sum()))
    # control 2: planted blur sigma 1 px on both greens -> exp(-(2 pi f s)^2) per band
    gab = ndimage.gaussian_filter(ga, 1.0)
    gbb = ndimage.gaussian_filter(gb, 1.0)
    pb = bands.pair_powers(gab, gbb)
    for k in range(0, len(bands.PROFILE_EDGES) - 1, 3):
        f = bands.PROFILE_EDGES[k] + 0.01
        r = np.median((pb['prof_cross'][..., k] / pp['prof_cross'][..., k])[use])
        print('planted blur ring %.2f measured %.4f expected %.4f' % (f, r, np.exp(-(2 * np.pi * f) ** 2)))
    # control 3: planted misregistration of 0.3 px along y between the two greens (spline shift of gb)
    gbs = ndimage.shift(gb, (0.3, 0.0), order=3, mode='nearest')
    ps = bands.pair_powers(ga, gbs)
    for b in range(3):
        print('planted 0.3 px y-shift B%d: cross ratio %.3f, vertical-wedge ratio %.3f, horizontal %.3f' % (
            b + 1, np.median((ps['cross'][..., b] / pp['cross'][..., b])[use]),
            np.median((ps['cross_v'][..., b] / pp['cross_v'][..., b])[use]), np.median((ps['cross_h'][..., b] / pp['cross_h'][..., b])[use])))
    # control 4: LK reads a planted sub-photosite shift (0.30 px y, -0.20 px x) of member 0's R lattice
    r0, _ = common.lattice(cfas[0], pattern, 'R')
    k0, _ = common.lattice(clips[0], pattern, 'R')
    for sh in ((0.15, -0.10), (0.25, 0.0), (0.05, 0.25)):
        rs = ndimage.shift(r0, (-sh[0], -sh[1]), order=3, mode='nearest')
        rs = rs + np.random.default_rng(1).normal(0, np.sqrt(np.maximum(rs, 0) * common.GAIN_DN_PER_E + common.READ_DN ** 2)).astype(np.float32)
        a, wa = register._prep(r0, k0)
        b2, wb = register._prep(rs, k0)
        u, rg, eig = register.lk(a, b2, wa, wb, (0.0, 0.0))
        print('planted LK: expected u', sh, 'lattice; read', np.round(u, 4), 'regional median', np.round(np.nanmedian(rg.reshape(-1, 2), 0), 4), 'sd', np.round(np.nanstd(rg.reshape(-1, 2), 0), 4))
