# python anomalies.py <off master> <on master> <glint dump prefix> [top]
"""Where the glint layer adds light the election does not have: per 16 px block (master px), the
largest of (on - off) summed over RGB, and whether any channel of 'on' is negative where 'off' has
none. Lists the top blocks with their distance to the nearest frame edge and the mask there,
and counts blocks where on > 4 x off + 0.02 (luminance) by distance to the edge (0-64, 64-256,
256+ px)."""
import json, sys
import numpy as np, tifffile

A = tifffile.memmap(sys.argv[1]); B = tifffile.memmap(sys.argv[2])
meta = json.loads(open(sys.argv[3] + '.json').read())
mask = np.fromfile(sys.argv[3] + '-mask.f32', np.float32).reshape(meta['h'], meta['w'])
top = int(sys.argv[4]) if len(sys.argv) > 4 else 12
H, W = A.shape[:2]
LW = np.array([0.2126, 0.7152, 0.0722], np.float32)
B16 = 16
rows = []
neg_new = 0
for y0 in range(0, H - H % B16, 512):
    y1 = min(y0 + 512, H - H % B16)
    a = np.asarray(A[y0:y1, :W - W % B16, :3]); b = np.asarray(B[y0:y1, :W - W % B16, :3])
    neg_new += int(((b < 0).any(2) & ~(a < 0).any(2)).sum())
    la, lb = a @ LW, b @ LW
    h, w = la.shape
    r = lambda v: v.reshape(h // B16, B16, w // B16, B16)
    dla = r(lb - la).max(axis=(1, 3))
    ma, mb = r(la).mean(axis=(1, 3)), r(lb).mean(axis=(1, 3))
    for by in range(dla.shape[0]):
        for bx in range(dla.shape[1]):
            rows.append((float(dla[by, bx]), float(ma[by, bx]), float(mb[by, bx]), bx * B16, y0 + by * B16))
rows.sort(reverse=True)


def edge(x, y):
    return min(x, y, W - x - B16, H - y - B16)


print('samples with a negative channel in on but not off:', neg_new)
for d, ma, mb, x, y in rows[:top]:
    m = mask[y // 2:(y + B16) // 2, x // 2:(x + B16) // 2]
    print(f'block x {x} y {y}: max lum gain {d:.4f}, block mean off {ma:.5f} on {mb:.5f}, edge {edge(x, y)} px, mask max {m.max():.2f}')
bad = [(x, y) for d, ma, mb, x, y in rows if mb > 4 * ma + 0.02]
bins = {'0-64': 0, '64-256': 0, '256+': 0}
for x, y in bad:
    e = edge(x, y)
    bins['0-64' if e < 64 else '64-256' if e < 256 else '256+'] += 1
print('blocks with on mean > 4 x off + 0.02:', len(bad), bins)
