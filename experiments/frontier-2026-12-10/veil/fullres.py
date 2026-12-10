"""Veil lane: full-resolution R, G, B of one plane from its four-shot groups, base and HDR.

  python fullres.py <stack> <out dir> <plane> [--groups <base group> <tier group> ...]

Each member is decoded with the capture lane's helper; the four members are placed with the A7CR's
fixed sequence (member m's photosite q sees member 0's q + s_m), so every site holds one R, two G
and one B sample, nominal assembly, no sub-photosite correction. Outputs, float32, (3, H-4, W-4):

  f<plane>-base.npy   R, G (mean of its two samples), B of the base group, DN over black
  f<plane>-hdr.npy    the same with sites near the base's clip taken from the shorter tiers, scaled
                      by the exposure ratio measured on well-exposed sites (base DN units)
  f<plane>-w.npy      uint8: 0 = base, 1 = first tier, 2 = second tier (which exposure a site took)
  f<plane>.json       groups, shutters, measured ratios
  f<plane>-tier.npy   with --save-tier: the first (longest) tier alone, its own DN
"""
import argparse
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
import common  # noqa: E402

SEQUENCE = [(0, 0), (1, 0), (1, -1), (0, -1)]
SWITCH_DN = 9000.0    # a base site whose 5 x 5 neighbourhood holds a sample over this takes the tier


def assemble_rgb(cfas, pattern, offsets=SEQUENCE):
    H, W = cfas[0].shape
    m = 2
    out = np.zeros((3, H - 2 * m, W - 2 * m), np.float32)
    cnt = np.zeros((3, H - 2 * m, W - 2 * m), np.uint8)
    peak = np.zeros((H - 2 * m, W - 2 * m), np.float32)
    for cfa, (sy, sx) in zip(cfas, offsets):
        # output index j holds site p = j + m of member 0, which member k sees at q = p - s
        sub = cfa[m - sy:H - m - sy, m - sx:W - m - sx]
        np.maximum(peak, sub, out=peak)
        for y in (0, 1):
            for x in (0, 1):
                c = 'RGB'.index(pattern[y][x][0])
                j0, i0 = (y + sy - m) % 2, (x + sx - m) % 2
                out[c][j0::2, i0::2] += sub[j0::2, i0::2]
                cnt[c][j0::2, i0::2] += 1
    assert (cnt[0] == 1).all() and (cnt[1] == 2).all() and (cnt[2] == 1).all(), 'sequence does not cover the sites'
    out[1] *= 0.5
    return out, peak


def group_rgb(stack, g, scratch):
    cfas, pattern = [], None
    for name in g['files']:
        cfa, clip, pattern, meta = common.decode(stack, name, scratch)
        cfas.append(cfa)
    return assemble_rgb(cfas, pattern)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stack')
    ap.add_argument('out')
    ap.add_argument('plane', type=int)
    ap.add_argument('--save-tier', action='store_true', help='also write f<plane>-tier.npy: the first tier alone, tier DN')
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    groups = [g for g in common.groups(a.stack) if g['plane'] == a.plane and g['members'] == 4]
    base = [g for g in groups if g['tier'] == 'base'][-1]
    tiers = [g for g in groups if g['tier'] != 'base']
    scratch = out / ('tmp-f%d' % a.plane)
    rgb, peak = group_rgb(a.stack, base, scratch)
    np.save(out / ('f%03d-base.npy' % a.plane), rgb)
    rec = {'plane': a.plane, 'base': {'group': base['group'], 'shutter': base['shutter'], 'iso': base['iso'], 'target': base['target']},
           'tiers': []}
    hdr = rgb.copy()
    which = np.zeros(peak.shape, np.uint8)
    level, level_peak, scale = rgb, peak, 1.0
    for n, t in enumerate(sorted({g['shutter'] for g in tiers}, reverse=True), 1):
        tg = [g for g in tiers if g['shutter'] == t][-1]
        trgb, tpeak = group_rgb(a.stack, tg, scratch)
        if n == 1 and a.save_tier:
            np.save(out / ('f%03d-tier.npy' % a.plane), trgb)
        ok = (level[1] > 1500) & (level[1] < 6000) & (trgb[1] > 40) & (level_peak < 8000)
        ratio = float(np.median(level[1][ok] / trgb[1][ok]))
        scale *= ratio
        take = ndi.maximum_filter(level_peak, size=5) > SWITCH_DN
        if n > 1:
            take &= which == n - 1
        for c in range(3):
            hdr[c][take] = trgb[c][take] * scale
        which[take] = n
        rec['tiers'].append({'group': tg['group'], 'shutter': tg['shutter'], 'ratio': ratio, 'scale_to_base': scale,
                             'sites': int(take.sum()), 'n_fit': int(ok.sum())})
        level, level_peak = trgb, tpeak
    np.save(out / ('f%03d-hdr.npy' % a.plane), hdr)
    np.save(out / ('f%03d-w.npy' % a.plane), which)
    (out / ('f%03d.json' % a.plane)).write_text(json.dumps(rec, indent=1))
    try:
        scratch.rmdir()
    except OSError:
        pass
    print(json.dumps(rec))


if __name__ == '__main__':
    main()
