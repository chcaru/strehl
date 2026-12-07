"""GS4's own model of the veil, evaluated where veil-gate.py's through-focus measure is blind.

  python veil-model.py <crops dir> <warpmap.txt> <regions.json> <out.json> [disc px/plane 0.63]
                       [--highlight-shutter N] [--only a,b]

The through-focus minimum cannot see a veil that changes slowly through focus (a glint focused 30 or
more planes away: its disc is nearly as bright a few planes either side of the surface; veil-gate.py's
plants at 30 and 45 planes read a third or less of their level). GS4 would predict the veil from the
glints themselves, and so does this: every glint, found once at its own focus in the short frames
(scaled by the measured exposure ratio), spreads its energy E over a uniform disc of radius
c |k - focus| quads (c = disc px/plane / 2, the glints lane's measured growth) in plane k. At each
quad's surface plane (veil-gate.py's tile estimate), the discs of glints focused more than 3 planes
away add up to the predicted veil, as a share of the body level.

Glints: a maximum over 5 short frames x 5 x 5 quads; at least 8 x the body and 10 x the scaled
short frame's temporal noise (second differences through focus, far from the surface); compact (the
core at least 2 x its 8 neighbours' mean); E = the 3 x 3 sum above the 9 x 9 median of that frame.
Evaluated on between-bead quads (veil-gate.py's mask) at least 16 quads inside the region, so discs
of glints outside it (to r = 16 quads, 50 planes) are not missed.

Control: 16 synthetic glints per depth offset (15, 30, 45 planes), each of the energy that puts
30 % of the body on its disc at the surface plane, planted into the long and the short frames
(the short ones at 1 / ratio). The model must find them and predict about 0.3 on their discs.
"""
import importlib.util
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve()
spec = importlib.util.spec_from_file_location('vg', HERE.with_name('veil-gate.py'))
vg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vg)
INNER = 16


def find_glints(G, B, sigG, hp, lp):
    mx3 = ndimage.maximum_filter(G, size=(5, 5, 5), mode='nearest') == G
    thr = np.maximum(8 * B, 10 * sigG)
    out = []
    for j, y, x in zip(*np.nonzero(mx3 & (G > thr[None]))):
        if y < 4 or x < 4 or y >= G.shape[1] - 4 or x >= G.shape[2] - 4:
            continue
        w3 = G[j, y - 1:y + 2, x - 1:x + 2]
        if G[j, y, x] < 2 * (w3.sum() - G[j, y, x]) / 8:
            continue
        bg = float(np.median(G[j, y - 4:y + 5, x - 4:x + 5]))
        e = float((w3 - bg).sum())
        if e > 0:
            out.append((int(np.argmin(np.abs(lp - hp[j]))), y, x, e))
    return out


def predict(glints, S, c_quads, n):
    P = np.zeros((n, n))
    yy, xx = np.mgrid[0:n, 0:n]
    for d, y, x, e in glints:
        dk = np.abs(S - d)
        r = c_quads * dk
        cover = (np.hypot(yy - y, xx - x) <= r) & (dk > 3)
        P[cover] += e / (np.pi * r[cover] ** 2)
    return P


