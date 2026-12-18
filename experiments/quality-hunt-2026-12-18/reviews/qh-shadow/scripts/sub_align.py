"""Review of qh-shadow: why the self-aligned every-2nd subset of the close-up is softer at the antenna club.

    python -I sub_align.py <full warpmap> <subset in-focus warpmap> <subset ordinary warpmap> <full depth.tif> <out.json>

Each warp map holds one similarity per frame, reference -> frame, about the plane centre (strehl-core align.rs:
q = a (p - c) + b + c, plane px = 2 master px). Subset frame k is the full stack's frame 2k; both references are
the same physical frame (32 and 16). For a point P the placement of frame k is q_k(P). A gauge (a common shift or
scale of all frames) does not soften a picture; what softens it is a difference between the placements of the
planes that are blended at P. So for each subset map, d_k(P) = q_k^sub(P) - q_2k^full(P), and the spread of d_k
over the planes that carry P's detail (P's focus index from the full render's depth map, +-3 subset planes) is the
relative misplacement against the full stack's map (the reference that renders sharp, qh-capture's pinned test).
The same is read at body points for comparison. Plane px; x right, y down.
"""
import json
import struct
import sys

import numpy as np
import tifffile

CX, CY = 4752 / 2, 3168 / 2


def f64(h):
    return struct.unpack('>d', bytes.fromhex(h))[0]


def load(path):
    rows = {}
    note = ''
    for line in open(path, encoding='utf-8'):
        t = line.split()
        if not t or t[0].startswith('#'):
            continue
        if t[0] == 'note':
            note = line.strip()
        if t[0].isdigit() and len(t) >= 6 and t[1] == 'placed':
            a = complex(f64(t[2]), f64(t[3]))
            b = complex(f64(t[4]), f64(t[5]))
            rows[int(t[0])] = (a, b)
    return rows, note


def place(m, k, p):
    a, b = m[k]
    z = complex(p[0] - CX, p[1] - CY)
    return a * z + b


def main():
    fullp, infp, ordp, depthp, outp = sys.argv[1:6]
    full, nf = load(fullp)
    sub = {'in-focus': load(infp), 'ordinary': load(ordp)}
    with tifffile.TiffFile(depthp) as t:
        focus = t.pages[0].asarray().astype(np.float64)
        contrast = t.pages[1].asarray().astype(np.float64)
    # points, master px (x, y): the antenna club (qh-capture's crops) and body points
    pts = {
        'club 1600,1600': (1600, 1600), 'club 1700,1750': (1700, 1750), 'club 1650,2000': (1650, 2000),
        'club 1620,2250': (1620, 2250),
        'body centre 4750,3170': (4750, 3170), 'pronotum 3600,5250': (3600, 5250), 'body 6000,3000': (6000, 3000),
        'eye 760,4100': (760, 4100),
    }
    res = {'notes': {'full': nf, **{k: v[1] for k, v in sub.items()}}, 'points': {}}
    for name, (mx, my) in pts.items():
        cy, cx = int(my / 16), int(mx / 16)
        win = focus[max(cy - 3, 0):cy + 4, max(cx - 3, 0):cx + 4]
        con = contrast[max(cy - 3, 0):cy + 4, max(cx - 3, 0):cx + 4]
        fidx = float(np.median(win[con > 0])) if (con > 0).any() else float(np.median(win))
        p = (mx / 2, my / 2)
        centre_sub = fidx / 2
        near = [k for k in range(32) if abs(k - centre_sub) <= 3]
        row = {'focus_full_index': round(fidx, 2), 'focus_range_p10_p90': [round(float(np.percentile(win, 10)), 1),
                                                                         round(float(np.percentile(win, 90)), 1)],
               'subset_planes': near}
        for kind, (m, _) in sub.items():
            d = np.array([place(m, k, p) - place(full, 2 * k, p) for k in range(32)])
            dn = d[near]
            rel = dn - dn.mean()
            row[kind] = {
                'd_mean_px': [round(float(dn.real.mean()), 3), round(float(dn.imag.mean()), 3)],
                'rel_rms_px': round(float(np.sqrt(np.mean(np.abs(rel) ** 2))), 3),
                'rel_max_px': round(float(np.abs(rel).max()), 3),
                'd_by_plane': [[k, round(float(d[k].real), 3), round(float(d[k].imag), 3)] for k in near],
                'neighbour_step_rms_px': round(float(np.sqrt(np.mean(np.abs(np.diff(dn)) ** 2))), 3),
            }
        res['points'][name] = row
        print(name, 'focus', row['focus_full_index'], 'planes', near[0], '..', near[-1],
              ' in-focus rel rms %.3f max %.3f | ordinary rel rms %.3f max %.3f' % (
                  row['in-focus']['rel_rms_px'], row['in-focus']['rel_max_px'],
                  row['ordinary']['rel_rms_px'], row['ordinary']['rel_max_px']), flush=True)
    # the scale ladder itself: |a| - 1 per frame (ppm), full against each subset
    res['scale_ppm'] = {
        'full_even': [round((abs(full[2 * k][0]) - 1) * 1e6, 1) for k in range(32)],
        **{kind: [round((abs(m[k][0]) - 1) * 1e6, 1) for k in range(32)] for kind, (m, _) in sub.items()}}
    res['shift_px'] = {
        'full_even': [[round(full[2 * k][1].real, 3), round(full[2 * k][1].imag, 3)] for k in range(32)],
        **{kind: [[round(m[k][1].real, 3), round(m[k][1].imag, 3)] for k in range(32)] for kind, (m, _) in sub.items()}}
    json.dump(res, open(outp, 'w'), indent=1)


if __name__ == '__main__':
    main()
