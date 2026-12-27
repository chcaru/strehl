"""Point 3: my own form of the measure beside `drawing` on kept windows. scipy's blur, the bare light (no bending) weighed by one shot's noise, the pair
chosen on the band 1 to 2 px instead of judge's, cells of 48 px off the picture's grid, both shots; and FFT by waves. Then the five controls asked of
EACH GROUP (with and without clipped light) by the call's own objects, which the call does not do."""
from rev import *
import bench, cv2
from bench import arms, drawing
from scipy.ndimage import gaussian_filter as gf
SS = sys.modules['bench.strength']
HZ = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
C, CLIP = 48, None
def mine(w, pics, off=500):
    y0, x0 = 13, 7; h, wd = w.shape; ny, nx = (h - y0) // C, (wd - x0) // C
    on = np.s_[y0:y0 + ny * C, x0:x0 + nx * C]; m = lambda a: a[on].reshape(ny, C, nx, C).mean((1, 3), dtype='f8')
    n = len(w.numbers); best = np.full((ny, nx), -np.inf); hot = np.zeros((n, ny, nx)); A = np.zeros(w.shape, 'f4'); B = A.copy(); share = np.zeros((n - 1, ny, nx)); own = np.zeros((n, ny, nx)); last = None
    for k in range(n):
        g = np.asarray(SS.green_of(w, k), 'f4'); s = np.sqrt(np.maximum(gf(g, 6), 0) * .4 + 1.8)          # one weight a smooth place, no bending
        b = gf(g, .8) - gf(g, 1.6); b /= s; own[k] = m(b * b); hot[k] = m((g > 14848).astype('f4'))
        if last is not None:
            e = share[k - 1] = m(b * last[1]); q = e > best; best[q] = e[q]; z = np.zeros(w.shape, bool); z[on] = q.repeat(C, 0).repeat(C, 1); A[z], B[z] = last[0][z], g[z]
        last = g, b
    p = share.argmax(0); i, j = np.indices(p.shape); alike = best / np.sqrt(own[p, i, j] * own[p + 1, i, j])
    far = lambda d: np.where((p + d >= 0) & (p + d < n - 1), share[np.clip(p + d, 0, n - 2), i, j], 0) / best
    use = (alike > .85) & (np.maximum(far(-10), far(10)) < .25)
    cy, cx = np.arange(ny) * C + y0 + C // 2, np.arange(nx) * C + x0 + C // 2; X0, Y0 = w.where(0, 0); W, H = w._size[::-1]
    fy = ((Y0 == 0) | (cy >= off)) & ((Y0 + h >= H) | (h - cy >= off)); fx = ((X0 == 0) | (cx >= off)) & ((X0 + wd >= W) | (wd - cx >= off)); use &= fy[:, None] & fx[None]
    if CLIP is not None: use &= (np.maximum(hot[p, i, j], hot[p + 1, i, j]) > 0) == CLIP
    s = np.sqrt(np.maximum(gf((A + B) / 2, 6), 0) * .4 + 1.8); out = {}
    bands = lambda v: {q: (gf(v, a) if a else v) - gf(v, b) for q, (a, b) in SS.SIZES.items()}
    a_, b_ = bands(A), bands(B)
    for name, v in pics.items():
        z = bands(np.asarray(v, 'f4')); out[name] = [(float(np.median((m(z[q] * (a_[q] + b_[q]) / s ** 2) / 2 / m(a_[q] * b_[q] / s ** 2))[use])), float(m(z[q] * (a_[q] + b_[q]) / s ** 2)[use].sum() / 2 / m(a_[q] * b_[q] / s ** 2)[use].sum())) for q in SS.SIZES]
    return out, int(use.sum())
f = lambda v: ' '.join(f'{x[0]:5.2f} ({x[1]:5.2f})' for x in v)
if __name__ == '__main__':
    n = sys.argv[1]; w = opened(n).wide; more = dict(filled_by=w.build, camera=None if w.about.get('noise') else 'ILCE-7CR:100')
    a = arms(w, {'today': {}, 'untied': {'STREHL_PYRAMID_ONE_EXPOSURE': 'untied'}}, **more)
    for CLIP in (False, True):
        o, c = mine(w, {k: v.light[..., 1] for k, v in a.items()})
        for k in o: print(n, 'mine,', 'with clipped' if CLIP else 'without', k, c, 'cells', f(o[k]), flush=True)
