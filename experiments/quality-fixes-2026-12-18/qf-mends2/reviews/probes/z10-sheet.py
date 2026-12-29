"""A named sheet: the discs that both the measure and the eye call farther. Shot through the whole finish, the final (disc), the file from before."""
import sys; sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0]); from importlib import import_module; z4 = import_module('z4-judge'); import numpy as np, json, cv2
O, D, H = z4.O, z4.D, z4.H; R = [r for r in json.load(open(O / 'rows-final.json')) if r['says'] == r['eye'] == 'FARTHER' and r['judged']]; h, z, im = 17, 8, []
for r in R:
    q = r['q']; s = np.s_[H - h:H + h + 1, H - h:H + h + 1]; c = [np.load(O / f'top-{q}.npy'), z4.cut('final', D[q]), np.load(O / f'bef-{q}.npy')]; g = min(2.5, 255 / max(60, np.percentile(np.maximum(c[1][s], c[2][s]), 99.5)))
    p = np.hstack([np.pad(np.uint8(np.clip(v[s] * g, 0, 255)).repeat(z, 0).repeat(z, 1), ((20, 4), (4, 4), (0, 0))) for v in c]); w = p.shape[1] // 3
    for i, t in enumerate((f"{r['x']},{r['y']}  shot {r['plane']}", 'final, with the disc', 'before the disc')): cv2.putText(p, t, (i * w + 6, 14), 0, .45, (255,) * 3, 1, cv2.LINE_AA); cv2.circle(p, (i * w + 4 + h * z + z // 2, 20 + h * z + z // 2), int((r['r'] + 4) * z), (255, 255, 255), 1, cv2.LINE_AA)
    im.append(p)
im += [np.zeros_like(im[0])] * (len(im) % 2); F = O.parents[1] / 'for-the-root/scarab-seven-discs.png'; cv2.imwrite(str(F), np.vstack([np.hstack(im[i:i + 2]) for i in range(0, len(im), 2)])[..., ::-1]); print(len(R), F)
for a in R: print(a['x'], a['y'], 'r', a['r'], 'neighbours:', [(D[b]['x'], D[b]['y'], D[b]['r']) for b in range(len(D)) if b != a['q'] and np.hypot(D[b]['x'] - a['x'], D[b]['y'] - a['y']) < D[b]['r'] + a['r'] + 6])
