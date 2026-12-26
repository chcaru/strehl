"""Line S's sheet: the twelve places, dark and bright. sheet-s.py <subject> <arm> [blind]"""
import cv2, random
from fin import *
n, a = sys.argv[1:3]; blind = len(sys.argv) > 3; F = ME/'fin'/n; X, Y = json.loads((F/'origin.json').read_text()); L = json.loads((ME/f'work/twelve-{n}-{a}.json').read_text())
p, q = (np.load(F/f'{b}.npy', mmap_mode='r') for b in (a, a+'+guard')); H_, Z = 32, 3; rng = random.Random(7); key = []; cols = []
for i, o in enumerate(L):
    x, y = o['x']-X, o['y']-Y; x, y = min(max(x, H_), p.shape[1]-H_), min(max(y, H_), p.shape[0]-H_); s = np.s_[y-H_:y+H_, x-H_:x+H_]; sh = [np.load(F/f"s-{a}-{i}-{w}.npy") for w in ('line', 'layer')]
    ab = [('without', p[s]), ('with', q[s])]; rng.random() < .5 and blind and ab.reverse(); key.append(ab[0][0]); lab = ('A', 'B') if blind else (ab[0][0], ab[1][0]); ref = float(np.percentile(np.asarray(p[s])[..., 1], 60)); R = []
    for tone, k in (('dark', .35), ('bright', 3.)):
        for t, v in ((f"shot {o['line_shot']}", sh[0]), (f"shot {o['layer_shot']}", sh[1]), (lab[0], ab[0][1]), (lab[1], ab[1][1])):
            v = np.maximum(np.asarray(v, np.float32), 0)*k/(4*ref); v = np.uint8(255*np.clip(v/(1+.6*v), 0, 1)**(1/2.2)).repeat(Z, 0).repeat(Z, 1); v = np.pad(v, ((15, 1), (0, 3), (0, 0))).copy(); cv2.putText(v, f'{i+1} {t}', (2, 12), 0, .42, (255, 255, 255), 1); R.append(v)
    cols.append(np.vstack(R))
cv2.imwrite(str(ME/f"work/s-{n}-{a}{'-blind' if blind else ''}.png"), np.vstack([np.hstack(cols[:6]), np.hstack(cols[6:])])[..., ::-1])
if blind: (ME/f'work/s-{n}-{a}-key.json').write_text(json.dumps(key))
