"""The numbers of real pits, to set beside the made one (rings.py of the lane).    python -B pits.py      light
Half-size px and planes, as rings.py counts. For each pit: the floor's light, grain and plane (24 px window); round it (100 half-size px) every px's own sharp plane and its light there; rim = px whose own fine detail peaks at a plane where its light is over 10 times the floor's. Distance from the floor's middle to the nearest rim px, how many planes in front the rim is, its light over the floor's, its area share
within 40 px, and the free radius: how far from the middle the share of rim px stays under 5 %. The coarse depth (scale 4 under the haze rule, engine, cyR) at the middle, where there is one."""
import numpy as np
import own

PITS = {'cy/w0': {'P1': (3970, 3936), 'P2': (3976, 4053), 'P3': (3961, 3783), 'R1': (3842, 4094), 'R5': (3950, 4246), 'R6': (3872, 3679)}, 'be/w0': {'P1': (4950, 3580), 'P2': (4587, 3810), 'R3': (5276, 3958)}}
B = 110
for name, ps in PITS.items():
    W = own.Win(name)
    at = {}
    for k, (ux, uy) in ps.items():
        r, c = W.at(ux, uy)
        at[k] = (slice(max(r // 2 - B, 0), r // 2 + B), slice(max(c // 2 - B, 0), c // 2 + B), min(r // 2, B), min(c // 2, B))
    V = {k: [] for k in ps}
    for j in range(W.n):
        p = W.plane(j)
        g = (p[4] + p[1] + p[2] + p[11]) / 4
        for k, (a, b, *_) in at.items():
            V[k].append(g[a, b].copy())
    T = np.load('G:/strehl-work/qf-pitfloor/window/%s/took-4.npy' % ('cyR/w0' if name == 'cy/w0' else name))[0]
    for k in ps:
        v = np.stack(V[k])
        r, c = at[k][2:]
        s = np.s_[r - 12:r + 12, c - 12:c + 12]
        b = [own.dog(q[s[0].start - 6:s[0].stop + 6, s[1].start - 6:s[1].stop + 6], .5, 1.5)[6:-6, 6:-6] for q in v]
        cc = [np.mean((b[j] - b[j].mean()) * (b[j + 1] - b[j + 1].mean())) for j in range(W.n - 1)]
        A = int(np.argmax(cc))
        floor = np.median(v[A][s])
        # a rim px: its own fine detail (not a blur) is greatest at some plane within 60 of the floor's, and its light there is over 10 times the floor's
        from scipy.ndimage import gaussian_filter
        lo, hi = max(A - 60, 0), min(A + 61, W.n)
        e = np.stack([gaussian_filter((q - gaussian_filter(q, 1.5)) ** 2, 1) for q in v[lo:hi]])
        who = e.argmax(0) + lo
        top = np.take_along_axis(v, who[None], 0)[0]
        y, x = np.mgrid[:top.shape[0], :top.shape[1]]
        d = np.hypot(y - r, x - c)
        own_ = (top > 10 * floor) & (who > lo + 1) & (who < hi - 2)
        free = next((q for q in range(4, 100) if own_[(d < q)].mean() > .05), 100)
        n40 = own_ & (d < 60)
        t = T[(at[k][0].start + r) >> 4, (at[k][1].start + c) >> 4]
        clip = np.percentile(top[d < 60], 99)
        near = d[own_].min() if own_.any() else -1
        w = who[n40] - A
        print('%s %s floor plane %d, light %.0f DN, grain %.0f %%, noise of a px about %.0f %% | nearest rim %.0f px, free radius %d px | rim within 60 px: share %.2f, planes from the floor 10 50 90 %%: %s, light over the floor 50 90 99 %%: %s | coarse depth %d (off by %d)' % (
            name, k, A, floor, 100 * np.sqrt(max(cc)), 100 * np.sqrt(.202 * floor + .89) / floor, near, free, n40.sum() / (d < 60).sum(), np.percentile(w, (10, 50, 90)).astype(int).tolist() if n40.any() else '-',
            (np.percentile(top[n40], (50, 90, 99)) / floor).astype(int).tolist() if n40.any() else '-', t, t - A))
        # is the floor flat? the plane of the strongest fine energy, by 8 px blocks inside the free radius, and how the floor's light falls away with planes
        l = [np.median(q[s]) for q in v]
        print('      light of the floor window at planes -40 -20 -10 0 +10 +20 +40, over its own: ' + ' '.join('%.2f' % (l[A + o] / floor) if 0 <= A + o < W.n else '-' for o in (-40, -20, -10, 0, 10, 20, 40)))
