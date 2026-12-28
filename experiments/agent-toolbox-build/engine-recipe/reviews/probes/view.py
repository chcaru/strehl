"""My own places: own restoration | one for both | apart x8, at 1:1 (400 px) and 3:1 (133 px): python -B view.py"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import cv2, numpy as np, pathlib
O = pathlib.Path('G:/strehl-work/tb-review-engine-recipe/crops')
for n in ('scarab-3', 'scarab-2'):
    z = np.load(O / f'{n}-all.npz'); a, b, c, under, seen, (x0, y0) = (z[k] for k in ('a', 'b', 'c', 'under', 'seen', 'at'))
    d = np.abs(a.astype(int) - b).max(2); lit = seen & (a.max(2) > 0)
    print(n, 'under the mask', int(under.sum()), 'px; 99 %', np.quantile(d[under], .99), 'most', d[under].max(), 'over 2:', f'{(d[under] > 2).mean():.3%}', '| signed mean by colour', (a.astype(int) - b)[under].mean(0).round(3), '| max anywhere lit', d[lit].max())
    ok = np.zeros_like(seen); ys, xs = np.where(seen); ok[ys.min() + 200:ys.max() - 199, xs.min() + 200:xs.max() - 199] = True
    box = lambda q, s: np.where(ok, cv2.boxFilter(q.astype(np.float32), -1, (s, s), borderType=cv2.BORDER_CONSTANT), -1)
    g = a.max(2).astype(np.float32); hf = np.abs(g - cv2.GaussianBlur(g, (0, 0), 1.5))
    places = {'worst133': np.unravel_index(box(np.where(under, d, 0), 133).argmax(), d.shape), 'worstpx': np.unravel_index(np.where(seen & under, d, -1).argmax(), d.shape),
              'glints': np.unravel_index(box(hf * under, 400).argmax(), d.shape), 'dark': np.unravel_index(np.where((cv2.boxFilter(under.astype(np.float32), -1, (133, 133)) > .02) & ok, -cv2.boxFilter(g, -1, (133, 133)), -1e9).argmax(), d.shape)}
    for k, (j, i) in places.items():
        rows = []; j = int(np.clip(j, ys.min() + 200, ys.max() - 200)) if k != 'worstpx' else j; i = int(np.clip(i, xs.min() + 200, xs.max() - 200)) if k != 'worstpx' else i
        J, I = j, i; Q = (int(np.clip(j, ys.min() + 200, ys.max() - 200)), int(np.clip(i, xs.min() + 200, xs.max() - 200))), (int(np.clip(j, ys.min() + 66, ys.max() - 66)), int(np.clip(i, xs.min() + 66, xs.max() - 66)))
        for (h, m), (j, i) in zip(((200, 1), (66, 3)), Q):
            s = np.s_[j - h:j + h, i - h:i + h]; t = [a[s], b[s], np.clip(d[s] * 8, 0, 255).astype(np.uint8)[..., None].repeat(3, 2)]
            rows.append(np.hstack([np.pad(cv2.resize(q, None, fx=m, fy=m, interpolation=cv2.INTER_NEAREST), ((0, 6), (0, 6), (0, 0))) for q in t]))
        w = max(r.shape[1] for r in rows); cv2.imwrite(str(O / f'my-{n}-{k}.png'), np.vstack([np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0))) for r in rows])[..., ::-1])
        print('  ', k, 'middle at', x0 + i, y0 + j, 'most in 133 px', d[j - 66:j + 66, i - 66:i + 66].max())
