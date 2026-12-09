"""Review of audit row 2 (the fold keeps less than the frames share) with an independent reference.

  python fold_rawref.py <master.tiff> <warp map> <render log> <capture reference json> <out json>
                        --matrix <fit_matrix.py .npy> [--stack <stack> --anchor-groups N]

The merge lane's T compares the master with two single-plane engine renders at the depth map's focus
(same decode, assembly, gather and CA; per-tile phase registration; contrast normalised per tile). Here
the reference is the capture lane's: per in-focus subject tile, the RAW four-shot group nearest the
tile's B1 through-focus peak, nominal assembly, its green signal power (G1-member x G2-member cross
power, noise-free) in the shared unit (``<subject>-reference.json``). The master is the engine's
full-resolution BT.709 linear master (`--linear-master`; the camera-linear `--out` of a four-shot stack
is at quad resolution), turned back into white-balanced camera green with row 1 of the inverse of the
3x3 map fitted by fit_matrix.py, so no colour matrix mixes channels into the green measured.

Per reference tile: its centre in the frame's photosites is mapped into the master through the
render's own warp map (frame quad = a * k * (p - c) + b + c, k the coverage scale from the log, c the
plane centre); the master's 256 px green tile there is measured with the shared unit's estimator
(tile mean removed, Hann, contrast power), with the band edges scaled by the frame's magnification
against the master (|a| k), since power spectra need no sub-pixel registration. Ratios, amplitude:
  T_c   = sqrt(P_master / S_ref)                     contrast-normalised per tile (as the audit)
  T_abs = sqrt(P_master_abs / (S_ref level^2)) / g   one global gain g = median(master mean / RAW level)
P_master is auto power: B1 carries essentially no noise (one group's B1 SNR is ~1000), B2 a little
(SNR ~80), B3 a lot, so B3 here is an upper bound. The gather's Catmull-Rom transfer is not in the RAW
reference: divide B2 by 0.960 and B3 by 0.793 (review/kernel2d.py, 2-D rms) to remove it.
Biases, stated: the RAW group is chosen on B1, and holds one plane; the master may legitimately hold
more (other depths inside the tile, sub-photosite compensation), so T here is biased up if anything.
Anchor control (--anchor-groups N): for N reference groups, the nominal assembly's own mean green
measured through the same mapping code as if it were the master (identity map, magnification 1) must
read about 1 in B1 and B2, and the master tile must sit on the RAW tile (phase correlation of the
low-passed tiles, offset reported).
"""
import argparse
import json
import pathlib
import re
import struct
import sys

import numpy as np
import tifffile

T = 256
BANDS = ((0.06, 0.15), (0.15, 0.30), (0.30, 0.50))


def parse_map(path):
    frames = {}
    plane = None
    for line in open(path, encoding='utf-8'):
        if line.startswith('plane '):
            w, h = line.split()[1].split('x')
            plane = (int(w), int(h))
        parts = line.split('#')[0].split()
        if len(parts) == 6 and parts[1] == 'placed':
            vals = [struct.unpack('>d', bytes.fromhex(x))[0] for x in parts[2:]]
            frames[int(parts[0])] = (complex(vals[0], vals[1]), complex(vals[2], vals[3]))
    return plane, frames


hann = np.outer(np.hanning(T), np.hanning(T))
WE = float((hann ** 2).sum())
fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
fr = np.hypot(fy, fx)
axis = (np.abs(fy) < 1.5 / T) | (np.abs(fx) < 1.5 / T)


