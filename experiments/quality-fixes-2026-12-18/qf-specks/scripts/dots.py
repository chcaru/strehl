"""qf-specks: every dot on a finished picture's ground, and what made it.

    python -I dots.py <picture> <scan npz> <out csv>

Ground: at least half of the 121 x 121 px round a pixel is exactly black. A dot: a connected set of pixels over
0.02 nits on the ground, of at most 40 px each way, that does not touch the subject (the largest set, and any set over
40 px). For each dot, in full-size picture px: its peak in nits, its size at a tenth of the peak, the ratio of the
channels, the same place in the Web picture (peak within 3 Web px), and the light every plane saw there (shot 1 of every
plane, see plane()). A dot is
  a speck   when a one-shot speck of the scan over 40 DN lands within 3 px of its peak
  dust      when three planes running show light there, 6 sigma each: it belongs to the subject, not to one frame
  both      when both hold, none when neither does
Failing input: the same reading 200 px beside each dot must find neither.
"""
import csv
import sys
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import pic
import sp

name, scan, out = sys.argv[1:4]
C, pl = pic.CFG[name], pic.Place(name)
A = pic.nits(C['hdr'])
mx = A.max(2)
Wb = pic.nits(C['web']).max(2)
black = cv2.blur((mx == 0).astype(np.float32), (121, 121))
lab, n = ndi.label(mx > 0.02, np.ones((3, 3)))
box = ndi.find_objects(lab)
D = []
for i, b in enumerate(box):
    h, w = b[0].stop - b[0].start, b[1].stop - b[1].start
    if h > 40 or w > 40:
        continue
    q = mx[b] * (lab[b] == i + 1)
    j, k = np.unravel_index(np.argmax(q), q.shape)
    y, x = b[0].start + j, b[1].start + k
    if black[y, x] < 0.5:
        continue
    r = Wb.shape[1] / sp.W
    v, u = int(round((y + .5) * r - .5)), int(round((x + .5) * r - .5))
    D.append(dict(x=x, y=y, peak=q.max(), px=int((q > 0.1 * q.max()).sum()), w=w, h=h, r=A[y, x, 0], g=A[y, x, 1], b=A[y, x, 2],
                  web=Wb[max(v - 3, 0):v + 4, max(u - 3, 0):u + 4].max(), black=black[y, x]))
print(name, 'ground share', round(float((black >= .5).mean()), 3), 'exactly black', round(float((mx == 0).mean()), 3), '; sets over 0.02 nits', n, '; dots on the ground', len(D), flush=True)
z = np.load(scan)
S = z['rows']
if name == 'survey':                       # single shots: survey.py's rows, a quarter witness, away from clipping
    import json
    arm = json.load(open('C:/strehl-scratch/impl/qf-closeupp0/arms/svp.arm.json'))
    folder, first = arm['capture'], {k: f[1] for k, f in enumerate(arm['files'])}
    S = S[(S[:, 6] < .25) & (S[:, 8] == 0)]
    S = np.c_[S[:, 0], np.zeros(len(S)), S[:, 1:7], np.full(len(S), 1.3), np.full(len(S), 100), S[:, 0]]
else:
    folder = str(z['folder'])
    B = sp.base(folder)
    first = {o: B[o]['files'][0] for o in B}
    G4 = [g for g in sp.groups(folder) if len(g['files']) == 4]
    if len(z['meta']) != len(B):           # a scan of every tier: the base groups' specks only
        have = set(first.values())
        S = S[np.array([G4[int(g)]['files'][0] in have for g in S[:, 10]])]
order = sorted(first)
idx = {o: i for i, o in enumerate(order)}
mxy = np.array([pl.to_master(idx[int(o)], int(m), x, y) for o, m, x, y in S[:, :4]])
np.save(out.replace('.csv', '-specks.npy'), np.c_[S, mxy])
T = cKDTree(mxy)
P = np.array([(d['x'], d['y']) for d in D], float).reshape(-1, 2)
Q = np.concatenate([P, np.c_[(P[:, 0] + 200) % (sp.W - 400) + 100, P[:, 1]]]) if len(P) else P


