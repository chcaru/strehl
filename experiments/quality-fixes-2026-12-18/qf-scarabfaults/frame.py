"""The frame of the list. A2's own frame from the outline it was cut by; then checked by matching three recognisable places."""
import numpy as np, cv2
O = 'G:/strehl-work/qf-scarabfaults/arr/'
b = np.load('G:/strehl-work/agent-develop-scarab/hits/body.npy', mmap_mode='r')
r, c = np.flatnonzero(b.any(1)), np.flatnonzero(b.any(0))
print('box rows', r[0], r[-1], 'cols', c[0], c[-1], '-> y0', r[0] - 400, 'x0', c[0] - 400, 'size', r[-1] - r[0] + 801, c[-1] - c[0] + 801)
Y0, X0 = r[0] - 400, c[0] - 400
a, h = np.load(O + 'a2.npy', mmap_mode='r'), np.load(O + 'hunt.npy', mmap_mode='r')
m = np.load(O + 'ring-floor-hits.npy', mmap_mode='r')
def g(x): x = np.log2(np.maximum(np.asarray(x, np.float32).max(-1), 0) + 300); return x
def gm(x): return np.log2(np.maximum(np.asarray(x).max(-1), 0) + .003).astype(np.float32)
for name, x, y in (('bright seam behind the head', 3088, 1518), ('white-rimmed pit in the gold', 3728, 3685), ('pale crumb in a pit', 4276, 4444),
                   ('white dot by the claw', 945, 3135), ('pit low on the left', 2405, 4077)):
    s = 60; T = h[y - s:y + s, x - s:x + s]
    for what, W, f in (('A2', a[y - Y0 - 90:y - Y0 + 90, x - X0 - 90:x - X0 + 90], g), ('master', m[y - 90:y + 90, x - 90:x + 90], gm)):
        q = cv2.matchTemplate(f(W), g(T), cv2.TM_CCOEFF_NORMED); _, v, _, p = cv2.minMaxLoc(q)
        print('%-32s %-7s shift %+d %+d  agree %.3f (0,0: %.3f)' % (name, what, p[0] - 30, p[1] - 30, v, q[30, 30]))
u = np.load('G:/strehl-work/agent-develop-scarab/hits/up.npy', mmap_mode='r')
print('agent master equals ring-floor-hits:', all(np.array_equal(u[y:y+64], m[y:y+64]) for y in range(0, 9504-64, 500)))
