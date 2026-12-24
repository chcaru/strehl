"""Composition 'the antenna that the frame cut off': the animal's own other antenna, mirrored, laid at the joint both share.

    python antenna.py STEP OUT-PREFIX        STEP 2 for a draft, 1 for the plate

Program:  part  = M | mask(outline of the lower antenna past its fourth joint)
          place = mirror-and-turn that puts the lower antenna's fourth joint, and the axis of the segment after it, on the upper one's
          plate = lay(part, place) over grow(M, top) ; ground black
Class of every pixel comes with it: 0 captured here, 1 captured elsewhere on this animal (drawn here), 2 set black."""
import sys

import cv2
import numpy as np

from common import W, master, save, show

K, OUT = int(sys.argv[1]), sys.argv[2]
X0, TOP, WHITE = 3450, 1300, 0.22            # left edge of the plate, rows added above the frame, display white
# the same two joints on both antennae, picture px (read from native crops)
SIZE = np.hypot(7970 - 7784, 548 - 88) / np.hypot(8736 - 8640, 4596 - 4090)     # the segment before it, measured on both: 0.963
LOW = np.array([[8748, 4600], [8790, 5040]], float)                             # the fourth joint, and the axis of the segment after it
J, D = np.array([7752, 92.]), np.array([-78, -90.])                             # the same joint, and the axis of the 119 px that the frame still caught
UP = np.array([J, J + D / np.linalg.norm(D) * SIZE * np.linalg.norm(LOW[1] - LOW[0])])
# outline of the lower antenna from a little before the fourth joint, picture px, with room for its bristles
OUTLINE = np.array([[8590, 4480], [8850, 4480], [8900, 4900], [8960, 5300], [8930, 5480], [8860, 5700], [8800, 5880], [8650, 6040], [8400, 6090], [8180, 6040], [8050, 5960],
                    [7800, 5960], [7560, 5720], [7340, 5480], [7270, 5230], [7340, 5030], [7600, 5020], [7760, 5260], [7960, 5320], [8180, 5480], [8340, 5600], [8530, 5560], [8640, 5400],
                    [8570, 5100], [8590, 4800]], float)


def similarity(a, b, mirror):
    """The map a -> b from two points, with or without a mirror. 2 x 3."""
    z = lambda p: p[0] + 1j * p[1]                                                        # noqa: E731
    a0, a1, b0, b1 = z(a[0]), z(a[1]), z(b[0]), z(b[1])
    if mirror:
        s = (b1 - b0) / np.conj(a1 - a0)
        return np.array([[s.real, s.imag, 0], [s.imag, -s.real, 0]]) + np.array([[0, 0, (b0 - s * np.conj(a0)).real], [0, 0, (b0 - s * np.conj(a0)).imag]]), abs(s)
    s = (b1 - b0) / (a1 - a0)
    t = b0 - s * a0
    return np.array([[s.real, -s.imag, t.real], [s.imag, s.real, t.imag]]), abs(s)


A, scale = similarity(LOW, UP, True)
q = (A[:, :2] @ OUTLINE.T).T + A[:, 2]
print('scale %.3f' % scale, 'the part lands in x %.0f..%.0f y %.0f..%.0f' % (*np.percentile(q[:, 0], (0, 100)), *np.percentile(q[:, 1], (0, 100))))

m = master('cyphogastra')
sub = np.array(m[:, X0:], np.float32)
if K > 1:
    h, w = sub.shape[0] // K * K, sub.shape[1] // K * K
    sub = cv2.resize(sub[:h, :w], None, fx=1 / K, fy=1 / K, interpolation=cv2.INTER_AREA)
