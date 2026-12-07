"""GS4's first step (specular plan, section 4, GS4 "Veil subtraction"): the veil in the surface plane
between beads, against the through-focus minimum there, as a share of the body level. Under 10 %
ends GS4.

  python veil-gate.py <crops dir> <warpmap.txt> <regions.json> <out.json> [disc px/plane 0.63]
                      [--highlight-shutter N] [--plant]

Per region (crop-cube.py's npz), every frame becomes a quad luma (mean of the four raw sites over
black, no white balance) resampled onto one grid of master quads (2 master px) through the engine's
warp sidecar, so a quad follows the same scene point through focus. Long (base) frames give the
profiles; short (highlight) frames, scaled by the exposure ratio measured here (median long/short
over unclipped mid-level quads of the same plane), find the glints.

* Surface plane per 32-quad tile: argmax over planes of the long frames' fine-band texture energy
  (Gaussian 0.7 - 1.6 quads, capped at 8 x the tile median, capped quads dilated 2 excluded),
  smoothed over 5 planes.
* Body level per tile: median quad of the long frame at the surface plane.
* Between beads: quads not clipped at any plane, no short-frame quad (scaled) at the surface plane
  above 3 x the body within 3 quads, themselves under 1.5 x the body, in a tile with a texture in
  focus somewhere (texture peak over median at least 5).
* Veil (the plan's measure) V = R(s) - min_k R(k), R the 3-plane running mean of the long frames'
  profile; ratio V / body, also by the quad's darkness (L(s) / body). Noise lowers the minimum,
  so V reads high (the temporal noise of R, from second differences far from focus, is reported).
  A quad brighter than its neighbours reads its own defocus as V (the texture's, not a veil): the
  darkest quads are the clean reading.
* Gap floor: F_k = the darkest 3 x 3-quad mean within a 9 x 9-quad box of R(k); VF = F(s) - min_k F(k)
  over the body. A veil is a smooth pedestal and raises the floor; texture does not.
* Control (--plant): 16 synthetic glints per depth offset (15, 30, 45 planes from their tile's
  surface), each of the energy that puts a uniform disc of 30 % of the body on the surface plane,
  added to every long frame (a point at its own focus, a disc of radius c |k - focus| elsewhere).
  The measure must read the planted quads at or above 10 %; where it cannot, it is blind (it is at
  30-45 planes: a slow veil barely changes through focus; veil-model.py covers that case).
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'night-2026-12-07' / 'glints'))
import warpmap as wm  # noqa: E402

PIN = 16383 - 64
TILE = 32


def quad_luma(cfa, black, pattern):
    f = cfa.astype(np.float32)
    clip = cfa >= PIN
    for y in (0, 1):
        for x in (0, 1):
            f[..., y::2, x::2] -= black[pattern[y][x]]
    h, w = f.shape[-2] // 2 * 2, f.shape[-1] // 2 * 2
    f = f[..., :h, :w]
    q = f.reshape(f.shape[:-2] + (h // 2, 2, w // 2, 2)).mean((-3, -1))
    c = clip[..., :h, :w].reshape(clip.shape[:-2] + (h // 2, 2, w // 2, 2)).any((-3, -1))
    return q, c


def resample(lum, clip, origin, plane, region, warp):
    """Sample one frame's quad luma onto the region's master quad grid via the sidecar."""
    S = region['size']
    n = S // 2
    (W, H), rows = warp
    a, b = rows[plane - 1]
    u, v = np.mgrid[0:n, 0:n].astype(np.float64)
    my = region['y'] + 2 * u + 1.0
    mx = region['x'] + 2 * v + 1.0
    p = ((mx - 0.5) / 2 - W / 2) + 1j * ((my - 0.5) / 2 - H / 2)
    q = a * p + b
    fy = 2 * (q.imag + H / 2) + 0.5
    fx = 2 * (q.real + W / 2) + 0.5
    qi = (fy - origin[0] - 1.0) / 2
    qj = (fx - origin[1] - 1.0) / 2
    out = ndimage.map_coordinates(lum, [qi, qj], order=1, mode='nearest')
    oc = ndimage.map_coordinates(clip.astype(np.float32), [qi, qj], order=1, mode='nearest') > 0
    return out, oc


def band(f):
    return ndimage.gaussian_filter(f, 0.7) - ndimage.gaussian_filter(f, 1.6)


def load_region(d, region, warp, hl_shutter):
    z = np.load(d / f"{region['name']}.npz")
    black, pattern = z['black'].tolist(), z['pattern'].tolist()
    tiers, shut, planes, focus, origin = z['tier'], z['shutter'], z['plane'], z['focus'], z['origin']
    base = np.where(tiers == 'base')[0]
    base = base[np.argsort(planes[base])]
    hl = np.where((tiers == 'highlight') & ((shut == hl_shutter) if hl_shutter else True))[0]
    hl = hl[np.argsort(planes[hl])]
    keep = [i for i in base if planes[i] - 1 in warp[1]]
    hkeep = [i for i in hl if planes[i] - 1 in warp[1]]

    def stack(idx):
        L, C = [], []
        for i in idx:
            q, c = quad_luma(z['cfa'][i], black, pattern)
            r, rc = resample(q, c, origin[i], int(planes[i]), region, warp)
            L.append(r)
            C.append(rc)
        return np.array(L, np.float32), np.array(C)

    L, LC = stack(keep)
    Hs, HC = stack(hkeep)
    return (L, LC, planes[keep], focus[keep]), (Hs, HC, planes[hkeep], focus[hkeep])


def exposure_ratio(L, LC, lp, Hs, HC, hp):
    rs = []
    for j, p in enumerate(hp):
        k = np.where(lp == p)[0]
        if not len(k):
            continue
        k = k[0]
        m = (~LC[k]) & (~HC[j]) & (L[k] > 300) & (L[k] < 12000) & (Hs[j] > 15)
        if m.sum() > 200:
            rs.append(float(np.median(L[k][m] / Hs[j][m])))
    return float(np.median(rs)), len(rs)


def surface_planes(L, LC):
    K, n, _ = L.shape
    nt = n // TILE
    E = np.full((K, nt, nt), np.nan)
    for k in range(K):
        for ti in range(nt):
            for tj in range(nt):
                t = L[k, ti * TILE:(ti + 1) * TILE, tj * TILE:(tj + 1) * TILE]
                cap = 8 * max(float(np.median(t)), 1.0)
                bad = ndimage.binary_dilation((t >= cap) | LC[k, ti * TILE:(ti + 1) * TILE, tj * TILE:(tj + 1) * TILE],
                                              iterations=2)
                tc = np.minimum(t, cap)
                bb = band(tc)
                if (~bad).sum() > 100:
                    E[k, ti, tj] = (bb[~bad] ** 2).mean() / max(tc[~bad].mean(), 1.0) ** 2
    Es = ndimage.uniform_filter1d(np.nan_to_num(E, nan=0.0), 5, axis=0, mode='nearest')
    s = Es.argmax(0)
    peak = Es.max(0) / np.maximum(np.median(Es, 0), 1e-12)
    return s, peak


def body_and_surface(L, s_tile):
    K, n, _ = L.shape
    nt = n // TILE
    body = np.zeros((nt, nt))
    for ti in range(nt):
        for tj in range(nt):
            body[ti, tj] = np.median(L[s_tile[ti, tj], ti * TILE:(ti + 1) * TILE, tj * TILE:(tj + 1) * TILE])
    up = lambda t: np.kron(t, np.ones((TILE, TILE)))  # noqa: E731
    return up(s_tile).astype(int), up(body), body


def floor(rm):
    """The gaps' floor per plane: the darkest 3 x 3-quad mean within a 9 x 9-quad box."""
    return np.stack([ndimage.minimum_filter(ndimage.uniform_filter(f, 3, mode='nearest'), 9, mode='nearest')
                     for f in rm])


