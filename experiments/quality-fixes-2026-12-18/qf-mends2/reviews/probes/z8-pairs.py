"""Unnamed pairs for the reviewer's own eye, over all 38 discs that a shot can be asked at, and 6 checks: on the left the two shots that fit the ring best, then A and B, the final and the file from before, by a lot that is written to a file and not printed.
Checks: 3 twins and 3 where one side is the final and the other has its disc dulled. The disc's place is marked by ticks at the border, not on the picture. No coordinate stands on a card."""
import sys; sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0]); from importlib import import_module; z4 = import_module('z4-judge'); import numpy as np, json, cv2, secrets
O, D, rr, H, rms = z4.O, z4.D, z4.rr, z4.H, z4.rms; V = json.load(open(O / 'verdict.json')); rng = np.random.default_rng(secrets.randbits(64)); jobs = [(v['q'], 'pair') for v in V] + [(V[int(k)]['q'], c) for k, c in zip(rng.permutation(len(V))[:6], ['twin'] * 3 + ['dull'] * 3)]; key = {}; h = 17; z = 9; by = {v['q']: v for v in V}
for n, k in enumerate(rng.permutation(len(jobs)), 1):
    q, c = jobs[k]; d = D[q]; K = z4.cut('final', d); B = np.load(O / f'bef-{q}.npy'); part = np.abs(K - B).max(-1); near = (part < .5) & (rr > d['r'] + 1) & (rr < d['r'] + 9); e = []
    if c == 'twin': B = K.copy()
    if c == 'dull': m = np.clip(d['r'] + 1 - rr, 0, 1)[..., None]; B = K - .5 * m * (K - cv2.GaussianBlur(K, (0, 0), 3))
    for f in O.glob(f'fs-*-{q}.npy'): S = np.float32(np.load(f)) / 257; e.append((rms(K - S, near), f.name, S))
    e.sort(key=lambda x: x[0]); a = bool(rng.integers(2)); s = np.s_[H - h:H + h + 1, H - h:H + h + 1]; cells = [e[0][2], e[1][2]] + ([K, B] if a else [B, K]); gain = 255 / max(60, float(np.percentile(np.maximum(K[s], B[s]), 99.5))); gain = min(gain, 2.5)
    r = np.hstack([np.pad(np.uint8(np.clip(v[s] * gain, 0, 255)).repeat(z, 0).repeat(z, 1), ((18, 10), (8, 8), (0, 0))) for v in cells]); w = r.shape[1] // 4
    for i in range(4): cx = i * w + 8 + h * z + z // 2; cv2.line(r, (cx - d['r'] * z, 18 + (2 * h + 1) * z + 3), (cx + d['r'] * z, 18 + (2 * h + 1) * z + 3), (255, 255, 0), 3); cv2.line(r, (i * w + 3, 18 + h * z + z // 2 - d['r'] * z), (i * w + 3, 18 + h * z + z // 2 + d['r'] * z), (255, 255, 0), 3); cv2.putText(r, ['shot', 'shot, the next best', 'A', 'B'][i] + (f'   card {n}' if i == 0 else ''), (i * w + 10, 13), 0, .45, (255,) * 3, 1, cv2.LINE_AA)
    cv2.imwrite(str(O / f'pair-{n:02d}.png'), r[..., ::-1]); key[n] = dict(q=q, kind=c, A='final' if a else 'before')
json.dump(key, open(O / 'pairs-key.json', 'w')); im = [cv2.imread(str(O / f'pair-{n:02d}.png')) for n in range(1, len(jobs) + 1)]
for i in range(0, len(im), 5): cv2.imwrite(str(O / f'pairs-{i // 5}.png'), np.vstack(im[i:i + 5]))
print('cards', len(jobs))
