"""The glints' tops in the copy's pictures over their own sharp plane's: median, and how many lie under 0.7. Green, the greatest 2 x 2 mean within 2 px of the merge's grid.
    python -B tops.py <subject> <arm> ..."""
from sim import *
name, arms = sys.argv[1], sys.argv[2:]
P = np.load('G:/strehl-work/qf-glintrule/fin/beetle/glints.npz' if name == 'beetle' else 'G:/strehl-work/qf-joinblack/fin/%s/found.npz' % name)['P'].astype(int)
top = lambda g: np.array([g[i // 2 - 2:i // 2 + 3, j // 2 - 2:j // 2 + 3].max() for i, j, _ in P])
two = lambda g: cv2.blur(g, (2, 2))
ref = np.zeros(len(P))
for q, _, v in planes(name, (1, 2)):
    k = P[:, 2] == q
    if k.any():
        ref[k] = top(two(.5 * (v[0] + v[1])))[k]
for a in arms:
    r = top(two(np.load(OUT / ('%s-%s.npy' % (name, a)))[..., 1])) / ref
    print(name, a, 'tops median %.3f, 10 %% %.2f, 90 %% %.2f, under 0.7: %d of %d' % (*np.percentile(r, [50, 10, 90]), (r < .7).sum(), len(r)))
