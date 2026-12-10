"""Veil lane: per-plane low-noise colour planes (and an HDR version) from a stack's four-shot groups.

  python extract.py <stack> <out dir> <plane> [<plane> ...] [--workers 4]

Per plane: the last base group (a retake supersedes) and, when the plane has them, its highlight
tiers. Each member is decoded with the capture lane's helper (rawpy, active area, black per site
removed). Outputs, float32, half resolution (one sample per 2 x 2 photosites, 4752 x 3168):

  p<plane>-base.npy     (3, H, W)  R, G (mean of G1 and G2), B: mean over the four members
  p<plane>-hdr.npy      (3, H, W)  the same with samples near the base's clip taken from the tiers,
                                   scaled by the measured exposure ratio (base DN units)
  p<plane>-clip.npy     (H, W) bool: any base member's quad held a sample over CLIP_DN
  p<plane>-members.npy  (4, 4, H/8, W/8): per member and CFA site, 8 x 8 block means of that site's
                                   half-resolution lattice (for per-member black and halves checks)
  p<plane>.json         group ids, shutters, ratios, file names

The four members are shifted one photosite against each other; at half resolution and for the
scales of this lane (8 px and up) the mean over members ignores that.
"""
import argparse
import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
import common  # noqa: E402

CLIP_DN = 12000.0     # a base sample over this (black removed) is replaced from a tier
BLEND_LO = 6000.0     # replacement ramps in from here


def decode_group(stack, g, scratch):
    cfas, pattern = [], None
    for name in g['files']:
        cfa, clip, pattern, meta = common.decode(stack, name, scratch)
        cfas.append(cfa)
    return cfas, pattern


def colour_planes(cfas, pattern):
    """-> (3, H, W) mean over members of R, G, B half-res lattices; and per-member site lattices."""
    acc = {'R': 0.0, 'G': 0.0, 'B': 0.0}
    n = {'R': 0, 'G': 0, 'B': 0}
    sites = []
    for cfa in cfas:
        per = []
        for y in (0, 1):
            for x in (0, 1):
                lat = cfa[y::2, x::2]
                c = pattern[y][x][0]
                acc[c] = acc[c] + lat
                n[c] += 1
                per.append(lat)
        sites.append(per)
    return np.stack([acc['R'] / n['R'], acc['G'] / n['G'], acc['B'] / n['B']]).astype(np.float32), sites


def block8(a):
    h, w = a.shape
    return a[:h // 8 * 8, :w // 8 * 8].reshape(h // 8, 8, w // 8, 8).mean((1, 3)).astype(np.float32)


def one_plane(args):
    stack, out, plane = args
    out = pathlib.Path(out)
    groups = [g for g in common.groups(stack) if g['plane'] == plane and g['members'] == 4]
    base = [g for g in groups if g['tier'] == 'base']
    tiers = [g for g in groups if g['tier'] != 'base']
    if not base:
        return plane, 'no base group'
    base = base[-1]
    scratch = out / ('tmp-%d' % plane)
    cfas, pattern = decode_group(stack, base, scratch)
    rgb, sites = colour_planes(cfas, pattern)
    clip = np.zeros(rgb.shape[1:], bool)
    for per in sites:
        for lat in per:
            clip |= lat > CLIP_DN
    members = np.stack([np.stack([block8(lat) for lat in per]) for per in sites])
    np.save(out / ('p%03d-base.npy' % plane), rgb)
    np.save(out / ('p%03d-clip.npy' % plane), clip)
    np.save(out / ('p%03d-members.npy' % plane), members)
    rec = {'plane': plane, 'base': {'group': base['group'], 'shutter': base['shutter'], 'iso': base['iso'], 'files': base['files'],
                                    'target': base['target']}, 'pattern': pattern, 'tiers': []}
    hdr = rgb.copy()
    # tiers from the longest to the shortest: each replaces what the previous level could not hold
    level = rgb
    scale_to_base = 1.0
    for t in sorted({g['shutter'] for g in tiers}, reverse=True):
        tg = [g for g in tiers if g['shutter'] == t][-1]
        tc, tp = decode_group(stack, tg, scratch)
        trgb, tsites = colour_planes(tc, tp)
        # exposure ratio: median of level / tier over quads well exposed in both (green)
        ok = (level[1] > 1500) & (level[1] < 6000) & (trgb[1] > 40)
        ratio = float(np.median(level[1][ok] / trgb[1][ok])) if ok.sum() > 2000 else float('nan')
        per_colour = [float(np.median(level[c][ok] / np.maximum(trgb[c][ok], 1e-3))) if ok.sum() > 2000 else float('nan')
                      for c in range(3)]
        rec['tiers'].append({'group': tg['group'], 'shutter': tg['shutter'], 'ratio_green': ratio, 'ratio_rgb': per_colour,
                             'nominal': (base['shutter'] / tg['shutter']) if scale_to_base == 1.0 else None,
                             'n': int(ok.sum()), 'files': tg['files']})
        if not np.isfinite(ratio):
            continue
        scale_to_base *= ratio
        # blend weight from this level's brightest colour (in this level's own DN)
        peak = level.max(0)
        w = np.clip((peak - BLEND_LO) / (CLIP_DN - BLEND_LO), 0.0, 1.0)
        hdr = hdr * (1 - w) + (trgb * scale_to_base) * w
        level = trgb
    np.save(out / ('p%03d-hdr.npy' % plane), hdr.astype(np.float32))
    (out / ('p%03d.json' % plane)).write_text(json.dumps(rec, indent=1))
    try:
        scratch.rmdir()
    except OSError:
        pass
    return plane, 'ok %d tiers' % len(rec['tiers'])


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('stack')
    ap.add_argument('out')
    ap.add_argument('planes', type=int, nargs='+')
    ap.add_argument('--workers', type=int, default=4)
    a = ap.parse_args()
    pathlib.Path(a.out).mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(a.workers) as ex:
        for plane, msg in ex.map(one_plane, [(a.stack, a.out, p) for p in a.planes]):
            print(plane, msg, flush=True)
