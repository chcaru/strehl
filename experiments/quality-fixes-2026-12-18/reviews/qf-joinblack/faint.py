"""Question 5: glints of one colour whose light is known, joined by today's rule, the mend, the build before it, and the mend with each colour's own clip.
    python -B faint.py made            the made glints
    python -B faint.py real            the 132 blue and 13 red peaks of the scarab's plane that come out lower: what the long exposure says there"""
from mine import *
from scipy import ndimage
from strips import strips

INKS = {'white': (1, 1, 1), 'blue': (.04, .05, 1), 'red': (1, .05, .04), 'green': (.05, 1, .05), 'gold': (1, .7, .12)}


class Made(Place):
    """64 px of dark ground (60 DN) with one glint; both exposures by the injected noise model; where the shorter one lies is known to the join, but for `lost` px."""

    def __init__(self, seed, ink, top, size, soft, ratio=80., lost=(0, 0), ground=60.):
        r = np.random.default_rng(seed)
        n = 48
        self.sites = [[0, 0, 0], [1, 0, 1], [0, 1, 1], [1, 1, 2], [0, 0, 1], [0, 0, 2], [1, 0, 0], [1, 0, 2], [0, 1, 0], [0, 1, 2], [1, 1, 0], [1, 1, 1]]
        self.ratio = ratio
        gx, gy = n / 2 + r.uniform(-1, 1), n / 2 + r.uniform(-1, 1)
        a, b = r.uniform(.3, .9, 2)

        def scene(x, y, c):
            return ground * (1 + .3 * np.sin(a * x + c) * np.sin(b * y)) + ink[c] * top / (1 + np.exp(np.clip((np.hypot(x - gx, y - gy) - size) / soft, -50, 50)))
        off, res = ((0, 0), (1, 0), (0, 1), (1, 1)), ((0, 0), (.1, -.05), (-.04, .12), (.13, .1))
        away = r.uniform(-.45, .45, 2)
        y, x = np.mgrid[:n, :n].astype(float)
        self.exp = []
        for e in (0, 1):
            shots = []
            for (ox, oy), (rx, ry) in zip(off, res):
                # Photosite (x, y) of shot k holds the scene's light at (x - ox - rx, y - oy - ry).
                v = np.choose((y % 2 + x % 2).astype(int), [scene(x - ox - rx + e * (away[0] + lost[0]), y - oy - ry + e * (away[1] + lost[1]), c) for c in range(3)]) / (ratio if e else 1)
                v = v + r.normal(size=v.shape) * noise(v)
                shots.append(np.clip(np.round(v + BLACK), 0, 16383))
            self.exp.append(Shots(np.stack(shots), off, (1, 1, 1, 1), res))
        q = np.arange(4, n // 2 - 4)
        self.shape = 12, len(q), len(q)
        at = np.stack([np.stack(np.meshgrid(2. * q + dx + .37, 2. * q + dy + .41)) for dx, dy, _ in self.sites])
        self.at = [(at[:, 0], at[:, 1]), (at[:, 0] - away[0], at[:, 1] - away[1])]
        self.true = np.stack([scene(at[p, 0], at[p, 1], c) for p, (_, _, c) in enumerate(self.sites)])
        self.near = np.ones(self.shape, bool)
        self.work()


def made(n=60):
    ways = {'today': lambda P: P.today(), 'mend': lambda P: P.mend(), 'before': lambda P: P.mend(build='before'), 'own clip': lambda P: P.mend(own=True), 'long': lambda P: P.long}
    for lost in ((0, 0), (.4, -.3)):
        print('the shorter exposure is where the join thinks' if lost == (0, 0) else 'the shorter exposure lies 0.5 px from where the join thinks')
        for word, tops in (('1.02 to 1.5', (1.02, 1.5)), ('1.5 to 3', (1.5, 3)), ('0.7 to 1.0', (.7, 1.))):
            for name, ink in INKS.items():
                rows = {k: [] for k in ways}
                for s in range(n):
                    r = np.random.default_rng(1000 + s)
                    P = Made(s, ink, 15871 * r.uniform(*tops), r.uniform(.6, 2.2), r.uniform(.25, .6), lost=lost)
                    true = P.lay(P.true)
                    c = int(np.argmax(ink))
                    dark = [q for q in range(3) if ink[q] < .3]
                    touched = P.lay((ramp(P.window) > 0) * 1.) > 0
                    for k, f in ways.items():
                        v = P.lay(f(P))
                        t = true[..., c]
                        peak = t > .8 * t.max()
                        flux = t - 60 > .02 * t.max()
                        e = (v - true)[..., dark][touched[..., dark]] if dark else np.zeros(1)
                        rows[k].append((v[..., c].max() / t.max() - 1, v[..., c][peak].mean() / t[peak].mean() - 1, v[..., c][flux].sum() / t[flux].sum() - 1, (v[..., c] > t.max() / 2).sum() / max((t > t.max() / 2).sum(), 1) - 1,
                                        np.sqrt((e ** 2).mean()), 100 * (abs(e) > 200).mean()))
                line = '   %-6s peak %-11s of the clip:' % (name, word)
                for k, v in rows.items():
                    v = np.array(v)
                    line += ' | %-8s top %+5.1f (%4.1f) crown %+5.1f (%4.1f) light %+5.1f area %+5.1f, dark colours %4.0f DN, %4.1f %% over 200' % (k, 100 * v[:, 0].mean(), 100 * v[:, 0].std(), 100 * v[:, 1].mean(), 100 * v[:, 1].std(), 100 * v[:, 2].mean(), 100 * v[:, 3].mean(), v[:, 4].mean(), v[:, 5].mean())
                print(line.replace(' | ', '\n      '), flush=True)


def real():
    for name, plane in (('scarab', 126),):                                      # the beetle's strips are not kept
        full = strips(name, plane)
        seen, n = ndimage.label(full('off', 'near', 1, 'u1') >= 4, np.ones((3, 3)))
        size, boxes = np.bincount(seen.ravel()), ndimage.find_objects(seen)
        for c, word in ((2, 'blue'), (0, 'red')):
            t, m, l = [full(*a, c) for a in (('off', 'joined'), ('long', 'joined'), ('off', 'base'))]
            rows = []
            for k, box in enumerate(boxes, 1):
                if size[k] < 4:
                    continue
                box = tuple(slice(max(s.start - 2, 0), s.stop + 2) for s in box)
                at = ndimage.binary_dilation(seen[box] == k, np.ones((3, 3)), 2)
                a, b, d = [np.where(at, v[box], -1) for v in (t, m, l)]
                i = np.unravel_index(a.argmax(), a.shape)
                rows.append((a.max(), b.max(), d.max(), a[i], b[i], d[i], size[k]))
            r = np.array(rows)
            low = (r[:, 1] < .99 * r[:, 0]) & (r[:, 0] < 31738)
            q = r[low]
            held = q[:, 2] < 12000                                              # the long exposure's own peak of this colour is far from its clip: it is the light
            print('%s %s: %d glints, %d lower with the mend. At %d of them the long exposure holds this colour everywhere (top under 12,000): today\'s top %.0f, mend\'s %.0f, the long one\'s %.0f (means); mend within 4 noises of the long top at %d, today at %d' % (
                name, word, len(r), low.sum(), held.sum(), q[held, 0].mean(), q[held, 1].mean(), q[held, 2].mean(),
                (abs(q[held, 1] - q[held, 2]) < 4 * noise(q[held, 2])).sum(), (abs(q[held, 0] - q[held, 2]) < 4 * noise(q[held, 2])).sum()))
            print('     the other %d: today, mend, long (tops): %s' % ((~held).sum(), [tuple(int(v) for v in x[:3]) for x in q[~held][:12]]))
            allheld = (r[:, 2] < 12000)
            for w, v in (('today', r[allheld, 0]), ('mend', r[allheld, 1])):
                e = v / r[allheld, 2]
                print('     every glint whose %s the long one holds, %d: %s top over the long one\'s: 5, 50, 95 %% %s; over 1.1 at %.1f %%' % (word, allheld.sum(), w, np.percentile(e, (5, 50, 95)).round(3).tolist(), 100 * (e > 1.1).mean()), flush=True)


if __name__ == '__main__':
    guard()
    {'made': made, 'real': real}[sys.argv[1]]()
    print('peak commit %.2f GB' % guard.peak)
