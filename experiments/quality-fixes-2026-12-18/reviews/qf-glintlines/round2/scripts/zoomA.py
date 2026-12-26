import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(3)
"""The blind sheets of rule.txt: decks S, D, G shuffled together. The key is written apart and not printed."""
sys.path.insert(0, 'G:/strehl-work/qf-review-glintlines/py'); import random, cv2; from w import *
rng = random.Random(662147); D = json.loads((G/'r2/places-author.json').read_text()); B = G/'r2/blindA'; B.mkdir(exist_ok=True); Z, HF = 4, 24; J = []; K = {}
def tone(v, g): v = np.clip(v*g, 0, 1); return (255*np.where(v <= .0031308, 12.92*v, 1.055*np.maximum(v, 1e-9)**(1/2.4)-.055)).astype(np.uint8)
for n in D:
    X, Y = corner(WIN[n]); A = {a: np.load(R/f'qf-glintlines/fin/{n}'/dict(today='today.npy', r1='today+guard.npy', r2='today+guard3.npy')[a], mmap_mode='r') for a in ('today', 'r1', 'r2')}; which = json.loads((G/f'r2/shots/{n}/which.json').read_text())
    for deck, (a, b) in dict(S=('today', 'r2'), D=('r1', 'r2'), G=('today', 'r2')).items():
        for x, y, v in D[n].get(deck, []):
            c = np.s_[y-Y-HF:y-Y+HF, x-X-HF:x-X+HF]; s = [np.load(G/f'r2/shots/{n}/{x}-{y}-{k}.npy')[44-HF:44+HF, 44-HF:44+HF] for k in which[f'{x},{y}']]; J.append((n, deck, x, y, which[f'{x},{y}'], a, b, *s, np.array(A[a][c]), np.array(A[b][c])))
rng.shuffle(J); rows = []
for i, (n, deck, x, y, ks, a, b, s1, s2, p, q) in enumerate(J, 1):
    flip = rng.random() < .5; K[i] = dict(window=n, deck=deck, x=x, y=y, shots=ks, A=b if flip else a, B=a if flip else b); g = .45/max(np.percentile((p+q)/2, 80), 1e-6); line = []
    for t, k in (('mid', 1/2), ('dark', 1/8)):
        for l, v in (('shot', s1), ('A', q if flip else p), ('B', p if flip else q)):
            u = np.pad(tone(v[8:40, 8:40], g*k).repeat(7, 0).repeat(7, 1), ((14, 2), (0, 4), (0, 0))).copy(); cv2.putText(u, f'{i} {l} {t}', (2, 11), 0, .4, (255,)*3, 1, cv2.LINE_AA); line.append(u)
        line.append(np.zeros((u.shape[0], 8, 3), np.uint8))
    rows.append(np.hstack(line))
for m in range(0, len(rows), 6): cv2.imwrite(str(B/f'z-{m//6+1:02}.png'), np.vstack(rows[m:m+6])[..., ::-1])
print(rows[0].shape); (G/'r2/keyA2.json').write_text(json.dumps(K, indent=1)); print(len(J), 'rows')
