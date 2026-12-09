"""Headroom: how much of the body and of the frame would clip if the base exposure were k stops longer.

  python headroom.py <stack> <reference json> <out json> [--planes N] [--label L]

For N base groups spread over the stack, decode member 0 (all four CFA colours, black removed,
active area), and read:
  * frame: fraction of all photosites at or above clip * 2^-k, k = 0..6;
  * body: the same over the audit's in-focus subject tiles (``<subject>-reference.json``) whose
    reference plane is nearest this plane among the sampled planes, plus body percentiles in stops
    under the clip, and the fraction of body tiles that would hold any clipped sample;
  * the shorter tiers (if the plane has them): fraction of the samples that would clip in the base at
    +k which the tier itself clips (the tier cannot carry them).

Clip = the RAW container's saturation (raw >= 16381, as the audit), expressed in black-removed DN per
sample. Captures are read only (archives restored into scratch and deleted at once).
"""
import argparse
import json
import pathlib
import sys

import numpy as np
from scipy.ndimage import maximum_filter

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
import common  # noqa: E402

KS = list(range(0, 7))
PCTS = [50, 75, 90, 99, 99.9, 99.99]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stack')
    ap.add_argument('reference')
    ap.add_argument('out')
    ap.add_argument('--planes', type=int, default=8)
    ap.add_argument('--label', default=None)
    a = ap.parse_args()

    ref = json.load(open(a.reference))
    tiles = ref['tiles']
    gs = common.groups(a.stack)
    base = {}
    tiers = {}
    for g in gs:
        if g['members'] != 4:
            continue
        if g['tier'] == 'base':
            base[g['plane']] = g          # last taken supersedes (retakes)
        else:
            tiers.setdefault(g['plane'], {})[g['shutter']] = g
    planes = sorted(base)
    ref_planes = sorted({t['plane'] for t in tiles})
    lo, hi = min(ref_planes), max(ref_planes)
    cand = [p for p in planes if lo <= p <= hi]
    pick = [cand[int(round(x))] for x in np.linspace(0, len(cand) - 1, a.planes)]
    pick = sorted(set(pick))
    # Assign each reference tile to the nearest sampled plane.
    by_plane = {p: [] for p in pick}
    for t in tiles:
        p = min(pick, key=lambda q: abs(q - t['plane']))
        by_plane[p].append((t['j'], t['i']))

    body_samples = []
    body_windows = []
    frame_counts = np.zeros(len(KS))
    frame_n = 0
    tile_any = np.zeros(len(KS))
    tile_n = 0
    tier_rows = []
    per_plane = []
    for p in pick:
        g = base[p]
        cfa, clip, pattern, meta = common.decode(a.stack, g['files'][0])
        white = common.CONTAINER_MAX - 2 - meta['black']
        rel = cfa / white                                 # 1.0 = clip
        rel[clip] = 1.0
        n = rel.size
        fc = np.array([(rel >= 2.0 ** -k).sum() for k in KS], dtype=np.float64)
        frame_counts += fc
        frame_n += n
        # The fusion's replaced footprint: a site takes the tier when the 8 x 8 window max (four-shot
        # group, GUARD 2) reaches the ramp's start, 0.75 of the pin (highlight-fusion.rs RAMP_LO).
        wmax = maximum_filter(rel, size=8, mode='nearest')
        bs = []
        ws = []
        for (j, i) in by_plane[p]:
            ws.append(wmax[256 * j:256 * j + 256, 256 * i:256 * i + 256].ravel())
            t = rel[256 * j:256 * j + 256, 256 * i:256 * i + 256]
            bs.append(t.ravel())
            tile_any += np.array([(t >= 2.0 ** -k).any() for k in KS])
            tile_n += 1
        if bs:
            b = np.concatenate(bs)
            body_samples.append(b[:: max(1, b.size // 400000)])
            wb = np.concatenate(ws)
            body_windows.append(wb[:: max(1, wb.size // 400000)])
        row = {'plane': p, 'group': g['group'], 'shutter_s': g['shutter'], 'body_tiles': len(by_plane[p]),
               'frame_frac_at_or_above': {str(k): float(fc[i] / n) for i, k in enumerate(KS)}}
        for sh, tg in sorted(tiers.get(p, {}).items()):
            tc, tclip, _, tmeta = common.decode(a.stack, tg['files'][0])
            ratio = g['shutter'] / sh
            # Samples the base would clip at +k (rel >= 2^-k); does the tier clip there too?
            trow = {'tier_shutter_s': sh, 'nominal_ratio': ratio}
            for k in KS:
                m = rel >= 2.0 ** -k
                cnt = int(m.sum())
                trow['k%d' % k] = {'base_would_clip': cnt,
                                   'tier_clips_there': int((m & tclip).sum()),
                                   'tier_level_median_DN': float(np.median(tc[m])) if cnt else None}
            tier_rows.append({'plane': p, **trow})
            del tc, tclip
        per_plane.append(row)
        del cfa, clip, rel, wmax
        print('plane', p, 'done', flush=True)

    body = np.concatenate(body_samples) if body_samples else np.zeros(1)
    bpos = np.clip(body, 1e-6, None)
    out = {
        'schema': 'exposure-headroom-1', 'label': a.label or ref.get('label'), 'stack': a.stack,
        'planes': pick, 'clip_DN_black_removed': float(white), 'ks': KS,
        'frame_frac_at_or_above_clip_over_2k': [float(x / frame_n) for x in frame_counts],
        'body_frac_at_or_above_clip_over_2k': [float((body >= 2.0 ** -k).mean()) for k in KS],
        'body_frac_replaced_by_tier_at_plus_k': [float((np.concatenate(body_windows) >= 0.75 * 2.0 ** -k).mean()) for k in KS],
        'body_frac_ramp_start_at_plus_k': [float((body >= 0.75 * 2.0 ** -k).mean()) for k in KS],
        'body_tiles_with_any_at_or_above': [float(x / max(tile_n, 1)) for x in tile_any],
        'body_tiles': tile_n,
        'body_stops_under_clip_at_percentile': {str(q): float(-np.log2(np.percentile(bpos, q))) for q in PCTS},
        'per_plane': per_plane, 'tiers': tier_rows,
    }
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ('label', 'frame_frac_at_or_above_clip_over_2k', 'body_frac_at_or_above_clip_over_2k',
                                          'body_frac_replaced_by_tier_at_plus_k', 'body_frac_ramp_start_at_plus_k',
                                          'body_tiles_with_any_at_or_above', 'body_stops_under_clip_at_percentile')}, indent=1))


if __name__ == '__main__':
    main()
