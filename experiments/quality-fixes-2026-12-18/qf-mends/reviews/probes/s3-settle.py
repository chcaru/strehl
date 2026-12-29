"""Doubtful fallen lights, one table: each colour over its ring in newer, second candidate, shot through the finish; and with no finish at all, in the root of the camera's light, merge, mend and the best
mean of three planes within 8 of the mend's shot (green), with its spread. Then crops through depth."""
from base import *
sys.argv += ['']; Q = {'one': [(4261, 4881), (4110, 5296)], 'two': [(2455, 3607), (2452, 3608), (2417, 3213), (2302, 2816), (2030, 3399), (2374, 2767)], 'three': [(3160, 1491), (3174, 1500), (3414, 2218), (3422, 2197), (3376, 2506), (3514, 2530), (3278, 2305), (3576, 2218), (3325, 1846), (3400, 2161)]}
Q = {n: Q[n] for n in (sys.argv[1].split(',') if sys.argv[1] else Q)}; yy, xx = np.mgrid[-6:7, -6:7]; rr = np.hypot(yy, xx); K = ((rr < 1.3) / (rr < 1.3).sum() - ((rr > 2.8) & (rr < 5.6)) / ((rr > 2.8) & (rr < 5.6)).sum()).astype(np.float32); who, mends = parts(); N, B, C, S = (pic(q) for q in ('newer', 'first', 'candidate', 'shots-whole')); t = []; h = 14
for n, some in Q.items():
    w = win(n); x0, y0 = w.where(0, 0); q = np.load(A / f'out/mends-{n}-chosen.npz'); light = q['light']; b = np.load(A / f'out/base-{n}.npy', mmap_mode='r')
    def shot(x, y): c = who[y - Y - 14:y - Y + 15, x - 14:x + 15]; return mends[int(np.bincount(c[c >= 0]).argmax())]['shot']
    cut = {}
    for k in range(len(w.numbers)):
        want = [(x, y) for x, y in some if abs(k - shot(x, y)) <= 9]
        if want:
            p = w.planes[k]
            for x, y in want: cut[x, y, k] = np.array(p[y - y0 - 20:y - y0 + 21, x - x0 - 20:x - x0 + 21], np.float32)
    for x, y in some:
        c = who[y - Y - 14:y - Y + 15, x - 14:x + 15]; k0 = mends[int(np.bincount(c[c >= 0]).argmax())]['shot']; s = np.s_[y - y0 - 20:y - y0 + 21, x - x0 - 20:x - x0 + 21]; g = np.s_[y - Y - 8:y - Y + 9, x - 8:x + 9]
        fin = [cv2.filter2D(np.float32(v[g]) / 257, cv2.CV_32F, K)[7:10, 7:10].max((0, 1)).round().astype(int).tolist() for v in (N, C, S)]
        raw = lambda a: cv2.filter2D(np.sqrt(np.maximum(np.array(a, np.float32), 0)), cv2.CV_32F, K); top = lambda f: [round(float(v), 1) for v in f[19:22, 19:22].max((0, 1))]; P3 = {k: np.mean([cut[x, y, k + d] for d in (-1, 0, 1)], 0) for k in range(k0 - 8, k0 + 9)}; f = {k: raw(v) for k, v in P3.items()}; k = max(f, key=lambda k: f[k][19:22, 19:22, 1].max()); g1 = f[k][6:-6, 6:-6, 1]
        print((x, y), 'finished', *fin, '| light: merge', top(raw(b[s])), 'mend', top(raw(light[s])), 'best', top(f[k]), 'at', k - k0, 'spread', round(float(1.4826 * np.median(np.abs(g1 - np.median(g1)))), 1), 'in part', int(who[y - Y, x]) >= 0)
        cr = [np.float32(v[y - Y - h:y - Y + h + 1, x - h:x + h + 1]) / 257 for v in (N, C, S)]; row = cr + [(lambda p: p * (cr[1].reshape(-1, 3).mean(0) / np.maximum(p.reshape(-1, 3).mean(0), 1e-6)))(np.sqrt(np.maximum(P3[k0 + d][20 - h:21 + h, 20 - h:21 + h], 0))) for d in (-8, -5, -2, 0, 2, 5)]; im = np.hstack([np.pad(np.uint8(np.clip(q, 0, 255)).repeat(6, 0).repeat(6, 1), ((16, 2), (1, 1), (0, 0))) for q in row]); cv2.putText(im, f'{x},{y} newer | second | shot | planes -8 -5 -2 0 2 5   {fin}', (3, 12), 0, .42, (255,) * 3, 1); t.append(im)
cv2.imwrite(str(O / f's3-{"-".join(Q)}.png'), np.vstack(t)[..., ::-1])
