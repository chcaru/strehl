"""Line 5: shot, cure, mix F, mix N and the mask's edge through A2, 4:1. The ten largest pieces and ten by lot (seed 2712), 64 px or more from a cut edge."""
from fin8 import *
from see import shot, plane
L = []
for name in NAMES:
    m = np.load(R / f'out/maskF-{name}.npy'); w = inner(name); x0, y0 = w.where(0, 0); h, wd = m.shape; n, lab, st, mid = cv2.connectedComponentsWithStats((m > .5).astype(np.uint8))
    for k in range(1, n):
        x, y = mid[k]
        if st[k, 4] >= 60 and min(x, y, wd - x, h - y) > 100: L.append((int(st[k, 4]), name, int(x + x0), int(y + y0)))
L.sort(reverse=True); lot = [L[10:][k] for k in np.random.default_rng(2712).permutation(len(L) - 10)[:10]]; json.dump({'large': L[:10], 'lot': lot, 'all': L}, open(R / 'out/twenty.json', 'w'))
for tag, some in (('large-a', L[:5]), ('large-b', L[5:10]), ('lot-a', lot[:5]), ('lot-b', lot[5:])):
    rows = []
    for px, name, x, y in some:
        w = inner(name); x0, y0 = w.where(0, 0); p = 46; k = plane(name, x, y); m = np.load(R / f'out/maskN-{name}.npy')[y - y0 - p:y - y0 + p, x - x0 - p:x - x0 + p]
        t = [owner(shot(name, w, k), x0, y0, x - p, y - p, 2 * p, 2 * p), owner(cut(MASTER['cure'], y0, x0, *w.shape), x0, y0, x - p, y - p, 2 * p, 2 * p), part('F', x - p, y - p, 2 * p, 2 * p), part('N', x - p, y - p, 2 * p, 2 * p)]
        t = [cv2.resize((v >> 8).astype(np.uint8)[..., ::-1], None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST) for v in t]; e = t[3].copy(); cv2.drawContours(e, cv2.findContours(cv2.resize((m > .5).astype(np.uint8), None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, (255, 60, 255), 1); t.append(e)
        row = np.hstack([np.pad(v, ((0, 4), (0, 4), (0, 0))) for v in t]); bar = np.zeros((16, row.shape[1], 3), np.uint8)
        for i, l in enumerate((f'{name[-1]}: {x},{y} {px} px, plane {k}', 'cure', 'F: window fold', 'N: new master', 'mask edge')): cv2.putText(bar, l, (4 + i * 372, 12), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
        rows += [bar, row]
    cv2.imwrite(str(R / f'look/fn-{tag}.png'), np.vstack(rows)); print(tag, some, flush=True)
