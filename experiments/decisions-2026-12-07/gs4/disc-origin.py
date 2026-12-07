"""What the grey disc around an in-focus glint is: the lens's own halo of that glint (light the glint
puts there, so proportional to its energy, the same share on every surface) or the surface under it
(a bead's lit dome, whose level does not follow the glint's energy).

  python disc-origin.py <crops dir> <warpmap.txt> <regions.json> <out.json> [--highlight-shutter N]

Glints as veil-model.py (found once at their own focus in the scaled short frames), kept when in
focus at their own surface (within 3 planes of the tile's texture focus) and with no other glint
within 8 quads. On the long frame at the glint's focus: D = mean of the annulus 3-6 quads (6-12 px)
minus the gaps' floor there (veil-gate.py's floor), with no clipped quad in the annulus. Reported:
D over the body level, D over the glint's energy E (per quad, x 1000), and the slope of log D on
log E across glints (1: the light is the glint's own; 0: it is the surface's).
"""
import importlib.util
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve()
spec = importlib.util.spec_from_file_location('vm', HERE.with_name('veil-model.py'))
vm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vm)
vg = vm.vg


def main():
    d = pathlib.Path(sys.argv[1])
    warp = vg.wm.load(sys.argv[2])
    regions = json.loads(pathlib.Path(sys.argv[3]).read_text())
    outp = pathlib.Path(sys.argv[4])
    args = sys.argv[5:]
    hl_shutter = int(args[args.index('--highlight-shutter') + 1]) if '--highlight-shutter' in args else None
    res = {}
    yy, xx = np.mgrid[-6:7, -6:7]
    rr = np.hypot(yy, xx)
    ann = (rr >= 3) & (rr <= 6)
    for region in regions:
        (L, LC, lp, lf), (Hs, HC, hp, hf) = vg.load_region(d, region, warp, hl_shutter)
        R, _ = vg.exposure_ratio(L, LC, lp, Hs, HC, hp)
        s_tile, peak = vg.surface_planes(L, LC)
        K, n, _ = L.shape
        S, B, body = vg.body_and_surface(L, s_tile)
        G = Hs * R
        hs_planes = np.array([lp[int(np.argmin(np.abs(lp - p)))] for p in hp])
        d2 = G[2:] - 2 * G[1:-1] + G[:-2]
        far = np.abs(hs_planes[1:-1, None, None] - lp[S][None]) > 40
        sigG = np.sqrt(np.nanmedian(np.where(far, d2 ** 2, np.nan), 0) / 0.4549 / 6)
        sigG = np.where(np.isfinite(sigG), sigG, np.nanmedian(sigG))
        gl = vm.find_glints(G, B, sigG, hp, lp)
        pts = np.array([(g[1], g[2]) for g in gl]) if gl else np.zeros((0, 2))
        rows = []
        floors = {}
        for k, y, x, e in gl:
            if y < 8 or x < 8 or y >= n - 8 or x >= n - 8 or abs(k - S[y, x]) > 3:
                continue
            dist = np.hypot(pts[:, 0] - y, pts[:, 1] - x)
            if ((dist > 0) & (dist < 8)).any():
                continue
            win = (slice(y - 6, y + 7), slice(x - 6, x + 7))
            if LC[k][win][ann].any():
                continue
            if k not in floors:
                floors[k] = vg.floor(L[k - 1:k + 2].mean(0, keepdims=True))[0]
            D = float(L[k][win][ann].mean() - floors[k][y, x])
            rows.append((e, D, B[y, x]))
        if len(rows) < 5:
            res[region['name']] = {'isolated_in_focus_glints': len(rows)}
            print(region['name'], res[region['name']])
            continue
        e, D, b = map(np.array, zip(*rows))
        ok = D > 0
        slope = float(np.polyfit(np.log(e[ok]), np.log(D[ok]), 1)[0]) if ok.sum() > 5 else None
        res[region['name']] = {
            'isolated_in_focus_glints': len(rows),
            'disc_over_body': vg.summ(np.ones(len(D), bool), D / b),
            'disc_over_energy_x1000': vg.summ(np.ones(len(D), bool), 1000 * D / e),
            'energy_over_body_median': round(float(np.median(e / b)), 1),
            'slope_log_disc_on_log_energy': None if slope is None else round(slope, 3),
            'positive_share': round(float(ok.mean()), 3)}
        print(region['name'], json.dumps(res[region['name']]), flush=True)
    outp.write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
