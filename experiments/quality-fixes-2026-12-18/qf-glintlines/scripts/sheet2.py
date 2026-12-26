"""Line S2's blind sheets. sheet2.py <arm>: all windows' places mixed, four a sheet; two shots, then A and B, at three brightnesses. The key lies apart and is not printed."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
import cv2, random
from fin import *
a = sys.argv[1]; J = []; rng = random.Random(22612); H_, Z = 24, 4
for n in ('dragonfly', 'scarab', 'beetle'):
    F = ME/'fin'/n; X, Y = json.loads((F/'origin.json').read_text()); p, q = (np.load(F/f'{b}.npy', mmap_mode='r') for b in (a, a+'+guard3'))
    for i, o in enumerate(json.loads((ME/f'work/twelve-{n}-{a}3.json').read_text())):
        x, y = o['x']-X, o['y']-Y; c = np.s_[y-H_:y+H_, x-H_:x+H_]; s = np.s_[32-H_:32+H_, 32-H_:32+H_]; J.append((n, i, o, *(np.load(F/f's-{a}3-{i}-{w}.npy')[s] for w in ('line', 'layer')), np.array(p[c]), np.array(q[c])))
rng.shuffle(J); key = {}; rows = []; D = ME/'work/blind3'; D.mkdir(exist_ok=True)
def tone(v, g): v = np.clip(v*g, 0, 1); return np.uint8(255*np.where(v <= .0031308, 12.92*v, 1.055*np.maximum(v, 1e-9)**(1/2.4)-.055))
for m, (n, i, o, s1, s2, p, q) in enumerate(J, 1):
    flip = rng.random() < .5; A, B = (q, p) if flip else (p, q); key[m] = dict(window=n, i=i, x=o['x'], y=o['y'], shots=(o['line_shot'], o['layer_shot']), guard='A' if flip else 'B'); g = .45/max(np.percentile(p, 80), 1e-6); L = []
    for t, k in (('dark', 1/6), ('normal', 1), ('bright', 4)):
        for l, v in (('shot 1', s1), ('shot 2', s2), ('A', A), ('B', B)):
            u = np.pad(tone(v, g*k).repeat(Z, 0).repeat(Z, 1), ((16, 3), (0, 3), (0, 0))).copy(); cv2.putText(u, f'{m} {l} {t}', (2, 12), 0, .4, (255,)*3, 1); L.append(u)
        L.append(np.zeros((u.shape[0], 8, 3), np.uint8))
    rows.append(np.hstack(L))
    if len(rows) == 4 or m == len(J): cv2.imwrite(str(D/f'{a}-{(m+3)//4:02}.png'), np.vstack(rows)[..., ::-1]); rows = []
(ME/f'work/blind3-key-{a}.json').write_text(json.dumps(key, indent=1)); print(len(J), 'places')
