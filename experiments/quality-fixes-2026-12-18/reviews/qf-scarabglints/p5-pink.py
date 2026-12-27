"""Is the pink piece at 3240,2708 of the mix real? Hue of the finished light against the shots; and how often does the mix bring such colour within the masks."""
from fin import *
from see import shot, P
def ab(v): v = v.astype(np.float32) / 65535; return cv2.cvtColor(v, cv2.COLOR_RGB2LAB)
for name in NAMES:
    r = np.load(R / f'out/fin-cells-{name}.npy'); w = inner(name); x0, y0 = w.where(0, 0); h, wd = w.shape; mk = np.load(R / f'out/mask-{name}.npy'); cv = cut(MASTER['cure'], y0, x0, h, wd); mx = np.load(R / f'out/mix-{name}.npy'); out = {}
    for X, Y, k in r[:, :3].astype(int):
        S, c, m = [cv2.GaussianBlur(ab(owner(v, x0, y0, X - 28, Y - 28, 56, 56)), (0, 0), 1.2) for v in (shot(name, w, k), cv, mx)]; q = mk[Y - y0 - 28:Y - y0 + 28, X - x0 - 28:X - x0 + 28] > .3
        dc, dm = (np.hypot(*np.moveaxis((v - S)[..., 1:], 2, 0)) for v in (c, m)); bad = q & (dm > 14) & (dm > dc + 7); good = q & (dc > 14) & (dc > dm + 7)
        for a, b in np.argwhere(bad): out[(int(b + X - 28), int(a + Y - 28))] = (1, float(dm[a, b]))
        for a, b in np.argwhere(good): out.setdefault((int(b + X - 28), int(a + Y - 28)), (0, 0))
    f = np.zeros((h, wd), np.uint8)
    for (x, y), v in out.items(): f[y - y0, x - x0] = v[0]
    n, lab, st, mid = cv2.connectedComponentsWithStats(f, None, None, None, 8); o = sorted(((int(st[k, 4]), int(mid[k][0] + x0), int(mid[k][1] + y0)) for k in range(1, n)), reverse=True)[:8]; print(name, 'px whose colour the mix spoils', sum(v[0] for v in out.values()), 'and mends', sum(1 - v[0] for v in out.values()), '; largest spoilt', o)
