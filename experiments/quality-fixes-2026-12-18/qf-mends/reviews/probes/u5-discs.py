"""The 14 new discs and the four other places at 5 times: newer | without the grid | the third candidate | the new file | the new file with the disc | the sharpest shot there (raw, drawn to the newer's level), where
one is kept. In numbers: heights in each file; the step across the disc's rim in the new file and in the newer; the grid's strength within the disc (share of the light in lines two px apart), newer, no grid, new."""
from base3 import *
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); import choose as ch
V = [arr(q) for q in (NEWER, NOGRID, THIRD, BOTH)]; cubes = {n: np.load(O / f'cubes-{n}.npz') for n in WINDOWS if (O / f'cubes-{n}.npz').exists()}; h = 20; t = []; yg, xg = np.mgrid[-h:h + 1, -h:h + 1]; d = np.hypot(yg, xg); ang = np.arctan2(yg, xg); k3 = np.float32([-1, 2, -1]) / 4
def grid(q, r):
    v = q.mean(2); s = 0
    for ax in (1, 0): e = cv2.filter2D(v, -1, k3[None] if ax else k3[:, None]); sign = 1 - 2 * (np.arange(v.shape[ax]) % 2); sign = np.float32(sign[None] if ax else sign[:, None]); a = np.abs(cv2.blur(e * sign, (7, 7))); s = max(s, float((a / np.maximum(cv2.blur(v, (7, 7)), 1))[d <= r].max()) * 100)
    return round(s, 1)
def rim(q, r): i, o = (d <= r + .5) & (d > r - 1.5), (d > r + 1.5) & (d <= r + 3.5); return round(max(float(np.abs(q[i & (ang > a) & (ang <= a + np.pi / 4)].mean(0) - q[o & (ang > a) & (ang <= a + np.pi / 4)].mean(0)).max()) for a in np.arange(-4, 4) * np.pi / 4), 1)
for x, y, r, why in ch.GIVE_WAY + [(2566, 2980, 0, 'green arm'), (3654, 2594, 0, 'red'), (3174, 5143, 0, 'red'), (3183, 2134, 4, 'blue')]:
    q = [crop(v, x, y, h) for v in V]; m = q[3].copy().repeat(5, 0).repeat(5, 1); cv2.circle(m, (h * 5 + 2, h * 5 + 2), max(r, 1) * 5, (255,) * 3, 1); shot = [np.zeros_like(q[0])]
    for n, z in cubes.items():
        if f'{x},{y}' in z: c = np.float32(z[f'{x},{y}']); e = [float((ff(p)[24 - 4:24 + 5, 24 - 4:24 + 5] ** 2).sum() / p[24 - 8:24 + 9, 24 - 8:24 + 9].mean() ** 2) for p in c]; k = int(np.argmax([np.median(e[max(i - 1, 0):i + 2]) for i in range(len(e))])); p = c[max(k - 1, 0):k + 2].mean(0)[24 - h:25 + h, 24 - h:25 + h]; shot = [p * (q[0].reshape(-1, 3).mean(0) / p.reshape(-1, 3).mean(0))]; why += f' (shot {k})'
    print((x, y, r), why, '| heights newer, no grid, third, new', *[height(v, x, y).round().astype(int).tolist() for v in V], '| rim newer, no grid, new', *[rim(v, max(r, 3)) for v in (q[0], q[1], q[3])], '| grid %', *[grid(v, max(r, 3)) for v in (q[0], q[1], q[3])])
    im = np.hstack([np.pad(np.uint8(np.clip(c, 0, 255)).repeat(5, 0).repeat(5, 1), ((16, 2), (1, 1), (0, 0))) for c in q] + [np.pad(np.uint8(np.clip(m, 0, 255)), ((16, 2), (1, 1), (0, 0)))] + [np.pad(np.uint8(np.clip(c, 0, 255)).repeat(5, 0).repeat(5, 1), ((16, 2), (1, 1), (0, 0))) for c in shot]); cv2.putText(im, f'{x},{y} r{r} newer | no grid | third | NEW | disc | {why}', (3, 12), 0, .42, (255,) * 3, 1); t.append(im)
for i in range(0, len(t), 6): sheet(f'u5-{i // 6}', t[i:i + 6])
