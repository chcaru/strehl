"""The place where most is left after the kernel (kernel.py), at 4:1: python -B kernel-sheet.py <new master.tiff> <window> <x> <y> <out.png>
The window's fold, the new master, their difference x 50 round grey, and what is left of it after the fitted kernel x 50."""
from kernel import *

file, name, X, Y, out = sys.argv[1:]; X, Y, H = int(X), int(Y), 48
x, y, h, w = place(name); a, b = np.load(G / 'out' / f'both2-{name}.npy'), strip(file, y, x, h, w)
K = fit(np.load(G / 'out' / f'both2-{FIT}.npy'), (lambda p: strip(file, p[1], p[0], p[2], p[3]))(place(FIT)))
s = np.s_[Y - y - H - 8:Y - y + H + 8, X - x - H - 8:X - x + H + 8]; i = np.s_[8:-8, 8:-8]; whole = c; A = root(a[s] @ M.CAMERA)
import kernel; kernel.c = np.s_[:, :]                                            # every px of the cut, not every third
t = light(np.stack([basis(A[..., k]) @ K[k].astype(np.float32) for k in range(3)], -1)) @ BACK
show = lambda v: np.clip(np.where(v > .0031308, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055, 12.92 * v), 0, 1); d = lambda v: np.clip(.5 + 50 * v, 0, 1)
panels = [('fold of the window', show(a[s][i])), ('new master', show(b[s][i])), ('difference x 50', d(b[s][i] - a[s][i])), ('left after the kernel x 50', d(b[s][i] - t[i]))]
row = []
for words, v in panels:
    p = cv2.resize((v * 255).round().astype(np.uint8), None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST); p = np.vstack([np.full((24, p.shape[1], 3), 24, np.uint8), p]); p = np.ascontiguousarray(p)
    cv2.putText(p, words, (6, 17), cv2.FONT_HERSHEY_SIMPLEX, .5, (235,) * 3, 1, cv2.LINE_AA); row += [p, np.full((len(p), 6, 3), 24, np.uint8)]
cv2.imwrite(out, np.hstack(row[:-1])[..., ::-1]); e = np.abs(b[s][i] - a[s][i]).max(2); r = np.abs(b[s][i] - t[i]).max(2); print('in this cut: difference most %.4f, left most %.4f; light there up to %.2f; middle px: without %.4f, left %.4f' % (e.max(), r.max(), b[s][i].max(), e[H, H], r[H, H]))