def main():
    d = pathlib.Path(sys.argv[1])
    warp = vg.wm.load(sys.argv[2])
    regions = json.loads(pathlib.Path(sys.argv[3]).read_text())
    outp = pathlib.Path(sys.argv[4])
    args = sys.argv[5:]
    disc = float(args[0]) if args and not args[0].startswith('--') else 0.63
    c_quads = disc / 2
    hl_shutter = int(args[args.index('--highlight-shutter') + 1]) if '--highlight-shutter' in args else None
    only = args[args.index('--only') + 1].split(',') if '--only' in args else None
    res = {}
    for region in regions:
        if only and region['name'] not in only:
            continue
        (L, LC, lp, lf), (Hs, HC, hp, hf) = vg.load_region(d, region, warp, hl_shutter)
        R, _ = vg.exposure_ratio(L, LC, lp, Hs, HC, hp)
        s_tile, peak = vg.surface_planes(L, LC)
        K, n, _ = L.shape
        S, B, body = vg.body_and_surface(L, s_tile)
        G = Hs * R
        hidx = np.array([int(np.argmin(np.abs(hp - lp[s]))) for s in range(K)])
        Hsurf = np.take_along_axis(G, hidx[S][None], 0)[0]
        Ls = np.take_along_axis(L, S[None], 0)[0]
        between = ((ndimage.maximum_filter(Hsurf, size=7) <= 3 * B) & (~LC.any(0)) & (Ls < 1.5 * B) & (B > 0)
                   & (np.kron(peak, np.ones((vg.TILE, vg.TILE))) >= 5))
        inner = np.zeros((n, n), bool)
        inner[INNER:n - INNER, INNER:n - INNER] = True
        m = between & inner
        # temporal noise of the scaled short quads (frames 2 planes apart), far from the surface
        hs_planes = np.array([lp[k] for k in [int(np.argmin(np.abs(lp - p))) for p in hp]])
        d2 = G[2:] - 2 * G[1:-1] + G[:-2]
        Sp = lp[S]
        far = np.abs(hs_planes[1:-1, None, None] - Sp[None]) > 40
        sigG = np.sqrt(np.nanmedian(np.where(far, d2 ** 2, np.nan), 0) / 0.4549 / 6)
        sigG = np.where(np.isfinite(sigG), sigG, np.nanmedian(sigG))
        gl = find_glints(G, B, sigG, hp, lp)
        P = predict(gl, S, c_quads, n)
        out = {'exposure_ratio': round(R, 2), 'glints': len(gl),
               'glints_focus_minus_surface_planes': vg.summ(np.ones(len(gl), bool),
                                                            np.array([abs(g[0] - S[g[1], g[2]]) for g in gl], float))
               if gl else None,
               'short_noise_over_body_median': round(float(np.median(sigG / np.maximum(B, 1e-6))), 3),
               'quads': int(m.sum()),
               'predicted_veil_over_body': vg.summ(m, P / np.maximum(B, 1e-6))}
        ctl = {}
        for delta, seed in ((15, 17), (30, 18), (45, 19)):
            rng = np.random.default_rng(seed)
            Lp, Gp = L.copy(), G.copy()
            yy, xx = np.mgrid[0:n, 0:n]
            on = np.zeros((n, n), bool)
            planted = []
            r_s = c_quads * delta
            for _ in range(16):
                gy, gx = rng.integers(INNER + 4, n - INNER - 4, 2)
                s0 = S[gy, gx]
                dd = s0 + delta if s0 + delta < K else s0 - delta
                E = 0.3 * B[gy, gx] * np.pi * r_s ** 2
                dist = np.hypot(yy - gy, xx - gx)
                for k in range(K):
                    disc_ = dist <= max(0.5, c_quads * abs(k - dd))
                    Lp[k][disc_] += E / disc_.sum()
                for j in range(len(hp)):
                    k = int(np.argmin(np.abs(lp - hp[j])))
                    disc_ = dist <= max(0.5, c_quads * abs(k - dd))
                    Gp[j][disc_] += E / disc_.sum()
                on |= (dist <= r_s - 1) & (dist >= 1.5)
                planted.append((dd, gy, gx))
            glp = find_glints(Gp, B, sigG, hp, lp)
            found = sum(any(abs(g[1] - py) <= 1 and abs(g[2] - px) <= 1 and abs(g[0] - pd) <= 3 for g in glp)
                        for pd, py, px in planted)
            Pp = predict(glp, S, c_quads, n)
            ctl[f'delta_{delta}'] = {'planted': 16, 'found': int(found),
                                     'predicted_on_planted_discs': vg.summ(on & m, Pp / np.maximum(B, 1e-6)),
                                     'predicted_same_quads_unplanted': vg.summ(on & m, P / np.maximum(B, 1e-6))}
        out['control_plant'] = ctl
        res[region['name']] = out
        print(region['name'], json.dumps(out), flush=True)
    outp.write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
