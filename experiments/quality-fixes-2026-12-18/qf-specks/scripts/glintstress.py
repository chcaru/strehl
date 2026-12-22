"""qf-specks: can the rule take a real point of light on dark ground? Worst cases, planted.

    python -I glintstress.py <out txt> <stack name> <ordinal>

The smallest spot the lens can make (Airy over a photosite), in all four shots of a real group, 4000 a case, peak 300 to
12000 DN, on the group's dark ground. The subject moves between the shots by a jitter of 0.15 to 0.6 px rms an axis and
its light changes by up to `flicker`. The rule: over 129 DN and 8 sigma; the background in its own colour and over all
three, and the other shots, each under a tenth of the excess. As parked: share 0.25, no background test. This is the lane's copy of the test."""
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import optics_spot as O
import sp

out, stack, ordinal = sys.argv[1], sys.argv[2], int(sys.argv[3])
rng = np.random.default_rng(77)
g = sp.base(sp.STACKS[stack])[ordinal]
with ThreadPoolExecutor(4) as ex:
    A = list(ex.map(lambda f: sp.decode(sp.STACKS[stack], f), g['files']))
import cv2
dark = cv2.blur(A[0].astype(np.float32), (41, 41)) < 10
own = {tuple(int(v) for v in q[:3]) for q in sp.taken(sp.specks(A))}
L = []


def say(s):
    L.append(s)
    print(s, flush=True)


say('%s ordinal %d; dark ground share %.2f' % (stack, ordinal, dark.mean()))
for n in (11.8, 13.1, 18.5):
    E = {k: O.spot(n, lam) for k, lam in enumerate((0.59, 0.50, 0.44))}
    for only, name in ((None, 'white'), (2, 'blue')):
        for jit, flick in ((.15, 0), (.3, .2), (.6, .5)):
            B = [a.copy() for a in A]
            used, N = set(), 0
            near = np.zeros((sp.H, sp.W), bool)
            while N < 4000:
                x, y = rng.uniform(60, sp.W - 60), rng.uniform(60, sp.H - 60)
                c = (int(y) // 30, int(x) // 30)
                if c in used or not dark[int(y), int(x)]:
                    continue
                used.add(c)
                s = (300, 1500, 6000, 12000)[N % 4]
                N += 1
                near[int(y) - 6:int(y) + 7, int(x) - 6:int(x) + 7] = True
                for m in range(4):
                    cx, cy = x - sp.SEQ[m][1] + rng.normal(0, jit), y - sp.SEQ[m][0] + rng.normal(0, jit)
                    ix, iy = int(round(cx)), int(round(cy))
                    yy, xx = np.mgrid[iy - 4:iy + 5, ix - 4:ix + 5]
                    col = (xx & 1) + (yy & 1)
                    v = np.zeros(xx.shape)
                    for k in range(3):
                        if only is None or only == k:
                            v = np.where(col == k, s * (1 - flick * rng.random()) * O.at(E[k], xx - cx, yy - cy), v)
                    v = sp.GAIN100 * rng.poisson(v / sp.GAIN100)
                    w = B[m][iy - 4:iy + 5, ix - 4:ix + 5]
                    w[:] = np.minimum(w + np.round(v).astype(np.int16), 14848)
            r = sp.specks(B)
            q = near[r[:, 2].astype(int), r[:, 1].astype(int)] & (r[:, 7] == 0) & (r[:, 4] >= 129.3)
            q &= np.array([tuple(int(v) for v in k[:3]) not in own for k in r])
            r = r[q]
            med = np.array([np.median(np.delete(B[int(k[0])][int(k[2]) - 2:int(k[2]) + 3, int(k[1]) - 2:int(k[1]) + 3].ravel(), 12)) for k in r])
            a, b = r[:, 6] < .25, (r[:, 6] < .1) & (np.maximum(r[:, 5], med) < .1 * r[:, 4])
            say('N %4.1f %-5s jitter %.2f px, light down by up to %.1f: %5d lone sites over 129 DN; taken as parked %3d, with both conditions %3d; least share seen %.2f' % (
                n, name, jit, flick, len(r), a.sum(), b.sum(), r[:, 6].min() if len(r) else np.nan))
open(out, 'w', newline='\n').write('\n'.join(L) + '\n')
