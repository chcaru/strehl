"""The blind sheets: one picture a place. Two real shots (one sharp at the glint, one sharp round it), then the arms shuffled, A to D."""
import sys, os, random; sys.argv = ['x', 'scarab']; from w import *
H = G/'bench'; os.environ.update(BENCH_STORE=str(H), BENCH_PROGRAM=str(EXE), BENCH_AUTHOR='tb-review-window-finish', TEMP=str(G/'temp'), TMP=str(G/'temp'), LOCALAPPDATA=str(G/'local'))
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-review-window-finish/scripts'); import bench, cv2; from bench import develop
rng = random.Random(77123); keyf = {}; B = G/'blind'; B.mkdir(exist_ok=True); n = 0
places = []
for name in ('scarab', 'dragonfly'):
    e = {'renders': [str(MASTER[name])], 'turn': 1}
    if name == 'scarab': e['settings'] = str(H/'scarab-edits.json')
    (H/'stacks.json').write_text(json.dumps({'stacks': {name: e}})); S = bench.stack(name); X, Y = corner(WIN[name]); own = .5 if name == 'scarab' else 0.
    Z = np.load(G/'cols'/f'stackcrops-{name}.npz'); ks = list(Z['ks']); best = json.loads((G/'cols'/f'shots-{name}.json').read_text()); A = {}
    arms = {'scarab': ['today', 'pit-cure', 'pit-cure-ring-8', 'join-mended'], 'dragonfly': ['today', 'layer-off', 'ring-8']}[name]
    def lay(a, x0, y0, trim=0):
        def f(p):
            o = p.light.copy(); (px, py), (h, w) = p.at, a.shape[:2]; q0, r0, q1, r1 = max(px, x0+trim), max(py, y0+trim), min(px+o.shape[1], x0+w-trim), min(py+o.shape[0], y0+h-trim)
            if q0 < q1 and r0 < r1: o[r0-py:r1-py, q0-px:q1-px] = a[r0-y0:r1-y0, q0-x0:q1-x0]
            return o
        return f
    order = list(best); rng.shuffle(order)
    for key in order:
        x, y = map(int, key.split('-')); n += 1; mix = arms[:]; rng.shuffle(mix); keyf[f'place-{n:02}'] = dict(subject=name, at=(x, y), **{'ABCD'[i]: a for i, a in enumerate(mix)}, shots=best[key]); R_ = 30; K = 6
        fs = [lay(Z[key][ks.index(best[key][q])], x-40, y-40) for q in ('glint', 'ground')]+[lay(np.load(G/'cols'/name/f'{a}.npy'), X, Y, 112) for a in mix]
        cols = []
        for f, t in zip(fs, ['shot 1 (sharp in the middle)', 'shot 2 (sharp round it)']+list('ABCD')[:len(mix)]):
            ims = [(np.asarray(develop(f, {'exposure': ev}, like=S).crop((x-R_, y-R_, 2*R_, 2*R_)))/257).round().astype(np.uint8).repeat(K, 0).repeat(K, 1) for ev in (own, own-2.5, own+2)]
            hd = np.zeros((26, 2*R_*K, 3), np.uint8); cv2.putText(hd, t, (4, 19), 0, .55, (255,)*3, 1, cv2.LINE_AA); cols.append(np.pad(np.vstack([hd]+[np.pad(i, ((0, 6), (0, 0), (0, 0))) for i in ims]), ((0, 0), (0, 6), (0, 0))))
        cv2.imwrite(str(B/f'place-{n:02}.png'), np.hstack(cols)[..., ::-1]); print(n, flush=True)
(G/'cols/blind-key.json').write_text(json.dumps(keyf, indent=1))
