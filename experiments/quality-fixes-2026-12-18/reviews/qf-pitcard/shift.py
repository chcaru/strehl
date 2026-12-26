"""Do the whole master and the finished window lie on the same px?   python -B shift.py <subject>: over 40 px cells with strong drawing the shift that fits best (phase of the cross spectrum, blur .8 less 2.5), and the must-fail: the window moved by 0.5 px."""
from lib import *
import tifffile
n = sys.argv[1]; A = np.rot90(tifffile.memmap('G:/strehl-work/qf-pitcard/whole/%s-unset/master.tiff' % n, mode='r')); x0, y0, WW, HH = frame(n); f = fin(n, {'dragonfly': 'today'}.get(n, 'haze')); h, w = f.shape[:2]
u = np.ascontiguousarray(A[y0 + OFF:y0 + OFF + h, x0 + OFF:x0 + OFF + w, 1], 'f4'); v = np.ascontiguousarray(f[..., 1], 'f4'); gb = lambda a, s: cv2.GaussianBlur(a, (0, 0), s); b = lambda a: gb(a, .8) - gb(a, 2.5); s = np.float32([[1, 0, .5], [0, 1, 0]]); z = 64
def told(p, q, what):
    W2 = cv2.createHanningWindow((z, z), cv2.CV_32F); r = []
    for y in range(300, h - 364, z):
        for x in range(300, w - 364, z):
            c, d = p[y:y + z, x:x + z], q[y:y + z, x:x + z]
            if c.std() > 3 * np.sqrt(1.8 + .4 * max(np.median(v[y:y + z, x:x + z]) * 14848, 0)) / 14848: (dx, dy), k = cv2.phaseCorrelate(d, c, W2); r.append((dx, dy, np.corrcoef(c.ravel(), d.ravel())[0, 1]))
    r = np.array(r); print(n, what, len(r), 'squares; shift middle %.3f %.3f px, 95 %% under %.3f px; likeness middle %.4f' % (*np.median(r[:, :2], 0), np.percentile(np.hypot(r[:, 0], r[:, 1]), 95), np.median(r[:, 2])))
B1, B2 = b(u), b(v); told(B1, B2, 'whole against window'); told(B1, b(cv2.warpAffine(v, s, (w, h), flags=cv2.INTER_CUBIC)), 'must fail, 0.5 px')