H, Wd = sub.shape[:2]
T = TOP // K
canvas = np.zeros((H + T, Wd, 3), np.float32)
canvas[T:] = sub
seen = np.zeros((H + T, Wd), np.float32)
seen[T:] = 1
# the part, in the plate's own pixels
S = np.array([[K, 0, X0 + (K - 1) / 2], [0, K, (K - 1) / 2], [0, 0, 1]], float)           # plate-with-no-top px -> picture px
Sp = np.array([[K, 0, X0 + (K - 1) / 2], [0, K, (K - 1) / 2 - T * K], [0, 0, 1]], float)
A3 = np.vstack([A, [0, 0, 1]])
inv = np.linalg.inv(S) @ np.linalg.inv(A3) @ Sp                                           # plate px -> source px in `sub`
mask = np.zeros((H, Wd), np.float32)
p = (np.linalg.inv(S) @ np.vstack([OUTLINE.T, np.ones(len(OUTLINE))]))[:2].T
cv2.fillPoly(mask, [np.round(p * 16).astype(np.int32)], 1, cv2.LINE_AA, 4)
# the part begins at the joint: a soft cut across the axis there
u = (LOW[1] - LOW[0]) / np.linalg.norm(LOW[1] - LOW[0])
yy, xx = np.mgrid[0:H, 0:Wd].astype(np.float32)
along = ((xx * K + X0 - LOW[0][0]) * u[0] + (yy * K - LOW[0][1]) * u[1])
near = along < 200
mask = np.where(near, mask * np.clip((along - 62) / 40, 0, 1), mask)
lay = lambda v, f: cv2.warpAffine(v, inv[:2], (Wd, H + T), flags=f | cv2.WARP_INVERSE_MAP)      # noqa: E731
a = np.clip(lay(cv2.GaussianBlur(mask, (0, 0), max(6 / K, .8)), cv2.INTER_LINEAR), 0, 1)
part = lay(sub, cv2.INTER_LANCZOS4)
# ground black: what lies outside the animal's closed outline and carries no more than the ground's own light
L = np.array([.25, .6, .15], np.float32)


def key(v):
    l = cv2.GaussianBlur(v @ L, (0, 0), 7 / K)
    soft = np.clip((l - 9e-4) / 8e-4, 0, 1)
    k8 = 8 // K if K < 8 else 1
    lit = cv2.resize((l > 1.3e-3).astype(np.float32), None, fx=1 / k8, fy=1 / k8, interpolation=cv2.INTER_AREA) > .3
    e = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    pad = 40
    body = cv2.morphologyEx(np.pad(lit.astype(np.uint8), pad), cv2.MORPH_CLOSE, e)[pad:-pad, pad:-pad]
    # ground is what a flood from the plate's border reaches; the side the frame cut through the animal is walled
    f = np.pad(body, 1)
    f[-1, :] = f[0, :] = 0
    f[:, 0] = 1
    reach = np.zeros((f.shape[0] + 2, f.shape[1] + 2), np.uint8)
    cv2.floodFill(f, reach, (f.shape[1] - 1, 0), 2)
    cv2.floodFill(f, reach, (f.shape[1] - 1, f.shape[0] - 1), 2)
    inside = cv2.resize((f[1:-1, 1:-1] != 2).astype(np.float32), (v.shape[1], v.shape[0]), interpolation=cv2.INTER_LINEAR)
    n, lab, st, _ = cv2.connectedComponentsWithStats((inside > .5).astype(np.uint8))
    big = np.isin(lab, [i for i in range(1, n) if st[i, 4] > 4e5 / K / K])
    core = cv2.erode(big.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * (60 // K) + 1,) * 2)).astype(np.float32)
    return np.maximum(soft, cv2.GaussianBlur(core, (0, 0), 12 / K))


before = canvas * key(canvas)[..., None]
out = canvas * (1 - a[..., None]) + part * a[..., None]
keep = key(out)
out = out * keep[..., None]
cls = np.where(a * keep > .5, 1, np.where(keep < .5, 2, 0)).astype(np.uint8)
np.savez_compressed(W / ('plate-%s.npz' % OUT), cls=cls)
np.save(W / ('plate-%s.npy' % OUT), out)
turn = lambda v: np.ascontiguousarray(np.rot90(v))                                              # noqa: E731  (head up)
save(W / 'look' / (OUT + '-before.jpg'), turn(show(before[T:], WHITE)))
save(W / 'look' / (OUT + '-after.jpg'), turn(show(out, WHITE)))
print('plate', out.shape, 'captured elsewhere %.2f %% of the lit pixels' % (100 * (cls == 1).sum() / (cls < 2).sum()))

if K == 1:
    x, y = 7480 - X0, T - 200
    save(W / 'look' / (OUT + '-joint.png'), np.hstack([show(before, WHITE)[y:y + 400, x:x + 400], show(out, WHITE)[y:y + 400, x:x + 400]]))
