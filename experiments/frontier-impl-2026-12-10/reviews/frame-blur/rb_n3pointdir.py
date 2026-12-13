"""Review of rig night 4, item 5: night 3's deep smears measured by the same point covariance as tonight's
(rb_n4points.py), in-group: the deep member's point moments against the median of its three partners' moments.

  python rb_n3pointdir.py <codec exe> <out.json>

Groups: n2 to n4 groups whose worst member the lane scored under 0.85 (frame-blur/results/members-a.jsonl.gz, rule 2
flagged). Points: rb_n4points' rule, found on the per-pixel median of the group's four members. Direction and length
as rb_n4points (90 = along the sensor's columns).
"""
import collections
import gzip
import json
import pathlib
import sys

import numpy as np
from scipy.ndimage import binary_dilation, maximum_filter, uniform_filter

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import rb_n4points as P  # noqa: E402

MEM = HERE.parents[2] / 'frame-blur' / 'results' / 'members-a.jsonl.gz'
CAPS = pathlib.Path('C:/strehl-scratch/impl/rig/caps/night3')
STACKS = {'n2': 'stack-1797078314399-12054', 'n3': 'stack-1797078967033-12054', 'n4': 'stack-1797079348439-12054'}
codec, outp = sys.argv[1], pathlib.Path(sys.argv[2])
P.TMP.mkdir(parents=True, exist_ok=True)
g = collections.defaultdict(list)
for l in gzip.open(MEM, 'rt'):
    r = json.loads(l)
    if r['tag'] in STACKS and r.get('tier', 'base') == 'base':
        g[(r['tag'], r['ordinal'], r['group'])].append(r)
deep = [(k, sorted(v, key=lambda r: r['member'])) for k, v in g.items()
        if len(v) == 4 and min(m['s'] for m in v) < 0.85]
out = []
for (tag, o, grp), mem in sorted(deep):
    imgs, top = [], None
    for m in mem:
        gimg, top = P.green(codec, CAPS / STACKS[tag] / m['frame'])
        imgs.append(gimg)
    st = np.stack(imgs)
    M = np.median(st, 0)
    d = (st[0] - st[1]) / np.sqrt(2)
    dark = M < np.percentile(M, 25)
    noise = 1.4826 * float(np.median(np.abs(d[dark] - np.median(d[dark]))))
    clip = binary_dilation(st.max(0) >= top, iterations=8)
    s = uniform_filter(M, 3)
    h, w = M.shape
    ys, xs = np.where((s == maximum_filter(s, size=25)) & ~clip)
    keep = (ys >= 60) & (ys < h - 60) & (xs >= 60) & (xs < w - 60)
    cand = sorted(((float(M[y, x] - np.median(M[y - 12:y + 13, x - 12:x + 13][P.RING])), int(y), int(x))
                   for y, x in zip(ys[keep], xs[keep])), reverse=True)
    pts = [(y, x) for a, y, x in cand[:150] if a >= 25 * noise]
    mom = [[P.moments(st[j], y, x) for y, x in pts] for j in range(4)]
    i = int(np.argmin([m['s'] for m in mem]))
    oth = [j for j in range(4) if j != i]
    dd = []
    for k in range(len(pts)):
        if mom[i][k] is None or any(mom[j][k] is None for j in oth):
            continue
        ref = np.median([mom[j][k] for j in oth], axis=0)
        dd.append(np.array(mom[i][k]) - ref)
    dxx, dyy, dxy = np.median(np.array(dd), axis=0)
    lam = np.linalg.eigvalsh(np.array([[dxx, dxy], [dxy, dyy]]))
    th = float(0.5 * np.degrees(np.arctan2(2 * dxy, dxx - dyy)) % 180)
    out.append(dict(tag=tag, ordinal=o, member=mem[i]['member'], s=mem[i]['s'], points=len(dd), theta=th,
                    L_photosites=2 * float(np.sqrt(12 * max(lam[-1], 0)))))
    print(tag, o, mem[i]['member'], round(mem[i]['s'], 3), len(dd), round(th, 1), round(out[-1]['L_photosites'], 2),
          flush=True)
th = np.array([x['theta'] for x in out])
print('deep members %d: direction median %.1f, quartiles %s; length median %.2f photosites' % (
    len(out), np.median(th), np.round(np.percentile(th, [25, 75]), 1), np.median([x['L_photosites'] for x in out])))
outp.write_text(json.dumps(out))
