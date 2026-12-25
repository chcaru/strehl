"""B3, the split by size a second way. The ENGINE's own winners (its processor fold under the haze rule), and a pyramid that is not the lane's:
OpenCV's pyrDown and pyrUp on the mean of a colour's four green sites. At every sample of every size the engine's winning plane gives its band, the
engine's averaging gate its share against the mean of all planes. Then one size at a time takes the sharp plane instead."""
import numpy as np, cv2, replay as r
w = r.window(); z = np.load(r.G / 'engine-rule.npz'); win, chosen = z['winner'], z['chosen'] / 255.; NB = 7; n = len(w.frames)
def half(a): return .25 * (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2])
def bands(a):
    g = [a]; [g.append(cv2.pyrDown(g[-1], borderType=cv2.BORDER_REPLICATE if False else cv2.BORDER_REFLECT_101)) for _ in range(NB)]
    return [g[k] - cv2.pyrUp(g[k + 1], dstsize=g[k].shape[::-1]) for k in range(NB)] + [g[NB]]
def total(B):
    a = B[-1]
    for k in range(NB - 1, -1, -1): a = cv2.pyrUp(a, dstsize=B[k].shape[::-1]) + B[k]
    return a
sharp = {'P1': 84, 'P2': 95}; keep = {}; S = M = None
for q in range(n):
    B = bands(half(w.planes[q][..., 1]).astype(np.float32))
    if S is None:
        S, M = [np.zeros_like(b) for b in B], [np.zeros_like(b) for b in B]
        at = [np.ix_(np.minimum(np.arange(b.shape[0]) * 2 * (1 << k), 2591), np.minimum(np.arange(b.shape[1]) * 2 * (1 << k), 2591)) for k, b in enumerate(B)]
        WN = [win[k][at[k]] for k in range(8)]; CH = [chosen[k][at[k]] if k < 7 else None for k in range(8)]
    for k, b in enumerate(B): m = WN[k] == w.numbers[q]; S[k][m] = b[m]; M[k] += b / n
    if w.numbers[q] in sharp.values(): keep[w.numbers[q]] = B
CH[7] = CH[6][::2, ::2][:S[7].shape[0], :S[7].shape[1]]
now = [np.where(WN[k] >= 0, M[k] + CH[k] * (S[k] - M[k]), M[k]) for k in range(8)]
def only(B, k): return total([b if j == k else np.zeros_like(b) for j, b in enumerate(B)])
for p, s in sharp.items():
    d = np.load(r.G / f'out/disc-{p}.npz'); b, m = d['box'], d['m']; full = np.zeros((2592, 2592), bool); full[b[1] - 2560:b[3] - 2560, b[0] - 3072:b[2] - 3072] = m; h = full[::2, ::2]
    print(p, 'mean green over the disc: engine winners with the other pyramid %.0f, sharp plane %.0f' % (total(now)[h].mean(), total(keep[s])[h].mean()))
    for k in range(8):
        v = win[k][full]; off = np.abs(v - s)
        print('   %3d px  planes that win: median %3d, share of the disc over 8 from the sharp plane %.2f, within 5 %.2f | light carried %6.0f, sharp plane %6.0f | this size alone from the sharp plane: sum %6.0f'
              % (2 << k, np.median(v), (off > 8).mean(), (off <= 5).mean(), only(now, k)[h].mean(), only(keep[s], k)[h].mean(), total([keep[s][j] if j == k else now[j] for j in range(8)])[h].mean()))
    for name, ks in (('2 and 4 px', (0, 1)), ('2, 4, 8 px', (0, 1, 2)), ('2 to 16 px', (0, 1, 2, 3)), ('16 px and up', (3, 4, 5, 6, 7))): print('   the sizes %s from the sharp plane: sum %.0f' % (name, total([keep[s][j] if j in ks else now[j] for j in range(8)])[h].mean()))
