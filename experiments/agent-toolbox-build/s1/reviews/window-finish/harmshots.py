"""The six shots of the kept window that are sharpest within 12 px of a spot, 4 x: is what the layer-off picture shows there real?"""
import sys; from w import *; import cv2
name = sys.argv[1]; P = [tuple(map(int, s.split(','))) for s in sys.argv[2:]]; d = WIN[name]; h = head(d); HH = h.get('height'); rows = []
off = up(target(OFF[name], d)); X, Y = corner(d)
def shot(k, x, y):
    # find the lattice place from the window's own corner: the picture is turned by a quarter, so walk back through up()
    p = plane(d, h, k)[:12]; a = np.empty((p.shape[1]*2, p.shape[2]*2, 3), np.float32)
    for i, (dx, dy, c) in enumerate(h['sites']): a[dy::2, dx::2, c] = p[i]
    return up(a)[y-Y-32:y-Y+32, x-X-32:x-X+32].copy()
for x, y in P:
    S = [shot(k, x, y) for k in range(len(h['frames']))]; E = []
    for a in S: c = np.sqrt(np.maximum(a[20:44, 20:44, 1], 0)+25); E.append(float(np.abs(np.diff(c, 2, 0)).mean()+np.abs(np.diff(c, 2, 1)).mean()))
    o = sorted(np.argsort(E)[::-1][:6]); g = np.percentile(S[int(np.argmax(E))][..., 1], 75)
    rows.append(np.hstack([np.pad((255*np.clip(S[k]*.12/g, 0, 1)**(1/2.2)).astype(np.uint8).repeat(4, 0).repeat(4, 1), ((0, 4), (0, 4), (0, 0))) for k in o])); print((x, y), [int(k) for k in o], np.round(np.array(E)[o], 2), 'median', round(float(np.median(E)), 2), flush=True)
cv2.imwrite(str(G/f'harm-shots-{name}.png'), np.vstack(rows)[..., ::-1])