def summ(m, v):
    x = v[m]
    if not len(x):
        return None
    return {'n': int(m.sum()), 'median': round(float(np.median(x)), 4),
            'p75': round(float(np.percentile(x, 75)), 4), 'p90': round(float(np.percentile(x, 90)), 4),
            'over_10pc': round(float((x > 0.10).mean()), 4)}


def plant_discs(L, S, B, c_quads, delta, count, seed):
    """Synthetic glints focused `delta` planes from their tile's surface, each with the energy that
    puts a uniform disc of 30 % of the body on the surface plane; added to every long frame."""
    K, n, _ = L.shape
    L = L.copy()
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:n, 0:n]
    inside_q = np.zeros((n, n), bool)
    inside_f = np.zeros((n, n), bool)
    r_s = max(0.5, c_quads * delta)
    for _ in range(count):
        gy, gx = rng.integers(16, n - 16, 2)
        s0 = S[gy, gx]
        d = s0 + delta if s0 + delta < K else s0 - delta
        E = 0.3 * B[gy, gx] * np.pi * r_s ** 2
        dist = np.hypot(yy - gy, xx - gx)
        for k in range(K):
            r = max(0.5, c_quads * abs(k - d))
            disc = dist <= r
            L[k][disc] += E / max(disc.sum(), 1)
        inside_q |= (dist <= r_s - 1) & (dist >= 1.5)
        inside_f |= dist <= r_s - 6
    return L, inside_q, inside_f


