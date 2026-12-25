"""G: twelve places by lot, six a window, today against cure 2, sides and order by lot. The key goes to run/blind-key.json and is not printed."""
import json, secrets, numpy as np, cv2, os
from scipy import ndimage as nd
import replay as r, blocks as b
from bench.detail import picture
R = secrets.SystemRandom(); H = r.HOME / 'run'; rows = []; seen = {'beetle': [(p[0], p[1]) for p in json.load(open(H.parent.parent / 'qf-pitdiscs/out/places.json')).values()] + [(4950, 3580), (4587, 3810), (4980, 3700), (4284, 3676), (4044, 3820), (4140, 4180)], 'scarab': [(4197, 5024), (3687, 5367), (3877, 5822), (3902, 4863), (3980, 4720), (4196, 4624), (4652, 5224), (4340, 4720), (4220, 5224), (4532, 4384), (4220, 4552), (4508, 4576), (4133, 4517), (3924, 5031), (4027, 5554), (4063, 4596)]}
for W, x0, y0 in (('beetle', 3072, 2560), ('scarab', 0, 0)):
    r.W = W; w = r.window(); x0, y0 = w.where(0, 0); G = H / W / 'out'; q = np.load(G / 'blocks.npz'); a = {'today': np.load(G / 'my-rule.npy', mmap_mode='r'), 'cure 2': np.load(G / 'v-c2.npy', mmap_mode='r')}; r.G = H / W; s, al = b.judge(np.asarray(a['today'])); ok = b.usable(q); good = (s >= .5) & (al >= .5); act = b.cut(np.load(G / 'v-c2-mask.npy').astype(np.float32)) > .3
    lit = b.cut((np.asarray(a['today'][..., 1]) > 3000).astype(np.float32)); C = {'pit or flat floor': np.argwhere(ok & ~good & (q['clamp'] > .5)), 'good skin': np.argwhere(ok & good), 'glint': np.argwhere(ok & (lit > .1) & (lit < .5)), 'hair': np.array([(p[0] // 24, p[1] // 24) for p in json.load(open(G / 'things.json'))]), 'where the cure acts': np.argwhere(ok & act)}
    gr = np.load(G / 'ev.npz')['ground']; e = b.cut((nd.distance_transform_edt(gr) + nd.distance_transform_edt(~gr) < 4).astype(np.float32)) > .05; e[:13], e[-13:], e[:, :13], e[:, -13:] = [False] * 4; C['edge of the ground' if W == 'beetle' else 'flat floor'] = np.argwhere(e) if W == 'beetle' else C['pit or flat floor']; used = list(seen[W])
    for kind, c in C.items():
        c = [tuple(int(v) for v in t) for t in c]; R.shuffle(c)
        for i, j in c:
            x, y = x0 + j * 24 + 12, y0 + i * 24 + 12
            if all(np.hypot(x - u, y - v) > 100 for u, v in used) and 64 <= x - x0 < w.shape[1] - 64 and 64 <= y - y0 < w.shape[0] - 64: break
        else: print('no place for', kind); continue
        used.append((x, y)); sl = np.s_[y - y0 - 64:y - y0 + 64, x - x0 - 64:x - x0 + 64]; o = ['today', 'cure 2']; R.shuffle(o); rows.append((dict(window=W, kind=kind, x=x, y=y, left=o[0], right=o[1]), [np.asarray(a[k][sl]) * np.array([2, 1, 1.6]) for k in o], float(np.clip(5 * np.median(a['today'][sl][..., 1]), 150, 6000))))
R.shuffle(rows); out = []; key = []
for n, (k, p, top) in enumerate(rows, 1):
    i = [picture(v, 0, top) for v in p]; line = lambda wd: np.full((512, wd, 3), 90, np.uint8); nat = line(264); nat[192:320, :128], nat[192:320, 136:] = i; big = [v.repeat(4, 0).repeat(4, 1) for v in i]; row = np.concatenate([line(60), nat, line(12), big[0], line(8), big[1]], 1).copy(); cv2.putText(row, str(n), (6, 270), 0, 1.2, (255, 255, 255), 2); out += [row, np.full((8, row.shape[1], 3), 90, np.uint8)]; key.append({'row': n} | k)
for k in range(3): cv2.imwrite(str(H / f'blind-{k + 1}.png'), np.concatenate(out[8 * k:8 * k + 8], 0)[..., ::-1])
json.dump(key, open(H / 'blind-key.json', 'w'), indent=1); print(len(rows), 'rows')
