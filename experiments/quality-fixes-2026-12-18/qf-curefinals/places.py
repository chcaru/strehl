"""The places, drawn before any new picture was opened. Seeds in the text. Reads the chosen pictures, the first masters and the old masks only."""
from common import *
P = {}; R = Z.parent / 'qf-refinish/new'
mask = {'beetle': cv2.resize(np.load(R / 'beetle/m/hits/mask4.npy'), (W, H), interpolation=0) > .5, 'scarab': np.load(R / 'scarab-hits/body.npy') > 0}
for s, seed in (('beetle', 26121), ('scarab', 26122)):
    r = np.random.default_rng(seed); ys, xs = np.nonzero(mask[s][::8, ::8]); got = []
    while len(got) < 24:
        i = r.integers(len(ys)); x, y = int(xs[i] * 8 + 4), int(ys[i] * 8 + 4)
        if 100 < x < W - 100 and 100 < y < H - 100 and all(max(abs(x - a), abs(y - b)) > 150 for a, b in got): got.append((x, y))
    # flat dark skin: cells of 48 px, wholly on the animal, 24 px from any hand work; middle light of the first master 10 to 60 DN; the four with the least fine structure over the noise that light has, over 1,200 px apart
    m = up(s, 'base'); L = []; e = cv2.erode(mask[s].astype(np.uint8), np.ones((9, 9), np.uint8)); fill = cv2.imread(str(R / 'beetle/m/hits/fill-deep.png'), 0) > 0 if s == 'beetle' else np.load(Z.parent / 'agent-develop-scarab/hits/drawn.npy') > 0; lay = cv2.imread(str(R / 'beetle/m/hits/lay-deep.png'), 0) > 0 if s == 'beetle' else fill; bad = cv2.dilate((fill | lay).astype(np.uint8), np.ones((49, 49), np.uint8))
    for y in range(0, H - 48, 480):
        g = np.asarray(m[y:y + 480]).astype(np.float32) @ np.array([.2, .6, .2], np.float32) * DN; h = cv2.GaussianBlur(g, (0, 0), .8) - cv2.GaussianBlur(g, (0, 0), 3)
        for a in range(0, 480, 48):
            for b in range(96, W - 96, 48):
                w = np.s_[a:a + 48, b:b + 48]
                if y + a + 48 > H or not e[y + a:y + a + 48, b:b + 48].all() or bad[y + a:y + a + 48, b:b + 48].any(): continue
                l = float(np.median(g[w]))
                if 10 < l < 60: L.append((float(np.abs(h[w]).max() / np.sqrt(l + 5)), b + 24, y + a + 24, round(l, 1)))
    L.sort(); flat = []
    for v, x, y, l in L:
        if len(flat) < 4 and all(np.hypot(x - a, y - b) > 1200 for a, b, _ in flat): flat.append((x, y, l))
    P[s] = dict(lot=got, flat=flat, shots=[list(frame(n)) for n in WIN[s]]); print(s, len(L), P[s])
(Z / 'places.json').write_text(json.dumps(P))
