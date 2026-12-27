"""Line 7 again: the shift from px that are over 24 px from the mask and unlit, and what the two switches alone feign in a window, where nothing is moved."""
from rv import *
import tifffile
NEW = next((HIS.parent / 'whole/green-scarab').glob('hand-*')) / 'master.tiff'; T = 128; r = np.load(R / 'out/field.npy'); P, C = (tifffile.memmap(f, mode='r') for f in (NEW, MASTER['cure'])); mask = np.load(R / 'out/mask-whole.npy', mmap_mode='r'); W = P.shape[1]
def shift(p, q, f, free=False):
    gy, gx = np.gradient((p + q) / 2); t = p - q; o = f.copy(); o[:12] = o[-12:] = False; o[:, :12] = o[:, -12:] = False; gx, gy, t = gx[o], gy[o], t[o]; A = np.array([[(gx * gx).sum(), (gx * gy).sum()], [(gx * gy).sum(), (gy * gy).sum()]], float); return np.linalg.solve(A + 1e-9 * np.eye(2), [(gx * t).sum(), (gy * t).sum()]), (gx * gx).sum() + (gy * gy).sum()
sh = np.fft.rfftfreq(T); mv = lambda v: np.fft.irfft(np.fft.rfft(v, axis=1) * np.exp(-2j * np.pi * sh * .1), n=T, axis=1).astype(np.float32); g = lambda v: np.sqrt(np.clip(v[..., 1], 0, .6)); out = []
for a, b, rad, i, any_ in r[:, :5]:
    a, b = int(a) - 64, int(b) - 64; s = np.s_[a:a + T, b:b + T]; z = np.pad(np.asarray(mask[max(a - 24, 0):a + T + 24, max(b - 24, 0):b + T + 24]) > 0, 0); p, c = np.array(P[s]), np.array(C[s])
    near = cv2.dilate(z.astype(np.uint8), M.disc(24))[a - max(a - 24, 0):, b - max(b - 24, 0):][:T, :T] > 0; lit = cv2.dilate(((np.maximum(p, c)).max(2) > .6).astype(np.uint8), M.disc(6)) > 0; f = ~near & ~lit
    if f.mean() < .3: continue
    d, e = shift(g(c), g(p), f); m, _ = shift(g(c), mv(g(p)), f); out.append((a, b, rad, i, any_, *d, m[0] - d[0], e / f.sum()))
o = np.array(out); np.save(R / 'out/shift.npy', o); k = (o[:, 7] > .07) & (o[:, 7] < .13) & (o[:, 8] > np.median(o[:, 8])); m = np.hypot(o[:, 5], o[:, 6])
print('tiles', len(o), 'with drawing and a control that reads', k.sum()); 
for lab, q in (('inside', o[:, 3] == 1), ('outside', o[:, 4] == 0)): q = q & k; print(lab, q.sum(), 'shift px: middle, 9 of 10, 99 %, most', np.quantile(m[q], [.5, .9, .99, 1]).round(4), 'mean x, y', o[q, 5:7].mean(0).round(4), 'control middle', np.median(o[q, 7]).round(4)); j = np.argsort(-np.where(q, m, 0))[:6]; print('   farthest', [(int(o[t, 0] + 64), int(W - 1 - o[t, 1] - 64), round(m[t], 3)) for t in j])
for name in NAMES:
    w, (x0, y0), F, cure = his(name); h, wd = w.shape; N = np.load(R / f'out/N-{name}.npy'); mk = np.load(R / f'out/maskF-{name}.npy'); D = {'F': [], 'N': []}
    for y in range(64, h - 192, T):
        for x in range(64, wd - 192, T):
            s = np.s_[y:y + T, x:x + T]
            if (cure[s].max(2) < .001).any(): continue
            for k_, v in (('F', F), ('N', N)): D[k_].append(np.hypot(*shift(g(cure[s]), g(v[s]), np.ones((T, T), bool))[0]))
    print(name, 'all px of a tile, against the cure, 9 of 10 and most: the window\'s own fold', np.quantile(D['F'], [.9, 1]).round(3), 'the new master', np.quantile(D['N'], [.9, 1]).round(3), 'the two alike to', np.abs(np.array(D['F']) - D['N']).max().round(4))
