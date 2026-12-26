"""Point A: are the pixels the guard changes on dark ground the noise's, or do they stand at the same places under another noise?"""
from w import *; from scipy import ndimage as nd
C = G/'made'; T = json.loads((C/'control-1.truth.json').read_text())
for base in ('today', 'ring8'):
    I = {(s, a): tifffile.imread(C/f'flat-{s}-{a}'/'master.tiff').astype(np.float64)*65535 for s in (1, 2) for a in (base, base+'+guard', 'off')}
    H, W = I[1, 'off'].shape[:2]; y, x = np.mgrid[:H, :W]; m = (x > W/2+20) & (x < W-180) & (y > 180) & (y < H/2-20)
    ch = [m & (np.abs(I[s, base]-I[s, base+'+guard']).max(2) > 2) for s in (1, 2)]; near = np.full((H, W), 1e9); rad = np.zeros((H, W))
    for t, gx, gy, r, *_ in T:
        if t == 'glint': d = np.hypot(x-gx, y-gy); u = d < near; near[u] = d[u]; rad[u] = r
    print(base, 'changed', [int(c.sum()) for c in ch], 'in both', int((ch[0] & ch[1]).sum()), 'greatest gain by distance from the glint centre (px):', [(lo, int(((near >= lo) & (near < lo+4) & ch[0]).sum()), round(float((I[1, base+'+guard']-I[1, base])[(near >= lo) & (near < lo+4) & m][..., 1].max()))) for lo in range(0, 28, 4)])
    lab, n = nd.label(ch[0], np.ones((3, 3))); print('  spots', n, sorted([(int(c), int(rad[lab == i+1].max()*10)/10, round(float(near[lab == i+1].min()), 1)) for i, c in enumerate(np.bincount(lab.ravel())[1:])], reverse=True)[:12], '(pixels, radius of the nearest glint, distance)')
