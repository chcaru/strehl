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
    for t, k in (('normal', 1), ('dark', 1/6), ('bright', 4)):
        for l, v in (('shot 1', s1), ('shot 2', s2), ('A', q if flip else p), ('B', p if flip else q)):
            u = np.pad(tone(v, g*k).repeat(Z, 0).repeat(Z, 1), ((16, 3), (0, 3), (0, 0))).copy(); cv2.putText(u, f'{i} {l} {t}', (2, 12), 0, .4, (255,)*3, 1, cv2.LINE_AA); line.append(u)
        line.append(np.zeros((u.shape[0], 8, 3), np.uint8))
    rows.append(line)
# two images a sheet of four rows: normal + dark side by side is wide, so normal and dark stand in one row, bright in its own small sheet
for m in range(0, len(rows), 3):
    cv2.imwrite(str(B/f's-{m//3+1:02}.png'), np.vstack([np.vstack([np.hstack(r[:5]+r[5:9]), np.hstack(r[10:14]+[np.zeros((r[0].shape[0], sum(q.shape[1] for q in r[:9])-sum(q.shape[1] for q in r[10:14]), 3), np.uint8)])]) for r in rows[m:m+3]])[..., ::-1])
(G/'r2/keyA.json').write_text(json.dumps(K, indent=1)); print(len(J), 'rows')
