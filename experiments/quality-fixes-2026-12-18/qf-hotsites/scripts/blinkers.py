"""qf-hotsites: sites that are hot in some shots only, from a whole-pass scan (scan.py).

    python blinkers.py <scan npz> <hot-sites.txt> <warp map> <out json>

Candidates: not mapped, standing out by the rule's 3 sigma in 10 to 60 % of the pass's single shots, at places where the
picture moves by at least 60 px over the pass, so that no glint can stay for 10 % of the shots (43 shots, eleven
planes; textured skin can still pass many). Printed by the mean excess over the shots; the list goes to series.py with the mapped sites of 20 DN or more."""
import json
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import paths

z = np.load(sys.argv[1])
n, frames = z['n_top'], int(z['frames'])
S = np.loadtxt(sys.argv[2], skiprows=2, ndmin=2)
S = S[(S[:, 2] + S[:, 3]) / 2 >= 20]
m = (n >= .1 * frames) & (n <= .6 * frames)
y, x = np.nonzero(m)
e = z['sum_ex'][y, x] / frames
P = paths.placements(sys.argv[3])
k = sorted(P)
X, Y = paths.forward(x, y, {i: P[i] for i in (k[0], k[len(k) // 2], k[-1])}, 1.0)
far = np.hypot(np.ptp(X, 0), np.ptp(Y, 0)) >= 60
mapped = {(int(a), int(b)) for a, b in S[:, :2]}
keep = far & np.array([(int(a), int(b)) not in mapped for a, b in zip(x, y)])
x, y, e = x[keep], y[keep], e[keep]
c = n[y, x] / frames
print('stand out in 10 to 60 %% of %d shots: %d places; by mean excess over all shots:' % (frames, len(x)),
      {t: int((e >= t).sum()) for t in (2, 5, 10, 20, 40)})
o = np.argsort(-e)[:120]
for i in o[:40]:
    print(int(x[i]), int(y[i]), 'mean excess %.1f, share of shots %.2f' % (e[i], c[i]))
out = [dict(x=int(a), y=int(b), mapped=True) for a, b in S[:, :2]] + [dict(x=int(x[i]), y=int(y[i]), mapped=False) for i in o]
if not any((s['x'], s['y']) == (2547, 6206) for s in out):
    print('(2547, 6206) is not among them:', int(n[6206, 2547]), 'of', frames, 'shots; added by hand')
    out.append(dict(x=2547, y=6206, mapped=False))
json.dump(out, open(sys.argv[4], 'w', newline='\n'))
