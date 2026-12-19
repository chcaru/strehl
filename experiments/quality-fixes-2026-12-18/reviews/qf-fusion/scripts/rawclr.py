"""qf-review-fusion: the dragonfly cluster's colour in the RAWs, frame by frame (no assembly, no fusion).

    python -I rawclr.py <dump dir> <dump.jsonl> <groups.json> <cx> <cy> <r>

Input: qfr-rawdump regions (u16 CFA as recorded, RGGB with R at the region's even origin) and its JSON lines.
Frames: base groups from the render's four-shot record (member 1 and the three after it, with their plane);
every other frame whose G1 stays under 15000 above black is a highlight frame, given the plane of the base group
it follows (frame numbers m1 + 4 .. m1 + 7). Per frame, over quads within r photosites of (cx, cy) (active-area
photosites): white-balanced quads (the decoder's gains), the G-weighted colour of the quads over half the
region's brightest G (the glint), as log2(R/G), log2(B/G); and per highlight group, the four members together
(their G-weighted mean, each member sampling the glint at another phase, so no single member's false colour
dominates). Printed per plane: the highlight groups' colours, with the base group's pinned share.
"""
import json
import pathlib
import re
import sys

import numpy as np

d, jl, rec = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
cx, cy, rad = (int(v) for v in sys.argv[4:7])
num = lambda s: int(re.search(r'frame-(\d+)', s).group(1))  # noqa: E731
base = {}
for g in json.load(open(rec, encoding='utf-8'))['groups']:
    m1 = num(g['member1'])
    for k in range(4):
        base[m1 + k] = (g['plane'], m1)
m1s = sorted({v[1]: v[0] for v in base.values()}.items())
rows = {}
for line in open(jl, encoding='utf-8'):
    r = json.loads(line)
    rows[num(r['frame'])] = r


def quads(r):
    x0, y0, w, h = r['region']
    a = np.fromfile(d / (r['frame'].replace('.ARW.straw', '') + '.u16'), '<u2').reshape(h, w).astype(np.float32)
    a -= r['black']
    R, G1, G2, B = a[0::2, 0::2], a[0::2, 1::2], a[1::2, 0::2], a[1::2, 1::2]
    wb = r['wb_gains']
    gr, gg, gb = wb[0], wb[1], wb[2]
    qy, qx = np.mgrid[0:h // 2, 0:w // 2]
    px, py = x0 + 2 * qx + 1, y0 + 2 * qy + 1
    m = (px - cx) ** 2 + (py - cy) ** 2 <= rad * rad
    return R * gr / gg, 0.5 * (G1 + G2), B * gb / gg, m, (R.max(), G1.max(), G2.max(), B.max())


def colour(R, G, B, m):
    gl = m & (G > 0.5 * G[m].max())
    w = G[gl]
    return (np.log2((R[gl] * w).sum() / (G[gl] * w).sum()), np.log2((B[gl] * w).sum() / (G[gl] * w).sum()),
            G[gl].max(), int(gl.sum()))


hl = {}
for n, r in rows.items():
    if n in base:
        continue
    if r['max_above_black']['G1'] >= 15000:
        continue
    prev = [m for m, _ in m1s if m < n]
    if not prev:
        continue
    m1 = prev[-1]
    off = n - m1
    if not 4 <= off <= 11:
        continue
    plane = dict(m1s)[m1]
    hl.setdefault((plane, m1 + 4 + ((off - 4) // 4) * 4), []).append(n)
print('highlight groups found: %d (planes %s..%s)' % (len(hl), min(hl)[0], max(hl)[0]))
print('plane group  members  per-member log2(R/G) log2(B/G)                         together R/G B/G  Gmax  quads'
      '   base pinned G1 share')
for (plane, g0), ns in sorted(hl.items()):
    per = []
    acc = [0.0, 0.0, 0.0]
    gmax = 0.0
    nq = 0
    for n in sorted(ns):
        R, G, B, m, _ = quads(rows[n])
        c1, c2, gm, k = colour(R, G, B, m)
        per.append('%+.2f/%+.2f' % (c1, c2))
        gl = m & (G > 0.5 * G[m].max())
        acc[0] += (R[gl] * G[gl]).sum()
        acc[1] += (G[gl] * G[gl]).sum()
        acc[2] += (B[gl] * G[gl]).sum()
        gmax = max(gmax, gm)
        nq += k
    bp = [rows[b]['pinned']['G1'] for b in rows if b in base and base[b][0] == plane]
    print('%5d %6d  %d  %-52s %+.2f %+.2f %6.0f %4d   %s' % (
        plane, g0, len(ns), ' '.join(per), np.log2(acc[0] / acc[1]), np.log2(acc[2] / acc[1]), gmax, nq,
        ('%d of %d frames pinned' % (sum(1 for p in bp if p), len(bp))) if bp else '-'))
