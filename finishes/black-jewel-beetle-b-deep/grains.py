"""The loose red and tan grains of clean.py's four fields, covered again (mend 1). Called by clean.py.

Before: one fixed shift of the whole box by np.roll. Near two of its sides the skin came from the far side of the box, up to 1,000 px away, and
nobody asked whether its colour fits, or whether a glint lay there. Now each grain by itself. The wide light under it, and so its colour, is
carried in from the clean px round it, in each of the three colours; the fine structure comes from clean skin near by, that place first whose
wide light and colour are nearest. The source is always a real neighbour in the whole picture, at most REACH px away in x and in y, and never a
grain, another cover or a glint. What only leans on a glint or a scale (its warm side, no grain) is no loose grain and stays; no cover takes px
of such a thing."""
import cv2, numpy as np
REACH, PAD, LEAN, GLINT, COLOUR, LIGHT, DARK = 90, 150, .30, 1.7, .6, 1.8, 12.    # px; px; share of the ring held by something as light and not red; stops over its surround
g = lambda x, s: cv2.GaussianBlur(x, (0, 0), s)
disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
norm = lambda v: np.maximum(.5 * (v @ np.array([.2126, .7152, .0722], np.float32)) + .5 * v.max(-1), 0)
OFFSETS = [(int(round(r * np.sin(a))), int(round(r * np.cos(a)))) for r in range(14, REACH + 1, 8) for a in np.linspace(0, 2 * np.pi, max(8, r // 4), endpoint=False)]


def carried(e, ok):
    """the wide light of the clean px, carried under the rest: the nearest first, farther only where there is none"""
    f, rest = np.zeros_like(e), np.ones(ok.shape, np.float32)
    for sg in (2, 4, 8, 16, 32):
        c = g(ok, sg); t = np.clip(c / .25, 0, 1) * rest; f += g(e * ok[..., None], sg) / np.maximum(c, 1e-4)[..., None] * t[..., None]; rest = rest - t
    return g(f, 1.5)


def judge(v, new, q, ok):
    """What is wrong in the old cover `new` of the px q? v: the master there, DN; ok: 1 on clean px. -> mask. Wrong: a colour or a light that is not that of
    the clean skin round it (COLOUR, LIGHT, in stops, over a blur of 2.5 px), or a bite out of something light that is not red."""
    e = np.log2(np.maximum(v, 0) + DARK); L = e.mean(-1); f = carried(e, (ok * (L < g(L, 8) + GLINT)).astype(np.float32)); w = q.astype(np.float32)
    d = g((np.log2(np.maximum(new, 0) + DARK) - f) * w[..., None], 2.5) / np.maximum(g(w, 2.5), 1e-2)[..., None]; l = d.mean(-1); c = np.abs(d - l[..., None]).max(-1)
    s = np.stack([g(v[..., i], 1) for i in range(3)], -1); N = norm(s); light = (N > 100) & (N > 2 ** (f.mean(-1) + 2)) & ((s[..., 0] < 1.05 * s[..., 1]) | (s[..., 0] < 1.15 * s[..., 2]))
    n_, lab = cv2.connectedComponents(light.astype(np.uint8)); part = np.bincount(lab.ravel(), w.ravel(), n_) / np.maximum(np.bincount(lab.ravel(), minlength=n_), 1); light &= (part < .7)[lab]      # a thing covered almost whole was no bite: it is gone, as was meant
    bad = (q & ((c > COLOUR) | (np.abs(l) > LIGHT) | light)).astype(np.uint8); bad = cv2.morphologyEx(bad, cv2.MORPH_OPEN, disc(1))
    return cv2.dilate(bad, disc(6)) & q.astype(np.uint8)


def cover(m, raw, zone, taken, DN, only, under, laid):
    """m: the master (written to); raw: 1 on the red light of a grain; zone: 1 in the fields; taken: 1 where another fill lies; laid: gets 1 where light changed.
    -> mask of what was covered, list of covers (x, y, px), the farthest source"""
    H, W = raw.shape; n, lab, st, mid = cv2.connectedComponentsWithStats(cv2.morphologyEx(raw, cv2.MORPH_CLOSE, disc(1)), connectivity=8); Q = np.zeros_like(raw); leans = 0; keep = np.zeros_like(raw)
    for i in range(1, n):                                                               # is it a grain, or the warm side of something else?
        x, y, w, h, _ = st[i]; s = np.s_[max(y - 12, 0):y + h + 12, max(x - 12, 0):x + w + 12]; v = np.asarray(m[s]).astype(np.float32) * DN; q = (lab[s] == i).astype(np.uint8)
        v = np.stack([g(v[..., c], 1) for c in range(3)], -1); N = norm(v); other = (N > .6 * np.percentile(N[q > 0], 90)) & (raw[s] == 0) & ((v[..., 0] < 1.05 * v[..., 1]) | (v[..., 0] < 1.15 * v[..., 2]))
        ring = (cv2.dilate(q, disc(3)) > 0) & (q == 0)
        if other[ring].mean() > LEAN: leans += 1; keep[s] |= q; continue
        Q[s] |= cv2.dilate(q, disc(3)) & (1 - cv2.dilate((other & (N > 60)).astype(np.uint8), disc(1)))
    Q &= zone & (1 - keep) & (1 - taken); done = np.zeros_like(Q); out = []; new = []; reach = 0; bare = 0
    n, lab, st, mid = cv2.connectedComponentsWithStats(Q & only, connectivity=8)
    for i in range(1, n):
        x, y, w, h, area = st[i]; Y0, Y1, X0, X1 = max(y - PAD, 0), min(y + h + PAD, H), max(x - PAD, 0), min(x + w + PAD, W); s = np.s_[Y0:Y1, X0:X1]
        v = np.asarray(m[s]).astype(np.float32) * DN; q = lab[s] == i; k = q.astype(np.uint8); clean = (cv2.dilate(Q[s], disc(1)) == 0) & (taken[s] == 0) & (keep[s] == 0)
        e = np.log2(np.maximum(v, 0) + 3); L = e.mean(-1); ok = clean.astype(np.float32); f = carried(e, ok * (L < g(L, 8) + GLINT)); wide = g(e * ok[..., None], 5) / np.maximum(g(ok, 5), 1e-3)[..., None]; hp = e - wide
        glint = cv2.dilate((g(hp.mean(-1), 1) > GLINT).astype(np.uint8), disc(4)) > 0; good = clean & ~glint
        soft = np.clip(g(k.astype(np.float32), 1.2) * 1.3, 0, 1); r, c = np.nonzero(soft > .02); aim = f[r, c]; got = np.zeros(len(r), bool); z = np.zeros((len(r), 3), np.float32); L = []
        for dy, dx in OFFSETS:
            a, b = r + dy, c + dx; t = (a >= 0) & (b >= 0) & (a < q.shape[0]) & (b < q.shape[1]); t[t] = good[a[t], b[t]]
            if t.mean() > .15: L.append((np.abs(wide[a[t], b[t]] - aim[t]).sum(-1).mean() - .8 * t.mean() + .002 * np.hypot(dy, dx), dy, dx, t))
        L.sort(key=lambda t: t[0]); T = np.zeros(q.shape, np.uint8)
        for small in (3, 1, 0):                                                         # the best place first, in whole pieces before single px: no mosaic
            for _, dy, dx, t in L:
                t = t & ~got
                if small: T[r, c] = t; t = cv2.morphologyEx(T, cv2.MORPH_OPEN, disc(small))[r, c] > 0
                if t.any(): z[t] = hp[r[t] + dy, c[t] + dx]; got |= t; reach = max(reach, abs(dy), abs(dx))
                if got.all(): break
        bare += int((~got).sum()); o = z.mean(-1, keepdims=True); z = np.clip(o, -1.5, GLINT) + np.clip(z - o, -.6, .6)
        new.append((s, r, c, np.maximum(np.exp2(aim + z) - 3, 0), q)); out.append((*np.round(mid[i]).astype(int).tolist(), int(area)))
    for s, _, _, _, q in new: done[s] |= q.astype(np.uint8)
    under(done, keep)
    for s, r, c, lent, q in new:                                                        # laid at the end, so that no cover is ever a source
        soft = np.clip(g(q.astype(np.float32), 1.2) * 1.3, 0, 1); u = np.zeros((*q.shape, 3), np.float32); u[r, c] = lent
        v = np.asarray(m[s]).astype(np.float32) * DN; m[s] = (v * (1 - soft[..., None]) + u * soft[..., None]) / DN; laid[s] |= (soft > 0).astype(np.uint8)
    print('grains: covered in %d places, %d px; %d left, the warm side of something light; farthest source %d px; %d px had no source and hold the wide light alone' % (len(out), done.sum(), leans, reach, bare))
    return done, out, reach
