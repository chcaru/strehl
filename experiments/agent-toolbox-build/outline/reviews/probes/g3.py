from base import *
# local spectra along x and along y at the places seen by eye: mean over the other axis of |FFT| of sqrt-light, high-passed
c, n, m0, m1 = mm(CH), mm(NEW), up(M0), up(M1)
P = {'stripes A': (4058+190+82, 4935+180, 12, 48), 'stripes B': (4058+240+76, 4935+120+55, 24, 24), 'columns C': (2847+110+34, 2542+260+70, 16, 16), 'columns D': (2847+60+36,2542+110+38,24,24), 'boxes E': (2847+110+48, 2542+260+40, 24, 24)}
def spec(v, ax):
    v = np.sqrt(np.maximum(v.astype(np.float32), 0)).mean(-1); v = v / v.mean(); v = v - cv2.GaussianBlur(v, (0, 0), 4)
    N = 32; w = np.hanning(v.shape[ax]); w = w[:, None] if ax == 0 else w[None]; F = np.abs(np.fft.rfft(v * w, N, axis=ax)) / w.sum() * 2; coh = np.abs(np.fft.rfft((v * w).mean(1 - ax), N)) / w.sum() * 2
    return coh
for k, (x, y, w, h) in P.items():
    s = lambda a, dx=0, dy=0: np.asarray(a[y+dy:y+dy+h, x+dx:x+dx+w], np.float32)
    for lab, v in (('merge chosen', s(m0,-44,181)), ('merge newer', s(m1,-44,181)), ('chosen', (s(c) / 65535) ** 2.2), ('newer', (s(n) / 65535) ** 2.2)):
        out = []
        for ax in (1, 0):
            q = spec(v, ax); i = np.argsort(-q[4:])[:2] + 4; out.append(('x' if ax else 'y') + ' ' + ', '.join(f'{100*q[j]:.1f}% at {32/j:.1f}px' for j in i))
        print(f'{k:10} {lab:13}', ' | '.join(out))
