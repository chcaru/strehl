"""What the calibration's rules would set on real stacks: `accept` (body top at 0.8) and body first.

  python body_first_sim.py <stack> <plane> [<plane> ...] --label L --out <json>

Re-implements the survey's arithmetic on the base group's member 0 at the given in-focus planes
(the review lane's choice of plane, so tiles are not selected by clipping):

* lit = 2x2 quads whose green is above 16x the frame's 5th-percentile green and 20 DN (the review
  lane's ``exposure_check.py`` definition); sites of lit quads, per colour;
* highlights set aside as the survey does it, approximately: a site within 2 px of a site above 2x
  its colour's 99th percentile (``SET_ASIDE_OVER_P99``, ``SET_ASIDE_RADIUS``). The survey decides this
  from a short frame; here the base frame is used, so sites pinned in the base are set aside too
  (they are above 2x p99 by construction);
* body top = the brightest colour's 99.9th percentile; ``accept`` scales the exposure so the top
  reads 0.8 (``TARGET``), the stops printed relative to the capture's own base;
* body first: the largest scale up to 2 stops over accept with at most 1 % of body sites (pooled
  colours) at or above 0.75 of full (the fusion's hand-over), in steps of a third of a stop.
Reports the stops each rule would move the base, and the share of all lit sites (highlights
included) that body first hands to the highlight groups, sites and the fusion's 8x8 footprint.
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stack')
    ap.add_argument('planes', type=int, nargs='+')
    ap.add_argument('--label', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    gs = [g for g in common.groups(a.stack) if g['tier'] == 'base' and g['members'] == 4]
    base = {g['plane']: g for g in gs}
    rows = []
    for p in a.planes:
        g = base[p]
        cfa, clip, pattern, meta = common.decode(a.stack, g['files'][0])
        full = common.CONTAINER_MAX - 2 - meta['black']
        rel = cfa / full
        rel[clip] = 1.0
        h, w = rel.shape
        h, w = h - h % 2, w - w % 2
        rel = rel[:h, :w]
        colour = np.empty((2, 2), dtype=object)
        for y in (0, 1):
            for x in (0, 1):
                colour[y, x] = pattern[y][x][0]
        q = {c: [] for c in 'RGB'}
        for y in (0, 1):
            for x in (0, 1):
                q[colour[y, x]].append(rel[y::2, x::2])
        green = 0.5 * (q['G'][0] + q['G'][1])
        p5 = np.percentile(green, 5)
        lit_q = green > max(16 * p5, 20.0 / full)
        lit = np.repeat(np.repeat(lit_q, 2, 0), 2, 1)
        # Set aside: within 2 px of a site above 2x its colour's p99 (over lit sites).
        over = np.zeros_like(lit)
        p99 = {}
        for c in 'RGB':
            vals = np.concatenate([v[lit_q] for v in q[c]])
            p99[c] = np.percentile(vals, 99)
        cmap = np.zeros((h, w), dtype='<U1')
        for y in (0, 1):
            for x in (0, 1):
                cmap[y::2, x::2] = colour[y, x]
        for c in 'RGB':
            over |= (cmap == c) & (rel > 2 * p99[c])
        aside = maximum_filter(over, size=5)
        body = lit & ~aside
        top = max(np.percentile(rel[body & (cmap == c)], 99.9) for c in 'RGB')
        accept = 0.8 / top
        bvals = rel[body]
        best = 1.0
        for k in np.arange(0.0, 2.0 + 1e-9, 1 / 3):
            s = accept * 2 ** k
            if (bvals * s >= 0.75).mean() <= 0.01:
                best = 2 ** k
        bf = accept * best
        litv = rel[lit]
        wmax = maximum_filter(rel, size=8)[lit]
        by_share = {}
        for share in (0.01, 0.03, 0.05, 0.10):
            b = 1.0
            for k in np.arange(0.0, 3.0 + 1e-9, 1 / 3):
                if (bvals * accept * 2 ** k >= 0.75).mean() <= share:
                    b = 2 ** k
            by_share[str(share)] = {'stops_over_accept': float(np.log2(b)),
                                    'lit_footprint': float((wmax * accept * b >= 0.75).mean())}
        row = {'by_share_up_to_3_stops': by_share, 'plane': p, 'group': g['group'], 'shutter_s': g['shutter'],
               'lit_share_of_frame': float(lit.mean()), 'set_aside_share_of_lit': float((aside & lit).sum() / lit.sum()),
               'body_top_stops_under_clip': float(-np.log2(top)),
               'accept_stops_over_capture': float(np.log2(accept)),
               'body_first_stops_over_accept': float(np.log2(best)),
               'body_first_stops_over_capture': float(np.log2(bf)),
               'at_capture': {'lit_sites_at_handover': float((litv >= 0.75).mean()), 'lit_footprint': float((wmax >= 0.75).mean())},
               'at_accept': {'lit_sites_at_handover': float((litv * accept >= 0.75).mean()), 'lit_footprint': float((wmax * accept >= 0.75).mean())},
               'at_body_first': {'body_sites_at_handover': float((bvals * bf >= 0.75).mean()),
                                 'lit_sites_at_handover': float((litv * bf >= 0.75).mean()),
                                 'lit_footprint': float((wmax * bf >= 0.75).mean())}}
        rows.append(row)
        print(json.dumps(row), flush=True)
        del cfa, clip, rel
    pathlib.Path(a.out).write_text(json.dumps({'schema': 'exposure-body-first-sim-1', 'label': a.label, 'stack': a.stack, 'rows': rows}, indent=1))


if __name__ == '__main__':
    main()
