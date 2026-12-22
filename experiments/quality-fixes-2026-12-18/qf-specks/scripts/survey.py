"""qf-specks: specks in a single-shot stack, night 11's survey (141 frames, 1.3 s, f/8).

    python -I survey.py <out npz> [shift=0]

The witness is the scene point in the two frames before and the two after, through the stack's own alignment: the
largest same-colour site within 2 sites. A lone site (8 sigma of the injected model over its eight same-colour
neighbours) is kept with: plane, x, y, value, excess, median, the largest share a neighbouring frame sees, the largest
share a touching site of any colour sees, near clipping, and whether it lies on dark ground (nothing over 40 DN in the
9 x 9 mean within 60 sites). shift=N is the failing input: the witness looked for N sites away finds nothing, so real
glints are then called specks."""
import json
import re
import struct
import sys
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import sp

I = 'C:/strehl-scratch/impl/qf-closeupp0/'
arm = json.load(open(I + 'arms/svp.arm.json'))
import glob
mp = [p for p in glob.glob(I + 'work/svpf/*.warpmap.txt') if 'S4-infocus' in open(p, encoding='utf-8').read(2000)][0]
M = {}
for line in open(mp, encoding='utf-8'):
    q = re.match(r'^(\d+) placed ([0-9a-f]{16}) ([0-9a-f]{16}) ([0-9a-f]{16}) ([0-9a-f]{16})', line)
    if q:
        v = [struct.unpack('>d', bytes.fromhex(q.group(i)))[0] for i in range(2, 6)]
        M[int(q.group(1))] = (complex(v[0], v[1]), complex(v[2], v[3]))
kv = dict(a.split('=') for a in sys.argv[2:])
off = int(kv.get('shift', 0))
N = len(arm['files'])
names = [f[1] for f in arm['files']]


def carry(k, j, x, y):
    a, b = M[k]; c, d = M[j]
    z = ((x + .5 - sp.W / 2) / 2 + 1j * (y + .5 - sp.H / 2) / 2 - b) / a * c + d
    return 2 * z.real + sp.W / 2 - .5 + off, 2 * z.imag + sp.H / 2 - .5


def analyse(k, F):
    a = F[k]
    y, x, nb = sp.lone(a)
    v = a[y, x].astype(np.float32)
    c = sp.colour(x, y)
    g = c == 1
    e8 = np.stack([a[y + np.where(g, sp.GR[i][0], sp.RB[i][0]), x + np.where(g, sp.GR[i][1], sp.RB[i][1])] for i in range(8)])
    med = np.median(e8, 0)
    touch = np.full(len(y), -1e9)
    near = np.zeros(len(y), bool)
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            if dy or dx:
                s = a[y + dy, x + dx]
                near |= s >= sp.CLIP
                if abs(dy) < 2 and abs(dx) < 2:
                    base = np.median([a[y + dy + p, x + dx + q] for p in (-2, 2) for q in (-2, 0, 2)], 0)
                    touch = np.maximum(touch, s - base)
    share = np.full(len(y), -9.0)
    for j in (k - 2, k - 1, k + 1, k + 2):
        if j not in F or j not in M:
            continue
        X, Y = carry(k, j, x, y)
        X, Y = np.clip(np.round(X).astype(int), 4, sp.W - 5), np.clip(np.round(Y).astype(int), 4, sp.H - 5)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                s = F[j][Y + dy, X + dx]
                q = sp.colour(X + dx, Y + dy) == c
                near |= s >= sp.CLIP
                share = np.where(q, np.maximum(share, (s - med) / (v - med)), share)
    m = cv2.blur(np.maximum(a, 0).astype(np.float32), (9, 9))
    lit = cv2.dilate((m[::4, ::4] > 40).astype(np.uint8), np.ones((31, 31), np.uint8))
    dark = lit[np.minimum(y // 4, lit.shape[0] - 1), np.minimum(x // 4, lit.shape[1] - 1)] == 0
    t = share < 0.5
    pt = np.stack([a[yy - 3:yy + 4, xx - 3:xx + 4] for yy, xx in zip(y[t], x[t])]) if t.any() else np.zeros((0, 7, 7), np.int16)
    return np.c_[np.full(len(y), k), x, y, v, v - nb, med, share, touch / (v - med), near, dark][t], pt, (lit == 0).mean(), len(y)


F, R, P, S = {}, [], [], []
with ThreadPoolExecutor(3) as ex:
    fut = {k: ex.submit(sp.decode, arm['capture'], names[k]) for k in range(3)}
    for k in range(N):
        for j in range(max(0, k - 2), min(N, k + 3)):
            if j not in F:
                F[j] = fut.pop(j).result()
        if k + 3 < N:
            fut[k + 3] = ex.submit(sp.decode, arm['capture'], names[k + 3])
        F.pop(k - 3, None)
        if k not in M:
            print('frame', k, 'not placed')
            continue
        r, p, s, n = analyse(k, F)
        R.append(r); P.append(p); S.append(s)
        if k % 10 == 0:
            q = (r[:, 6] < .25) & (r[:, 8] == 0)
            print(k, 'lone', n, 'under a quarter', q.sum(), 'over 129 DN', (q & (r[:, 4] > 129)).sum(), 'dark share %.2f' % s, 'dark over 60 DN', (q & (r[:, 9] == 1) & (r[:, 4] > 60)).sum(), flush=True)
np.savez_compressed(sys.argv[1], rows=np.concatenate(R), patch=np.concatenate(P), dark=np.array(S), map=mp)
