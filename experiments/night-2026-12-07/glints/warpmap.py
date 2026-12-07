"""Read an engine warp sidecar (strehl-core warpmap.rs) and carry a full-resolution frame point into the
reference plane, which is the render's master geometry (pixel-shift remosaic: master px = 2 x plane px).

Sidecar rows: `idx placed a_re a_im b_re b_im` as f64 bit patterns; the placement is reference ->
frame, `q = a p + b` on plane coordinates relative to the plane centre (align.rs `Similarity`),
x real, y imaginary. The inverse is exact: p = (q - b) / a.

The master is not exactly twice the reference plane: MEASURED on the green scarab (witness.py's
phase-correlation offsets at five crops between plane 21 and plane 147), what is left after the
sidecar is one similarity across the field, the same at every plane: about -0.9 % scale plus the
decoded area's offset inside rawpy's visible area. `glob` carries it: frame = sidecar(master) + c +
s (master - centre), per axis, fitted by fit-placement.py.
"""
import struct


def _f(h):
    return struct.unpack('>d', bytes.fromhex(h))[0]


def load(path):
    plane, rows = None, {}
    for line in open(path, encoding='utf-8'):
        t = line.split('#')[0].split()
        if not t:
            continue
        if t[0] == 'plane':
            w, h = t[1].split('x')
            plane = (int(w), int(h))
        elif t[0].isdigit() and len(t) >= 6 and t[1] == 'placed':
            rows[int(t[0])] = (complex(_f(t[2]), _f(t[3])), complex(_f(t[4]), _f(t[5])))
    return plane, rows


def sidecar_master_to_frame(y, x, warp, idx):
    """Master point -> frame point by the sidecar alone (reference -> frame)."""
    (W, H), rows = warp
    a, b = rows[idx]
    cx, cy = W / 2, H / 2
    p = complex((x - 0.5) / 2 - cx, (y - 0.5) / 2 - cy)
    q = a * p + b
    return 2 * (q.imag + cy) + 0.5, 2 * (q.real + cx) + 0.5


def master_to_frame(y, x, warp, idx, glob=None):
    """glob = (cy0, sy, cx0, sx): frame = sidecar(master) + c + s (master - centre), per axis."""
    fy, fx = sidecar_master_to_frame(y, x, warp, idx)
    if glob:
        (W, H), _ = warp
        fy += glob[0] + glob[1] * (y - H)
        fx += glob[2] + glob[3] * (x - W)
    return fy, fx


def frame_to_master(y, x, warp, idx, glob=None):
    """Inverse of master_to_frame by fixed-point iteration (the map is within 1 % of a shift)."""
    my, mx = y, x
    for _ in range(6):
        fy, fx = master_to_frame(my, mx, warp, idx, glob)
        my, mx = my + (y - fy), mx + (x - fx)
    return my, mx
