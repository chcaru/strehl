"""Three pictures out of one stack: the dragonfly with either wing taken away, and with both. python -B part.py EV BLACK

Outside the overlap the light is the engine's own master. Inside it the light is the unmixed layer of the wing that stays. Where only the
wing that goes had stood, the ground is put in: the engine's own ground level, a flat field (this one part is drawn, not captured)."""
import sys

import cv2
import numpy as np

import columns as C
import look
import wings

EV, BLACK = float(sys.argv[1]), float(sys.argv[2])
x, y, w, h = wings.RECT
E = look.up(np.array(look.master('dragonfly')))                          # upright 3168 x 4752 (w x h)
X0, Y0 = y, 4752 - (x + w)                                               # the overlap's corner in the upright picture
m = np.load(C.ROOT / 'render' / 'dragonfly-masks.npz')
a, b = m['a'], m['b']
K = np.load(C.ROOT / 'weevil' / 'matrix.npy')
A, B = [look.up(np.load(C.ROOT / 'render' / ('dragonfly-%s.npy' % k)) @ K.T) for k in 'AB']
H, V = E.shape[:2]
hh, ww = a.shape
R = E[Y0:Y0 + hh, X0:X0 + ww].copy()
one = (a > .99) & (b < .01)
F = look.up(np.load(C.ROOT / 'render' / 'dragonfly-fold.npy', mmap_mode='r')[y:y + h, x:x + w] @ K.T)
gain = float(np.median(R[one][:, 1] / np.maximum(F[one][:, 1], 1e-6)))    # one number: the prototype's light to the engine's
A, B = A * gain, B * gain
print('gain', gain)
ground = np.median(E[-600:, :600].reshape(-1, 3), 0) * .5
yy, xx = np.mgrid[0:H, 0:V].astype(np.float32)
wa, wb = np.zeros((H, V), np.float32), np.zeros((H, V), np.float32)
left = np.zeros((H, V), np.uint8)
s = 4
cv2.fillPoly(left, [np.array([(0, 0), (430, 0), (425, 640), (421, 676), (421, 716), (424, 754), (420, 803), (415, 850), (412, 895), (412, 1188), (0, 1188)]) * s], 1)
wa[:] = left
wb[:] = 1 - left
wa[Y0:Y0 + hh, X0:X0 + ww] = a
wb[Y0:Y0 + hh, X0:X0 + ww] = np.maximum(b, 1 - a)          # right of the left wing's rib everything belongs to the right wing
for v in (wa, wb):
    v[:] = np.where(np.pad(np.zeros((hh, ww), bool), ((Y0, H - Y0 - hh), (X0, V - X0 - ww)), constant_values=True), cv2.GaussianBlur(v, (0, 0), 1.5), v)


def only(keep, layer, other, o):
    out = E * keep[..., None] + ground * (1 - keep[..., None])
    r = slice(Y0, Y0 + hh), slice(X0, X0 + ww)
    both = np.minimum(a, b)[..., None]
    k = keep[r][..., None]
    out[r] = (R * (1 - both) + layer * both) * k + ground * (1 - k)
    return out


P = {'both': E, 'right': only(wb, B, a, A), 'left': only(wa, A, b, B)}
S = E.copy()
r = slice(Y0, Y0 + hh), slice(X0, X0 + ww)
both = np.minimum(a, b)[..., None]
S[r] = R * (1 - both) + (A + B) * both
P['sum'] = S
for k, v in P.items():
    np.save(C.ROOT / 'render' / ('part-%s.npy' % k), v.astype(np.float32))
look.save('C:/strehl-scratch/impl/tb3-stack-space/part.jpg', look.row([look.label(look.show(look.fitin(v, 1500), None, EV, BLACK), k) for k, v in P.items()]))