def measure(L, S, B):
    rm = ndimage.uniform_filter1d(L, 3, axis=0, mode='nearest')
    V = np.take_along_axis(rm, S[None], 0)[0] - rm.min(0)
    F = floor(rm)
    VF = np.take_along_axis(F, S[None], 0)[0] - F.min(0)
    return V / np.maximum(B, 1e-6), VF / np.maximum(B, 1e-6), rm


def analyse(L, LC, lp, Hs, hp, R, s_tile, c_quads, plant=False, peak=None):
    K, n, _ = L.shape
    S, B, body = body_and_surface(L, s_tile)
    # the short frame nearest each quad's surface plane, scaled by the exposure ratio
    hidx = np.array([int(np.argmin(np.abs(hp - lp[s]))) for s in range(K)])
    Hsurf = np.take_along_axis(Hs * R, hidx[S][None], 0)[0]
    bright = ndimage.maximum_filter(Hsurf, size=7) > 3 * B
    Ls = np.take_along_axis(L, S[None], 0)[0]
    between = (~bright) & (~LC.any(0)) & (Ls < 1.5 * B) & (B > 0)
    if peak is not None:  # tiles with a texture in focus somewhere (not the ground)
        between &= np.kron(peak, np.ones((TILE, TILE))) >= 5
    ratio, fratio, rm = measure(L, S, B)
    # temporal noise of the running mean, from second differences through focus far (> 40 planes)
    # from the quad's surface, where the profile is smooth: var(d2) = 6 sigma^2
    d2 = L[2:] - 2 * L[1:-1] + L[:-2]
    far = np.abs(np.arange(1, K - 1)[:, None, None] - S[None]) > 40
    sig = np.sqrt(np.nanmedian(np.where(far, d2 ** 2, np.nan), 0) / 0.4549 / 6) / np.sqrt(3)
    lb = Ls / np.maximum(B, 1e-6)
    out = {'tiles_surface_plane_range': [int(lp[s_tile.min()]), int(lp[s_tile.max()])],
           'body_median_dn': round(float(np.median(body)), 1),
           'between_bead_share': round(float(between.mean()), 4),
           'noise_rm_over_body': summ(between & np.isfinite(sig), sig / np.maximum(B, 1e-6)),
           'veil_over_body': summ(between, ratio),
           'veil_over_body_by_darkness': {f'{a}-{b}': summ(between & (lb >= a) & (lb < b), ratio)
                                          for a, b in ((0, 0.5), (0.5, 0.7), (0.7, 1.0), (1.0, 1.5))},
           'floor_veil_over_body': summ(between, fratio)}
    if plant:
        ctl = {}
        for delta, seed in ((15, 7), (30, 8), (45, 9)):
            Lp, iq, inf = plant_discs(L, S, B, c_quads, delta, 16, seed)
            pr, pf, _ = measure(Lp, S, B)
            ctl[f'delta_{delta}'] = {'planted_level_over_body': 0.3,
                                     'quad_veil_on_planted': summ(iq & between, pr),
                                     'quad_veil_same_quads_unplanted': summ(iq & between, ratio),
                                     'floor_veil_on_planted': summ(inf & between, pf),
                                     'floor_veil_same_quads_unplanted': summ(inf & between, fratio)}
        out['control_plant'] = ctl
    return out, dict(S=S, B=B, between=between, ratio=ratio, fratio=fratio, Ls=Ls)


def main():
    d = pathlib.Path(sys.argv[1])
    warp = wm.load(sys.argv[2])
    regions = json.loads(pathlib.Path(sys.argv[3]).read_text())
    outp = pathlib.Path(sys.argv[4])
    args = sys.argv[5:]
    disc = float(args[0]) if args and not args[0].startswith('--') else 0.63
    hl_shutter = int(args[args.index('--highlight-shutter') + 1]) if '--highlight-shutter' in args else None
    plant = '--plant' in args
    only = args[args.index('--only') + 1].split(',') if '--only' in args else None
    res = {}
    for region in regions:
        if only and region['name'] not in only:
            continue
        (L, LC, lp, lf), (Hs, HC, hp, hf) = load_region(d, region, warp, hl_shutter)
        R, nr = exposure_ratio(L, LC, lp, Hs, HC, hp)
        s_tile, peak = surface_planes(L, LC)
        out, maps = analyse(L, LC, lp, Hs, hp, R, s_tile, disc / 2, plant=plant, peak=peak)
        out.update({'long_frames': int(len(lp)), 'short_frames': int(len(hp)), 'exposure_ratio': round(R, 2),
                    'ratio_planes': nr, 'tile_texture_peak_over_median': round(float(np.median(peak)), 1)})
        res[region['name']] = out
        np.savez_compressed(outp.with_name(outp.stem + f"-{region['name']}-maps.npz"), **maps)
        print(region['name'], json.dumps(out), flush=True)
    outp.write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
