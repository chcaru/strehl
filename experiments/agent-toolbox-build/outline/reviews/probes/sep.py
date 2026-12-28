from base import *
import json, os
# does the light of the single shots tell a hair from the glow and the ground between hairs, where the merge's own light cannot? AUC: .5 is chance, 1 is told every time
K = json.load(open('kinds.json')); WIN = {'scarab': ['300be2a', 'scarab', '0d51e89'], 'beetle': ['beetle']}
def auc(p, q): z = np.concatenate([p, q]); o = np.argsort(np.argsort(z, kind='stable'), kind='stable') + 1.; return (o[:len(p)].sum() - len(p) * (len(p) + 1) / 2) / (len(p) * len(q))
for n, fin, M in (('scarab', 'green-scarab-a2', M0), ('beetle', 'black-jewel-beetle-b-deep', G + 'qf-c27/masters/black-jewel-beetle/ring-floor-hits/master.tiff')):
    R = sorted(json.load(open(f'line1-{n}-master.json')), key=lambda r: -r['px']); ch = cv2.imread(f'C:/strehl-scratch/impl/wt/tb-review-outline/finishes/{fin}/chosen/outline.png', -1) > 8; b = np.load(f'body-{n}-master.npy', mmap_mode='r') > 0; L = np.load(f'lit-{n}-master.npz')['lit']; m = up(M)
    D = tifffile.TiffFile(M.replace('master.tiff', 'result.depth.tif')).asarray()[1]; D = np.rot90(D)
    far = (cv2.distanceTransform((~ch).astype(np.uint8), cv2.DIST_L2, 5) > 2.3) & b; inn = cv2.distanceTransform(ch.astype(np.uint8), cv2.DIST_L2, 5); lab = np.zeros(ch.shape, np.uint8)
    k, cc = cv2.connectedComponents(far.astype(np.uint8), connectivity=8); names = list(K[n]); 
    for t, w in enumerate(names):
        if 'taken in' in w or 'hand' in w:
            for i in K[n][w].split():
                r = R[int(i)]
                if r['kind'] == 'beyond': x, y, a, c = r['box']; s = np.s_[y:y+c, x:x+a]; u = np.bincount(cc[s][cc[s] > 0]).argmax(); lab[s][cc[s] == u] = t + 1
    P, Q, T = {}, {}, []
    for w in WIN[n]:
        if not os.path.exists(f'floor-{w}.npz'): continue
        z = np.load(f'floor-{w}.npz'); x0, y0 = int(z['x0']), int(z['y0']); H, W = z['low'].shape; s = np.s_[y0:y0+H, x0:x0+W]; e = np.asarray(m[s], np.float32).max(-1) * 14848; e = cv2.GaussianBlur(e, (0, 0), 1.2); out = cv2.distanceTransform((~(ch[s] | b[s])).astype(np.uint8), cv2.DIST_L2, 5) > 60
        F = {'the merge': e, 'the shot sharpest near by (4 px)': z['at4'], 'the shot sharpest near by (10 px)': z['at10'], 'the darkest shot': z['low'], 'how sharp at best (4 px)': z['c4'], 'the depth file, how sharp': cv2.resize(D, (6336, 9504), interpolation=cv2.INTER_NEAREST)[s]}
        g = {q: float(np.median(v[out])) if out.any() else 0 for q, v in F.items()}; print(n, w, 'ground', {q: round(v, 5) for q, v in g.items()})
        an = ch[s] & b[s] & (inn[s] < 9) & (inn[s] > 2.5); gr = lab[s]
        for q, v in F.items(): P.setdefault(q, []).append((v - (g[q] if 'sharp at' not in q and 'depth' not in q else 0))[an]); Q.setdefault(q, []).append((v - (g[q] if 'sharp at' not in q and 'depth' not in q else 0))[gr > 0])
        T.append(gr[gr > 0])
    P = {q: np.concatenate(v) for q, v in P.items()}; Q = {q: np.concatenate(v) for q, v in Q.items()}; T = np.concatenate(T); r = np.random.default_rng(1)
    for t in [0] + list(range(1, len(names) + 1)):
        o = np.flatnonzero((T == t) if t else (T > 0)); 
        if len(o) < 300: continue
        # animals' px of the same light in the merge
        ea, eg = np.log(np.maximum(P['the merge'], 1)), np.log(np.maximum(Q['the merge'][o], 1)); bins = np.linspace(0, 8, 33); ha, hg = np.digitize(ea, bins), np.digitize(eg, bins); pick = []; keep = []
        for c in np.unique(hg):
            j, i = np.flatnonzero(ha == c), np.flatnonzero(hg == c); 
            if len(j) >= 20: pick.append(r.choice(j, len(i))); keep.append(i)
        if not pick: continue
        pick, keep = np.concatenate(pick), o[np.concatenate(keep)]; print(f'{n:7} {"all" if not t else names[t-1]:62} px {len(keep):6}', ' '.join(f'{q}: {auc(P[q][pick], Q[q][keep]):.2f};' for q in P))