yy, xx = np.mgrid[-8:9, -8:9]
CORE, OUT = np.maximum(abs(yy), abs(xx)) <= 2, np.maximum(abs(yy), abs(xx)) >= 6


def plane(o):
    """Light at the dot's place in this plane, in sigmas: the 5 x 5 sites there without their two brightest (so that
    neither a hit nor a noisy site counts), over the ring 6 to 8 sites out, each CFA site against its own colour site's
    ring median."""
    a = sp.decode(folder, first[o]).astype(np.float32)
    X, Y = pl.to_sensor(idx[o], Q[:, 0], Q[:, 1])
    v = np.zeros((len(Q), 2))
    for i, (x, y) in enumerate(zip(np.round(X).astype(int), np.round(Y).astype(int))):
        if 8 < x < sp.W - 9 and 8 < y < sp.H - 9:
            c = a[y - 8:y + 9, x - 8:x + 9].copy()
            lev = np.zeros_like(c)
            for j in (0, 1):
                for k in (0, 1):
                    q = np.zeros_like(OUT)
                    q[j::2, k::2] = True
                    m = np.median(c[OUT & q])
                    c[j::2, k::2] -= m
                    lev[j::2, k::2] = max(m, 0)
            t = np.sort(c[CORE])[:-2]
            v[i] = (t.sum() / np.sqrt(sp.sigma(lev[CORE].mean()) ** 2 * len(t)), c[CORE].max())
    return v


with ThreadPoolExecutor(4) as ex:
    VV = np.array(list(ex.map(plane, order)))
V, Vm = VV[..., 0], VV[..., 1]
np.save(out.replace('.csv', '-planes.npy'), VV)
rows = []
for i in range(len(Q)):
    near = T.query_ball_point(Q[i], 3.0)
    near = sorted(near, key=lambda j: -S[j, 5])
    s = S[near[0]] if near else None
    v = V[:, i]
    on = np.convolve(v > 6, np.ones(3), 'valid') == 3       # three planes running, 6 sigma each
    lit = int((v > 6).sum()) if on.any() else 0
    kind = ('both' if lit else 'speck') if s is not None and s[5] > 40 else ('dust' if lit else 'none')
    d = dict(D[i]) if i < len(P) else dict(x=Q[i][0], y=Q[i][1], peak=0, px=0, w=0, h=0, r=0, g=0, b=0, web=0, black=0)
    d.update(kind=kind, control=int(i >= len(P)), planes_lit=lit, plane_max=round(float(v.max()), 1), site_max=Vm[:, i].max(), plane=int(order[int(np.argmax(v))]),
             speck_dn=0 if s is None else s[5], speck_plane=-1 if s is None else int(s[0]), speck_member=-1 if s is None else int(s[1]),
             speck_x=0 if s is None else int(s[2]), speck_y=0 if s is None else int(s[3]))
    rows.append(d)
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, rows[0].keys(), lineterminator='\n')
    w.writeheader()
    for r in sorted(rows, key=lambda r: (r['control'], -r['peak'])):
        w.writerow({k: ('%.4g' % v if isinstance(v, (float, np.floating)) else v) for k, v in r.items()})
for c in (0, 1):
    R = [r for r in rows if r['control'] == c]
    print('control places 200 px beside:' if c else 'dots:', {k: sum(r['kind'] == k for r in R) for k in ('speck', 'dust', 'both', 'none')}, flush=True)
for t in (0.02, 0.05, 0.1, 0.3, 1, 3, 10):
    R = [r for r in rows if not r['control'] and r['peak'] >= t]
    print('  peak over %5.2f nits: %d dots: %s; web peak over the same: %d' % (t, len(R), {k: sum(r['kind'] == k for r in R) for k in ('speck', 'dust', 'both', 'none')}, sum(r['web'] >= t for r in R)))
