"""many-renders.py: the same glints in every finished render of this stack that lies on the PC (all read only)."""
import numpy as np, tifffile, cv2
S, Z = 260, 1                                                 # 1:1; the other sheet was made with 130, 3
R = 'G:/strehl-work/qf-glintring/out/%s/master.tiff'
P = {'bare1': np.load('G:/strehl-work/tb3-eye-and-hand/bare1/master.npy', mmap_mode='r'),
     'c20': tifffile.memmap('C:/strehl-scratch/impl/restack/green-scarab/master.tiff', mode='r'),
     **{k: tifffile.memmap(R % (k + '-gs'), mode='r') for k in ('off', 'c26', 'ring', 'both')},
     'hazefloor': tifffile.memmap('G:/strehl-work/qf-hazefloor/runs/f-gs/master.tiff', mode='r')}


def show(c, ev):
    c = np.maximum(c * 2 ** ev, 0); m = c.max(-1, keepdims=True) + 1e-9; c = np.clip(c * (m / (1 + m) * (1 + m / 64)) / m, 0, 1)
    return (np.where(c < .0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - .055)[..., ::-1] * 255 + .5).astype(np.uint8)


rows = []
for y, x, ev in [(2936, 7424, 1.5), (3200, 6896, .5), (3300, 4900, 0.), (1200, 3500, 1.5)]:
    row = []
    for k, m in P.items():
        im = cv2.resize(show(np.array(m[y:y + S, x:x + S]), ev), None, fx=Z, fy=Z, interpolation=cv2.INTER_NEAREST)
        if not rows: cv2.putText(im, k, (6, 26), 0, .8, (255, 255, 255), 2)
        row.append(im)
    rows.append(np.hstack(row))
cv2.imwrite('G:/strehl-work/agent-develop-scarab/look/many-renders-1to1.png', np.vstack(rows))
c = P['c20']
for k, m in P.items(): print(k, 'same shape', m.shape, 'equal to c20 in 5 tiles: %.3f' % np.mean([(np.array(m[y:y + 300, x:x + 300]) == np.array(c[y:y + 300, x:x + 300])).mean() for y, x in [(3200, 5000), (3200, 7800), (1000, 2000), (2300, 4200), (4200, 5200)]]))

