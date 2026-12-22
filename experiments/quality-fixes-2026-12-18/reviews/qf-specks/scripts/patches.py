"""qf-review-specks: small windows round a list of sites, from every frame that saw the place.

    python -I patches.py <capture> <run with groups json> <warp map> <sites npy> <out npz> [reach in planes, 2]

sites: rows (plane, shot, x, y, ...). For site i, relative plane d and shot k the window is 17 x 17 sites centred on the
same-colour sample nearest to where that shot saw the scene point (the parity is kept: a window's centre has the site's own
colour, so the centre sample is comparable; at most one site off in x or y, which a window of +-2 covers).
base[i, d + reach, k] and short[i, d + reach, k], DN over black, int16; -32768 where the frame does not exist."""
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import cap

folder = cap.CAPS.get(sys.argv[1], sys.argv[1])
OFFS, M = cap.offsets(sys.argv[2]), cap.read_map(sys.argv[3])
S = np.load(sys.argv[4])
out, R = sys.argv[5], int(sys.argv[6]) if len(sys.argv) > 6 else 2
base, short = cap.tiers(folder)
order = sorted(base)
N, HW = len(S), 8
B = np.full((N, 2 * R + 1, 4, 17, 17), -32768, np.int16)
C = B.copy()
POS = np.full((N, 2 * R + 1, 4, 2), np.nan, np.float32)
jobs = defaultdict(list)
for i, s in enumerate(S):
    p, m, x, y = (int(v) for v in s[:4])
    o = OFFS[p][0] or cap.OFF
    for d in range(-R, R + 1):
        q = p + d
        if not 0 <= q < len(order) or q not in M or p not in M:
            continue
        u, v = cap.between(M, p, q, x - o[m][0], y - o[m][1])
        oq = OFFS[q][0] or cap.OFF
        for k in range(4):
            a, b = u + oq[k][0], v + oq[k][1]
            POS[i, d + R, k] = a, b
            # the nearest site of the same parity (a green site keeps its own of the two green lattices)
            cx, cy = x % 2 + 2 * round((a - x % 2) / 2), y % 2 + 2 * round((b - y % 2) / 2)
            if (x + y) % 2:                                  # either green lattice will do: take the nearer
                cx2, cy2 = (x + 1) % 2 + 2 * round((a - (x + 1) % 2) / 2), (y + 1) % 2 + 2 * round((b - (y + 1) % 2) / 2)
                if (cx2 - a) ** 2 + (cy2 - b) ** 2 < (cx - a) ** 2 + (cy - b) ** 2:
                    cx, cy = cx2, cy2
            if d == 0 and k == m:
                cx, cy = x, y
            if HW <= cx < cap.W - HW and HW <= cy < cap.H - HW:
                jobs[(q, k)].append((i, d + R, int(cx), int(cy)))


def work(job):
    (q, k), L = job
    for tier, dst in ((base, B), (short, C)):
        g = tier.get(order[q])
        if g is None:
            continue
        a = cap.decode(folder, g['files'][k])
        for i, d, cx, cy in L:
            dst[i, d, k] = a[cy - HW:cy + HW + 1, cx - HW:cx + HW + 1]


with ThreadPoolExecutor(5) as ex:
    for n, _ in enumerate(ex.map(work, sorted(jobs.items()))):
        if n % 100 == 0:
            print(n, 'of', len(jobs), flush=True)
T = np.array([[short[order[int(s[0]) + d]]['t'] if 0 <= int(s[0]) + d < len(order) and order[int(s[0]) + d] in short else np.nan
               for d in range(-R, R + 1)] for s in S])
np.savez(out, sites=S, base=B, short=C, pos=POS, t=base[order[0]]['t'], ts=T)
