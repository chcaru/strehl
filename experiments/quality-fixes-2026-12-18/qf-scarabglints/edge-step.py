"""Does sharpness or colour step at the edge of the largest pieces? They carry the other restoration. python -B edge-step.py <folder of the mix> [how many]
Ring by ring from the mask's edge (over a half), in px: the drawing of 1 to 2 px over the light, and red and blue over green. The mix, the cure, the new master. A step of the
restoration alone would stand in the mix between -2 and +2 and in neither of the two."""
from base import *
folder = pathlib.Path(sys.argv[1]); N = int(sys.argv[2]) if len(sys.argv) > 2 else 3; m = np.ascontiguousarray(np.rot90(np.load(folder / 'mask.npy', mmap_mode='r'), 1)) >= 128; n, lab, st, mid = cv2.connectedComponentsWithStats(m.astype(np.uint8), None, None, None, 8, cv2.CV_32S)
RINGS = ((-10, -6), (-6, -3), (-3, 0), (0, 3), (3, 6), (6, 10)); print('rings, px from the edge, inside is under 0:', RINGS)
for i in np.argsort(-st[1:, 4])[:N] + 1:
    x, y, w, h = (int(v) for v in st[i][:4]); x, y, w, h = x - 24, y - 24, w + 48, h + 48; me, any_ = lab[y:y + h, x:x + w] == i, m[y:y + h, x:x + w]; out = cv2.distanceTransform((~me).astype(np.uint8), cv2.DIST_L2, 5); d = np.where(me, -cv2.distanceTransform(me.astype(np.uint8), cv2.DIST_L2, 5) + 1, out); d[any_ & ~me] = 99
    print(f'{int(mid[i][0])},{int(mid[i][1])} {st[i, 4]} px')
    for what, f in (('mix', folder / 'master.tiff'), ('cure', MASTER['cure']), ('new', next(G.glob('whole/green-scarab/*/master.tiff')))):
        v = strip(f, y, x, h, w); g = np.sqrt(np.maximum(v[..., 1], 0)); e = (blur(g, .8) - blur(g, 1.6)) ** 2; r = [(d > a) & (d <= b) for a, b in RINGS]; share = lambda k: [f'{np.maximum(v[..., k][q], 0).sum() / np.maximum(v[..., 1][q], 0).sum():.2f}' for q in r]
        print(f'   {what:<5} drawing', *(f'{np.sqrt(e[q].mean()) / g[q].mean():.3f}' for q in r), '| red/green', *share(0), '| blue/green', *share(2))
