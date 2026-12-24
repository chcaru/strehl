"""ring-or-both.py: candidate 20, ring alone, ring with rim: where the last two differ most, at 1:1 (top) and 4x."""
import numpy as np, tifffile, cv2
R = 'G:/strehl-work/qf-glintring/out/%s-gs/master.tiff'
P = {'c20 (today)': tifffile.memmap('C:/strehl-scratch/impl/restack/green-scarab/master.tiff', mode='r'),
     'ring': tifffile.memmap(R % 'ring', mode='r'), 'both': tifffile.memmap(R % 'both', mode='r')}
A, B = P['ring'], P['both']
s = []; n = 0
for y in range(0, 6336, 96):
    a, b = np.array(A[y:y + 96]), np.array(B[y:y + 96]); d = np.abs(a - b).max(-1); n += (d > 0).sum()
    e = np.abs(np.cbrt(np.maximum(a, 0)) - np.cbrt(np.maximum(b, 0))).max(-1)
    for x in range(0, 9504, 96): s.append((float(e[:, x:x + 96].mean()), y, x))
s.sort(reverse=True); print('ring and both differ in %.2f %% of pixels' % (100 * n / 6336 / 9504)); print(s[:6])
rng = np.random.default_rng(1); lit = [q for q in s if q[0] > 1e-3]; pick = [s[0], s[3], s[12], lit[len(lit) // 4]]


def show(c, ev):
    c = np.maximum(c * 2 ** ev, 0); m = c.max(-1, keepdims=True) + 1e-9; c = np.clip(c * (m / (1 + m) * (1 + m / 64)) / m, 0, 1)
    return (np.where(c < .0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - .055)[..., ::-1] * 255 + .5).astype(np.uint8)


rows = []
for i, (_, y, x) in enumerate(pick):
    print('crop', i, 'master x', x, 'y', y); row = []
    for k, m in P.items():
        c = show(np.array(m[y:y + 96, x:x + 96]), .7); im = cv2.resize(c, None, fx=5, fy=5, interpolation=cv2.INTER_NEAREST)
        if i == 0: cv2.putText(im, k, (6, 26), 0, .8, (255, 255, 255), 2)
        row.append(im)
    rows.append(np.hstack(row))
cv2.imwrite('G:/strehl-work/agent-develop-scarab/look/ring-or-both.png', np.vstack(rows))
y, x = max(0, pick[0][1] - 150), max(0, pick[0][2] - 150)
cv2.imwrite('G:/strehl-work/agent-develop-scarab/look/ring-or-both-1to1.png', np.hstack([show(np.array(m[y:y + 400, x:x + 400]), .7) for m in P.values()]))
