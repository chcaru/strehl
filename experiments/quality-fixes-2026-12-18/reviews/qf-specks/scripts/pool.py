"""qf-review-specks: the pool of sites that is classified, in one shuffled list that does not say where a site came from.

    python -I pool.py <engine sites npy> <probe npz> <probe npz with the arm `all`> <out npy>

  1   every site the engine repaired on the beetle's pass 1 (all of them: no sample was needed)
  2   sites only other settings would take (probe arms nodim, parked, dim0.4, wit0.3, blind), all of them
  3   200 real points of light, drawn with seed 20261222 from the lone sites the other shots do see, matched to the
      strengths of 1 (nearest excess, with replacement of the pool, not of a site)
  4   the sites of 1 read 60 columns aside, on the same rows: nothing should stand there
Columns: plane, shot, x, y, source, excess. The order is shuffled with the same seed."""
import sys

import numpy as np

S = np.load(sys.argv[1])
z, a = np.load(sys.argv[2]), np.load(sys.argv[3])
rng = np.random.default_rng(20261222)
rows = [(s[0], s[1], s[2], s[3], 1, s[6]) for s in S]
have = {tuple(int(v) for v in r[:4]) for r in rows}
for n in ('nodim', 'parked', 'dim0.4', 'wit0.3', 'blind'):
    for h in z['hits_' + n]:
        k = tuple(int(v) for v in h[:4])
        if k not in have:
            have.add(k)
            rows.append((*k, 2, h[6]))
H = a['hits_all']
H = H[(H[:, 7] == 0)]
pl = {tuple(int(v) for v in h[:4]) for h in z['hits_nodim']}
H = H[[tuple(int(v) for v in h[:4]) not in pl for h in H]]
H = H[rng.permutation(len(H))]
used = np.zeros(len(H), bool)
for e in rng.choice(S[S[:, 7] == 0][:, 6], 200):
    d = np.where(used, 1e9, abs(H[:, 6] - e))
    j = int(np.argmin(d))
    used[j] = True
    rows.append((*H[j, :4].astype(int), 3, H[j, 6]))
for s in S[S[:, 7] == 0]:
    x = s[2] + 60 if s[2] < 9400 else s[2] - 60
    rows.append((s[0], s[1], x, s[3], 4, s[6]))
R = np.array(rows, np.int64)
R = R[rng.permutation(len(R))]
np.save(sys.argv[4], R)
print({k: int((R[:, 4] == k).sum()) for k in (1, 2, 3, 4)})
