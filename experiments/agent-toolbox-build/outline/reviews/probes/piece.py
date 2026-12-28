from base import *
import json
# piece by piece on the scarab's three windows: a blurred thing against hairs, claws and leg edges (controls by lot: blobs of 60 to 2,300 px of thin parts of the animal)
K = json.load(open('kinds.json'))['scarab']; R = sorted(json.load(open('line1-scarab-master.json')), key=lambda r: -r['px']); ch = cv2.imread('C:/strehl-scratch/impl/wt/tb-review-outline/finishes/green-scarab-a2/chosen/outline.png', -1) > 8; b = np.load('body-scarab-master.npy', mmap_mode='r') > 0
far = (cv2.distanceTransform((~ch).astype(np.uint8), cv2.DIST_L2, 5) > 2.3) & b; k, cc = cv2.connectedComponents(far.astype(np.uint8), connectivity=8); half = ch[::2, ::2].astype(np.uint8); thin = ch & b & (cv2.dilate(cv2.erode(half, np.ones((13, 13), np.uint8)), np.ones((15, 15), np.uint8)).repeat(2, 0).repeat(2, 1) == 0) & (cv2.distanceTransform(ch.astype(np.uint8), cv2.DIST_L2, 5) > 2.5); rows = []; r = np.random.default_rng(3)
Lm = up(M0)
for w in ('300be2a', 'scarab', '0d51e89'):
    z = np.load(f'floor-{w}.npz'); x0, y0 = int(z['x0']), int(z['y0']); H, W = z['low'].shape; low, c4, at = z['low'], z['c4'], z['at4']; out = cv2.distanceTransform((~(ch | b)[y0:y0+H, x0:x0+W]).astype(np.uint8), cv2.DIST_L2, 5) > 60; g, gc = np.median(low[out]), np.median(c4[out]); e = np.asarray(Lm[y0:y0+H, x0:x0+W], np.float32).mean(-1); ge = np.median(e[out])
    f = lambda s, m: (float(np.median(low[s][m]) - g) * 14848, float(np.median(c4[s][m]) / gc), float(np.median(e[s][m]) - ge) * 14848)
    for kind in K:
        for i in map(int, K[kind].split()):
            q = R[i]; x, y, a, c = q['box']
            if q['kind'] != 'beyond' or not (x0 <= x and x + a < x0 + W and y0 <= y and y + c < y0 + H): continue
            u = cc[y:y+c, x:x+a]; u = u == np.bincount(u[u > 0]).argmax(); rows.append((kind[:22], i, *f(np.s_[y-y0:y-y0+c, x-x0:x-x0+a], u)))
    ys, xs = np.nonzero(thin[y0+40:y0+H-40, x0+40:x0+W-40])
    for j in r.choice(len(ys), 60, replace=False): y, x, d = ys[j] + y0 + 40, xs[j] + x0 + 40, int(r.integers(5, 25)); u = thin[y-d:y+d, x-d:x+d]; rows.append(('hair or claw, by lot', 0, *f(np.s_[y-d-y0:y+d-y0, x-d-x0:x+d-x0], u)))
import collections; T = collections.defaultdict(list); [T[q[0]].append(q[2:]) for q in rows]
for t, v in T.items(): v = np.array(v); print(f'{t:24} {len(v):4}  darkest shot, steps over ground, 5/50/95: {np.percentile(v[:,0],[5,50,95]).round(1)}  sharpness over the ground\'s: {np.percentile(v[:,1],[5,50,95]).round(1)}  merge light: {np.percentile(v[:,2],[5,50,95]).round(0)}')
A = np.array(T['hair or claw, by lot']); 
for t in T:
    if t.startswith('hair'): continue
    v = np.array(T[t]); 
    for q, name in ((0, 'darkest'), (1, 'sharpness')):
        lim = np.percentile(A[:, q], 5); print(f'  {t}: under the line that keeps 95 % of the hairs, by {name} ({lim:.1f}): {int((v[:, q] < lim).sum())} of {len(v)}')
    if t.startswith('a blurred'): print([(q[1], [round(float(s), 1) for s in q[2:]]) for q in rows if q[0] == t])
for lim in (2, 3, 4, 5, 8): print('line', lim, 'x the ground: blurred things under it', int((np.array(T['a blurred thing beside '.strip()] if 'a blurred thing beside '.strip() in T else T['a blurred thing beside'])[:, 1] < lim).sum()), 'of 8; hairs and claws by lot under it', int((A[:, 1] < lim).sum()), 'of 180')
KK = json.load(open('kinds.json'))
for n in KK:
    R = sorted(json.load(open(f'line1-{n}-master.json')), key=lambda r: -r['px']); b = np.load(f'body-{n}-master.npy', mmap_mode='r') > 0; L = np.load(f'lit-{n}-master.npz')['lit']; fin = {'scarab': 'green-scarab-a2', 'beetle': 'black-jewel-beetle-b-deep'}[n]; c0 = cv2.imread(f'C:/strehl-scratch/impl/wt/tb-review-outline/finishes/{fin}/chosen/outline.png', -1) > 8
    far = (cv2.distanceTransform((~c0).astype(np.uint8), cv2.DIST_L2, 5) > 2.3) & b; k, cc = cv2.connectedComponents(far.astype(np.uint8), connectivity=8)
    for kind in KK[n]:
        v = []
        for i in map(int, KK[n][kind].split()):
            q = R[i]
            if q['kind'] != 'beyond': continue
            x, y, a, c = q['box']; u = cc[y:y+c, x:x+a]; u = u == np.bincount(u[u > 0]).argmax(); v.append(((L[y:y+c, x:x+a][u].astype(np.float32) < 7).mean(), np.median(L[y:y+c, x:x+a][u].astype(np.float32))))
        if v: v = np.array(v); print(f'{n} {kind[:40]:40} {len(v):3} pieces; median light over the ground beside {np.median(v[:,1]):.1f} steps; pieces with over half their px under the call\'s own line of 7: {int((v[:,0] > .5).sum())}')
B2 = np.array(T[[t for t in T if t.startswith('ground between')][0]]); print('pockets under 20 x', int((B2[:, 1] < 20).sum()), 'of', len(B2), '; hairs under 20 x', int((A[:, 1] < 20).sum()), '; under 40', int((B2[:, 1] < 40).sum()), int((A[:, 1] < 40).sum())); print('the hairs under 4 x: their merge light', np.sort(A[A[:, 1] < 4][:, 2]).round(1))
