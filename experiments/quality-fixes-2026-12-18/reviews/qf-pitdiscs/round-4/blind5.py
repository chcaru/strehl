"""Single crops in an order by lot. The rule for my ten: a lot (seed 2512) among px where round 4 acts (mask over a half), evidence and a sharp plane in the block (usable of blocks.npz), 300 px in from the cut edge, light over 40 DN, 150 px apart; five a window. The key goes to a file that I read last."""
import json, numpy as np, cv2; from sheet import *; from orient import grid
rng = np.random.default_rng(2512); P = [('scarab', *p) for p in ((4371, 4937), (4290, 4640), (4500, 4720), (4484, 5320), (3950, 3950))] + [('beetle', 4950, 3580), ('beetle', 4587, 3810)]
for W in ('scarab', 'beetle'):
    z = np.load(f'G:/strehl-work/qf-review-pitdiscs-3/run/{W}/out/blocks.npz'); m = grid(np.load(REF + W + '-q3-r4-mask.npy')) > .5; ok = np.zeros(m.shape, bool); h, wd = z['s2'].shape; u = (z['common'] > .7) & (z['light'] > 40) & (z['s2'] > 1); ok[:h * 24, :wd * 24] = u.repeat(24, 0).repeat(24, 1); ok &= m; e = np.zeros_like(ok); e[300:-300, 300:-300] = 1; i, j = np.nonzero(ok & e); got = []
    while len(got) < 5:
        q = rng.integers(len(i)); a = (AT[W][0] + int(j[q]), AT[W][1] + int(i[q]))
        if all(max(abs(a[0] - b[0]), abs(a[1] - b[1])) >= 150 for b in got): got.append(a)
    P += [(W, *a) for a in got]
A = {(W, n): np.load(REF + W + PIC[n] + '.npy', mmap_mode='r') for W in ('scarab', 'beetle') for n in PIC}; C = [(p, n) for p in P for n in PIC]; o = rng.permutation(len(C)); key = {}
for s in range(0, len(C), 12):
    ims = []
    for q, i in enumerate(o[s:s + 12]):
        (W, x, y), n = C[i]; top = float(np.clip(5 * np.median(cut(A[W, 'today'], x, y, 32, AT[W])[..., 1]), 150, 8000)); im = np.pad(show(cut(A[W, n], x, y, 32, AT[W]), top).repeat(6, 0).repeat(6, 1), ((0, 6), (0, 6), (0, 0)), constant_values=90).copy(); cv2.putText(im, str(s + q + 1), (4, 18), 0, .6, (255, 0, 255), 2); ims.append(im); key[s + q + 1] = (W, x, y, n)
    while len(ims) < 12: ims.append(np.full_like(ims[0], 90))
    cv2.imwrite(f'../tmp/blind5-{s // 12 + 1}.png', np.concatenate([np.concatenate(ims[a:a + 4], 1) for a in (0, 4, 8)])[..., ::-1])
json.dump(key, open('../tmp/blind5-key.json', 'w'))
