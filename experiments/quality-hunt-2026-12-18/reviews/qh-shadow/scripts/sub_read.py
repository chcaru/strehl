"""Review of qh-shadow: the every-2nd subset's own alignment, read in the picture (restoration off).

    python -I sub_read.py <sub-tiles.npz> <out.json>

From xs_tiles.py's per-tile cross-spectra (anchor p34o: the odd planes inside the full stack, its alignment pinned;
independent RAWs). For X in {p34e (the even planes, full stack's alignment pinned), e2inf (the same even planes
self-aligned, today's in-focus map), e2lad (self-aligned, the ordinary map forced), full (all 64 planes)}:
the transfer relative to p34e, T = cross(X, p34o) / cross(p34e, p34o), per tile; the median over tiles and the
ratio of sums. Tiles: glint-free (no master over 0.25 linear green in the tile or its 24 px margin), textured by the
ANCHOR's 0.06-0.15 band (top half), so the selection uses neither the arms nor the reported bands. Groups of tiles:
all, the antenna-club region (master x 1400-1900, y 1400-2400), and the rest, plus the frame's left third against
the centre third. Also the per-tile shift field of each arm onto the anchor: its affine fit and the residual at the
club (the misplacement that remains after any smooth gauge).
"""
import json
import sys

import numpy as np

z = np.load(sys.argv[1])
labels = list(z['labels'])
pairs = [tuple(p) for p in z['pairs']]
bands = [tuple(b) for b in z['bands']]
yx, mx, cr, sh, mean = z['yx'], z['mx'], z['cr'], z['sh'], z['mean']
P = {p: i for i, p in enumerate(pairs)}


def c(i, j):
    return cr[:, P[(min(i, j), max(i, j))], :]


A = labels.index('p34o')
E = labels.index('p34e')
glint_free = mx.max(1) < 0.25
tex = c(A, A)[:, 0]
sel = glint_free & (mean[:, A] > 0.01)
thr = np.median(tex[sel])
sel &= tex >= thr
club = (yx[:, 1] + 64 >= 1400) & (yx[:, 1] + 64 < 1900) & (yx[:, 0] + 64 >= 1400) & (yx[:, 0] + 64 < 2400)
left = yx[:, 1] + 64 < 3168
centre = (yx[:, 1] + 64 >= 3168) & (yx[:, 1] + 64 < 6336)
res = {'tiles_selected': int(sel.sum()), 'club_tiles': int((sel & club).sum()), 'bands': bands, 'arms': {}}
den = c(E, A)
for lab in labels:
    k = labels.index(lab)
    if k in (A, E):
        continue
    num = c(k, A)
    row = {}
    for name, m in (('all', sel), ('club', sel & club), ('not club', sel & ~club), ('left third', sel & left),
                    ('centre third', sel & centre)):
        if m.sum() < 3:
            continue
        ratio = num[m] / den[m]
        row[name] = {'n': int(m.sum()),
                     'median': np.round(np.median(ratio, 0), 3).tolist(),
                     'sum_ratio': np.round(num[m].sum(0) / den[m].sum(0), 3).tolist()}
    # flat-tile control: the least textured glint-free tiles, fine band only carries noise cross (should be ~0 / ~0)
    res['arms'][lab] = row
    print(lab, json.dumps({k2: (v['n'], v['median'][1:6]) for k2, v in row.items()}), flush=True)

# shift fields onto the anchor (per tile, after the arm's affine pre-registration, which failed for e2inf: zero)
res['shift_field'] = {}
for lab in labels:
    k = labels.index(lab)
    if k == A:
        continue
    s = sh[:, k, :]
    ok = glint_free & (mean[:, A] > 0.01) & (tex >= thr)
    Y, X = (yx[ok, 0] + 64) / 1000, (yx[ok, 1] + 64) / 1000
    Amat = np.c_[np.ones(ok.sum()), Y, X]
    keep = np.ones(ok.sum(), bool)
    for _ in range(3):
        cy = np.linalg.lstsq(Amat[keep], s[ok, 0][keep], rcond=None)[0]
        cx = np.linalg.lstsq(Amat[keep], s[ok, 1][keep], rcond=None)[0]
        r = np.hypot(Amat @ cy - s[ok, 0], Amat @ cx - s[ok, 1])
        keep = r < max(3 * np.median(r), 0.05)
    rc = r[club[ok]]
    res['shift_field'][lab] = {'affine_rms_resid_px': round(float(np.sqrt(np.mean(r[keep] ** 2))), 3),
                               'resid_median_all_px': round(float(np.median(r)), 3),
                               'resid_median_club_px': round(float(np.median(rc)), 3) if rc.size else None,
                               'resid_p90_club_px': round(float(np.percentile(rc, 90)), 3) if rc.size else None,
                               'raw_shift_median_club_yx': np.round(np.median(s[ok][club[ok]], 0), 2).tolist()}
    print(lab, res['shift_field'][lab], flush=True)
json.dump(res, open(sys.argv[2], 'w'), indent=1)
