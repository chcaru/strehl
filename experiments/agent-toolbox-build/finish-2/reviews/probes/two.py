import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# two.py: the two mended places: chosen | before | after | the sharp shot, 3:1; the colour of the grains in each; and where the green patch's fill was copied from.
import numpy as np, cv2, types, pathlib, tifffile
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-review-finish2/scripts'); import bench
J = sys.modules['bench.judge']; G = 'G:/strehl-work/'; O = G + 'tb-review-finish2/'; W = G + 'qf-pitcard/whole/'
A = [tifffile.TiffFile(p).asarray(out='memmap') for p in (G + 'finals-2026-12-26/sternocera-b-deep.tiff', G + 'tb-finish2/out/remade/beetle.tif', O + 'out/new/b.tif')]
w = J._window(G + 'tb3-window/store3/beetle', (6336, 9504)).wide; x0, y0 = w.where(0, 0)
S = [J._photograph(pathlib.Path(W + n) / 'master.tiff') for n in ('beetle-unset', 'beetle-cure')]
M = J._matrix([w], types.SimpleNamespace(base=types.SimpleNamespace(S=S[0]), masters=tuple(S)))
got = J._Shots(w, [(5272, 3960)], cells=False); p = got.planes[0]; print('sharp planes', [w.numbers[q] for q in p if q is not None])
x, y, r, K = 5272, 3960, 74, 3; cut = lambda a, r=r: np.asarray(a[y-r:y+r, x-r:x+r])
shots = [cut(np.asarray(w.planes[q], np.float32)[...] if False else w.planes[q][y0*0:], 74) if False else np.asarray(w.planes[q][y-y0-r:y-y0+r, x-x0-r:x-x0+r], np.float32) @ M for q in (p[0]-1, p[0], p[0]+1)]
m = [np.array(np.rot90(sys.modules['bench.photograph'].opened(s.master), s.turn)[y-r:y+r, x-r:x+r], np.float32) for s in S]
d = np.abs(cut(A[1]).astype(int) - cut(A[2])).max(-1); on = d > 655; print('px that the mend moved by over 1 %', int(on.sum()))
sh = lambda v: ' '.join(f'{t:.2f}' for t in v[on].mean(0) / v[on].mean()); fine = lambda v: (lambda g: cv2.GaussianBlur(g, (0, 0), .8) - cv2.GaussianBlur(g, (0, 0), 2.5))(np.sqrt(np.maximum(v.astype(np.float32).mean(-1), 0)))
near = cv2.dilate(on.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
print('share of red green blue in the light there (1 1 1 is grey)'); [print('  merge', n, sh(v)) for n, v in zip(('chosen', 'newest'), m)]; [print('  shot', w.numbers[p[0]+k], sh(v)) for k, v in zip((-1, 0, 1), shots)]
lin = lambda a: np.where(cut(a) / 65535 <= .04045, cut(a) / 65535 / 12.92, ((cut(a) / 65535 + .055) / 1.055) ** 2.4).astype(np.float32)
for n, a in zip(('chosen', 'before', 'after'), A): print('  finished', n, sh(lin(a)), 'form against the shots', round(float(np.corrcoef(fine(lin(a))[near], fine(sum(shots)/3)[near])[0, 1]), 2))
T = np.concatenate([(cut(a) >> 8).astype(np.uint8) for a in A] + [np.zeros((2*r, 2*r, 3), np.uint8)], 1)
t = (cut(A[1]).astype(np.float32) + cut(A[2])) / 131070; off = ~near; b = lambda a: cv2.GaussianBlur(a, (0, 0), 3); q = lambda v: np.concatenate([np.sqrt(np.maximum(v, 0)), np.maximum(v, 0)**.25, np.ones_like(v[..., :1])], -1)
c = np.linalg.lstsq(q(b(shots[1]))[off], b(t)[off], rcond=None)[0]; T[:, 6*r:] = np.clip(q(shots[1]) @ c, 0, 1) * 255          # the shot's tone fitted beside the grains alone
x, y = 2592, 4091; U = np.concatenate([(cut(a) >> 8).astype(np.uint8) for a in A] + [np.zeros((2*r, 2*r, 3), np.uint8)], 1)
V = np.concatenate([T, U]); cv2.imwrite(O + 'probes/two.png', cv2.resize(V, None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST)[..., ::-1])
e = np.abs(cut(A[1]).astype(int) - cut(A[2])).max(-1) > 0; ys, xs = np.nonzero(e); print('the patch: px that changed', len(ys), 'box', xs.min()+x-r, ys.min()+y-r, xs.max()+x-r, ys.max()+y-r)
R = 420; z = np.sqrt(np.asarray(A[2][y-R:y+R, x-R:x+R]).astype(np.float32).mean(-1)); f = cv2.GaussianBlur(z, (0, 0), .7) - cv2.GaussianBlur(z, (0, 0), 4)
tm = f[R-7:R+8, R-9:R+6]; s = cv2.matchTemplate(f, tm, cv2.TM_CCOEFF_NORMED); s[R-20:R+7, R-22:R+5] = -1; j, i = np.unravel_index(s.argmax(), s.shape); print('its drawing is that of', i-(R-9), j-(R-7), 'px beside, likeness', round(float(s.max()), 3), 'next', round(float(np.sort(s.ravel())[-40]), 3))
