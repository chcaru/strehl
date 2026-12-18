"""Review of qh-shadow: fine-detail transfer at the antenna club, the self-aligned every-2nd subset against the same
planes rendered inside the full stack's alignment (restoration off in every arm).

    python -I club_xfer.py <out.json> <x0> <x1> <y0> <y1> <clip>

Anchor: n11-p34o-nr (the odd planes, the full stack's alignment pinned: RAWs independent of every arm). Arms:
n11-p34e-nr (the even planes, the full stack's alignment), e2-infocus-nr (the even planes self-aligned, today's
choice: the in-focus map) and e2-ladder-nr (self-aligned, the ordinary map forced). Per 96 px tile of the region,
each arm is registered onto the anchor by the lane's phase correlation (shadow.phase_corr, up 20) on a 192 px window
and Fourier-shifted (no resampling loss); every panel's green clipped at <clip> linear (glints made alike).
T = cross(arm, anchor) / cross(p34e, anchor) per tile and band; medians over tiles and the ratio of sums. The same
for a control region of the body's centre (the second region given by the env CTRL=x0,x1,y0,y1).
"""
import json
import os
import sys

import numpy as np
import tifffile

sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qh-review-shadow\experiments\quality-hunt-2026-12-18\qh-shadow\scripts')
import shadow as S  # noqa: E402

C = r'C:\strehl-scratch\impl\qh-capture\r'
R = r'C:\strehl-scratch\impl\qh-review-shadow\render'
ARMS = {'p34o': C + r'\n11-p34o-nr\master.tiff', 'p34e': C + r'\n11-p34e-nr\master.tiff',
        'e2inf': R + r'\e2-infocus-nr\master.tiff', 'e2lad': R + r'\e2-ladder-nr\master.tiff'}
if os.environ.get('ARMSET') == 'restored':  # the same four renders with the restoration at its default (on)
    ARMS = {'p34o': C + r'\n11-p34o\master.tiff', 'p34e': C + r'\n11-p34e\master.tiff',
            'e2inf': R + r'\e2-infocus\master.tiff', 'e2lad': R + r'\e2-ladder\master.tiff'}
BANDS = [(0.06, 0.15), (0.15, 0.25), (0.25, 0.30), (0.30, 0.35), (0.35, 0.40), (0.40, 0.45)]
T = 96
WIN = 192


def region(M, x0, x1, y0, y1, clip):
    rows = []
    for y in range(y0, y1 - T + 1, T):
        for x in range(x0, x1 - T + 1, T):
            o = WIN // 2 - T // 2
            ref = np.asarray(M['p34o'][y - o:y - o + WIN, x - o:x - o + WIN, 1], np.float64)
            if ref.mean() < 0.02:
                continue
            panels = {'p34o': np.minimum(ref[o:o + T, o:o + T], clip)}
            shifts = {}
            for k in ('p34e', 'e2inf', 'e2lad'):
                # integer pre-shift from a coarse correlation, then a fine fit, then a Fourier shift of a padded cut
                mov = np.asarray(M[k][y - o - 16:y - o + WIN + 16, x - o - 16:x - o + WIN + 16, 1], np.float64)
                dy, dx = S.phase_corr(np.minimum(ref, clip), np.minimum(mov[16:-16, 16:-16], clip), up=20)
                big = np.asarray(M[k][y - o - 16:y - o + WIN + 16, x - o - 16:x - o + WIN + 16, 1], np.float64)
                sh = S.fshift(np.minimum(big, clip), dy, dx)[16:-16, 16:-16]
                panels[k] = sh[o:o + T, o:o + T]
                shifts[k] = (round(dy, 2), round(dx, 2))
            row = {'y': y, 'x': x, 'shifts': shifts, 'cross': {}}
            for k in ('p34e', 'e2inf', 'e2lad'):
                row['cross'][k] = [S.band_cross(panels[k], panels['p34o'], lo, hi) for lo, hi in BANDS]
            rows.append(row)
    out = {}
    for k in ('e2inf', 'e2lad'):
        num = np.array([r['cross'][k] for r in rows])
        den = np.array([r['cross']['p34e'] for r in rows])
        ok = den[:, 1] > 0
        out[k] = {'tiles': int(ok.sum()), 'median': np.round(np.median(num[ok] / den[ok], 0), 3).tolist(),
                  'sum_ratio': np.round(num[ok].sum(0) / den[ok].sum(0), 3).tolist()}
    return out, rows


def main():
    outp, x0, x1, y0, y1, clip = sys.argv[1], *map(int, sys.argv[2:6]), float(sys.argv[6])
    M = {k: tifffile.memmap(p) for k, p in ARMS.items()}
    res = {'bands': BANDS, 'clip': clip}
    res['club'], rows = region(M, x0, x1, y0, y1, clip)
    res['club_shifts'] = [(r['y'], r['x'], r['shifts']) for r in rows]
    print('club', json.dumps(res['club']), flush=True)
    if os.environ.get('CTRL'):
        c = list(map(int, os.environ['CTRL'].split(',')))
        res['control'], _ = region(M, *c, clip)
        res['control_region'] = c
        print('control', json.dumps(res['control']), flush=True)
    json.dump(res, open(outp, 'w'), indent=1)


if __name__ == '__main__':
    main()
