"""The cases for the record: 64 px at native size, and the same 64 px with each px drawn 3 x 3.  python final.py"""
import json, pathlib, numpy as np, cv2, bench; from orient import AT
O = pathlib.Path('G:/strehl-work/qf-review-pitfit/out'); H = 32; R = []
C = [('dragonfly', 1820, 5552, 52, 36, 'A lit hair blunted'), ('dragonfly', None, 1339, 62, 68, 'B hair won over a glint'), ('dragonfly', 3155, 4707, 110, 104, 'C fine ridge painted flat'), ('beetle', 5294, 3247, 68, 60, 'D lit edge blunted')]
for W, x, y, p, g, name in C:
    X, Y = AT[W]; 
    if x is None: o = json.load(open(O / f'{W}-t5.json'))[y]; x, y = o['xy']; print(name, x, y, o['v'])
    w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / W).wide; s = np.s_[y - Y - H:y - Y + H, x - X - H:x - X + H]; c = [('plane %d' % p, w.planes[p][s]), ('plane %d' % g, w.planes[g][s])] + [(n, np.load(O / f'{W}-m-{f}.npy', mmap_mode='r')[s]) for n, f in (('layer off', 'off'), ('layer on, default', 'on'), ('with the ring switch', 'ring'))]; r = np.asarray(c[2][1]).astype(float); k = .3 / max(np.median(r[..., 1]), 5); m = np.median(r.reshape(-1, 3), 0); wb = .5 + .5 * m.mean() / np.maximum(m, 1); q = [(n, (255 * np.minimum((lambda z: z / (1 + z) * 1.25)(np.maximum(np.asarray(a).astype(float) * wb, 0) * k), 1) ** (1 / 1.8)).astype(np.uint8)) for n, a in c]
    big = [cv2.putText(np.pad(a.repeat(3, 0).repeat(3, 1), ((16, 2), (0, 3), (0, 0))).copy(), n, (2, 12), 0, .38, (255, 255, 255), 1) for n, a in q]; small = np.zeros((big[0].shape[0], 5 * 68, 3), np.uint8)
    for i, (n, a) in enumerate(q): small[16 + 64:16 + 128, i * 68:i * 68 + 64] = a
    cv2.putText(small, f'{name}: {W} {x},{y}', (2, 60), 0, .38, (255, 255, 255), 1); R.append(np.hstack(big + [small]))
cv2.imwrite('../crops/hair-cases.png', np.vstack(R)[..., ::-1])