def powers(tile, m=1.0):
    mu = float(tile.mean())
    F = np.fft.fft2((tile - mu) * hann)
    p = np.abs(F) ** 2 / (WE * T * T)
    out = []
    for lo, hi in BANDS:
        sel = (fr >= lo * m) & (fr < min(hi * m, 0.5 + 1e-9)) & ~axis
        out.append(float(p[sel].sum()))
    return np.array(out), mu


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cam')
    ap.add_argument('warpmap')
    ap.add_argument('log')
    ap.add_argument('reference')
    ap.add_argument('out')
    ap.add_argument('--stack')
    ap.add_argument('--anchor-groups', type=int, default=0)
    ap.add_argument('--matrix', required=True)
    ap.add_argument('--identity-plane', type=int, default=None,
                    help='placebo: the master is a single-plane render (STREHL_ONLY_FRAME) of this plane in its '
                         'own geometry: identity map, k = 1, only the tiles whose reference plane it is')
    ap.add_argument('--frame-of-plane', default='plane-1', help='how map index relates to plane number')
    a = ap.parse_args()

    log = pathlib.Path(a.log).read_text(errors='replace')
    mk = re.search(r'cover\w*[^\n]*?(0\.\d{3,})', log, re.I)
    k = float(mk.group(1)) if mk else 1.0
    (gw, gh), frames = parse_map(a.warpmap)
    if a.identity_plane is not None:
        k = 1.0
        frames = {a.identity_plane - 1: (1 + 0j, 0j)}
    c = complex(gw * 0.5, gh * 0.5)
    cam = tifffile.memmap(a.cam)
    H, W = cam.shape[:2]
    ginv = np.load(a.matrix)[1][1]

    class _G:
        def __getitem__(self, sl):
            return np.asarray(cam[sl], np.float64) @ ginv
    G = _G()
    ref = json.load(open(a.reference))
    tiles = ref['tiles'] if isinstance(ref, dict) else ref
    rows = []
    for t in tiles:
        plane = t['plane']
        idx = plane - 1 if a.frame_of_plane == 'plane-1' else plane
        if idx not in frames:
            continue
        A, B = frames[idx]
        # frame photosite centre of the tile (assemble_greens crops 2 px on every side)
        F = complex(256 * t['i'] + 128 + 2, 256 * t['j'] + 128 + 2)
        q = F / 2.0
        p = c + ((q - c - B) / A) / k
        X, Y = 2.0 * p.real, 2.0 * p.imag
        x0, y0 = int(round(X - T / 2)), int(round(Y - T / 2))
        if x0 < 0 or y0 < 0 or x0 + T > W or y0 + T > H:
            continue
        tile = np.asarray(G[y0:y0 + T, x0:x0 + T], np.float64)
        m = abs(A) * k
        P, mu = powers(tile, m)
        S = np.array(t['signal'], float)
        rows.append({'j': t['j'], 'i': t['i'], 'plane': plane, 'x0': x0, 'y0': y0, 'm': m, 'mean': mu,
                     'level': t['level_DN'], 'P_contrast': (P / max(mu, 1e-9) ** 2).tolist(), 'S_ref': S.tolist()})
    g = float(np.median([r['mean'] / r['level'] for r in rows]))
    res = {'k': k, 'gain_master_per_DN': g, 'tiles': len(rows), 'per_tile': rows}
    Pc = np.array([r['P_contrast'] for r in rows])
    Pa = np.array([np.array(r['P_contrast']) * r['mean'] ** 2 / (g * r['level']) ** 2 for r in rows])
    S = np.array([r['S_ref'] for r in rows])
    ok = (S > 0).all(1)
    for name, P in (('T_c', Pc), ('T_abs', Pa)):
        res[name + '_median'] = [float(np.median(np.sqrt(P[ok, b] / S[ok, b]))) for b in range(3)]
        res[name + '_pooled'] = [float(np.sqrt(P[ok, b].sum() / S[ok, b].sum())) for b in range(3)]
    res['level_ratio_spread_p10_p90'] = [float(np.percentile([r['mean'] / r['level'] / g for r in rows], q)) for q in (10, 90)]
    if a.anchor_groups and a.stack:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'audit-2026-12-08' / 'capture'))
        import os
        os.environ.setdefault('AUDIT_SCRATCH', r'C:\strehl-scratch\sw\review\raw')
        import bands  # noqa: E402
        import common  # noqa: E402
        import register  # noqa: E402
        from skimage.registration import phase_cross_correlation
        from scipy import ndimage
        by_group = {}
        for t in tiles:
            by_group.setdefault(t['group'], []).append(t)
        groups = sorted(by_group, key=lambda g_: -len(by_group[g_]))[:a.anchor_groups]
        gmeta = {g_['group']: g_ for g_ in common.groups(a.stack)}
        anchors = []
        for gid in groups:
            names = gmeta[gid]['files']
            cfas, clips = [], []
            for n in names:
                cf, cl, pattern, meta = common.decode(a.stack, n)
                cfas.append(cf)
                clips.append(cl)
            reg = register.member_residuals(cfas, clips, pattern)
            ga, gb, _, _ = bands.assemble_greens(cfas, reg['offsets'], pattern)
            mean_g = 0.5 * (ga + gb)
            del cfas, clips
            for t in by_group[gid]:
                rt = mean_g[256 * t['j']:256 * t['j'] + T, 256 * t['i']:256 * t['i'] + T].astype(np.float64)
                P, mu = powers(rt)
                row = next((r for r in rows if r['j'] == t['j'] and r['i'] == t['i']), None)
                off = None
                if row is not None:
                    mt = np.asarray(G[row['y0']:row['y0'] + T, row['x0']:row['x0'] + T], np.float64)
                    lp = lambda z: ndimage.gaussian_filter(z, 2.0) - ndimage.gaussian_filter(z, 8.0)
                    off = phase_cross_correlation(lp(rt) * hann, lp(mt) * hann, upsample_factor=4, normalization=None)[0].tolist()
                anchors.append({'group': gid, 'j': t['j'], 'i': t['i'],
                                'auto_over_signal': (P / mu ** 2 / np.array(t['signal'])).tolist(),
                                'master_offset_px': off})
            print('anchor group', gid, 'tiles', len(by_group[gid]), flush=True)
        ao = np.array([x['auto_over_signal'] for x in anchors])
        res['anchor'] = {'tiles': len(anchors), 'auto_over_signal_median': np.median(ao, 0).tolist(),
                         'master_offset_abs_median_px': float(np.median([np.hypot(*x['master_offset_px']) for x in anchors if x['master_offset_px'] is not None])),
                         'rows': anchors}
    json.dump(res, open(a.out, 'w'), indent=1)
    print(json.dumps({k_: v for k_, v in res.items() if k_ not in ('per_tile', 'anchor')}, indent=1))
    if 'anchor' in res:
        print(json.dumps({k_: v for k_, v in res['anchor'].items() if k_ != 'rows'}))


if __name__ == '__main__':
    main()
