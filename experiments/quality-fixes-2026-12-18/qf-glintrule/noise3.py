"""How much of one plane's noise each arm lets through, free of focus: the same planes folded twice, each time with fresh noise added by hand, and the difference of the two.
    python -B noise3.py [subject ...]
Two folds of disjoint planes (noise.py) read focus and not noise on the beetle, whose fine texture sits on few planes. Here both folds hold every plane.
The noise added to a sample has the power that the kept planes give their luma there, twice that for a single site: large where a shorter exposure filled. Kinds of site and the unit as noise.py has them (its noise.npz): 1 is one plane's noise.
Check, printed as "one plane": the same figure for the planes themselves, before any fold; it must be near 1. Must fail: "today, twice the noise", which must read 4."""
import hashlib

from fin import *

rng = np.random.default_rng(1225)
sys_argv = sys.argv[1:] or SUBJECTS


def copies(name, scale=1.):
    """Two windows with fresh noise; returns the mean figure of the planes themselves where a shorter exposure filled them."""
    h = head(name)
    n = h['rect'][2] * h['rect'][3]
    dirs = [OUT / name / ('noisy-%d' % k) for k in (0, 1)]
    got, lists = [], [head(name), head(name)]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
    with open(KEPT[name] / 'planes.bin', 'rb') as f, open(dirs[0] / 'planes.bin', 'wb') as a, open(dirs[1] / 'planes.bin', 'wb') as b:
        at = 0

        def take(count):
            nonlocal at
            at += count
            return f.read(count)

        def same(upto):
            raw = take(upto - at)
            a.write(raw)
            b.write(raw)
        for q, fr in enumerate(h['frames']):
            off, listed, _ = fr['blocks'][12]
            f.seek(off)
            if listed > n:
                v = np.frombuffer(f.read(4 * n), '<f4')
            else:
                raw = f.read(2 * n + 8 * listed)
                v = np.frombuffer(raw, '<u2', n).astype('f4')
                v[np.frombuffer(raw, '<u4', listed, 2 * n)] = np.frombuffer(raw, '<f4', listed, 2 * n + 4 * listed)
            f.seek(at)
            s = scale * np.sqrt(2 * v)
            green = []
            for p, (off, listed, _) in enumerate(fr['blocks'][:12]):
                same(off)
                two = []
                if listed > n:
                    x = np.frombuffer(take(4 * n), '<f4')
                    for u, to in enumerate((a, b)):
                        y = np.maximum(x + s * rng.standard_normal(n, 'f4'), 0).astype('<f4')
                        to.write(raw := y.tobytes())
                        lists[u]['frames'][q]['blocks'][p][2] = hashlib.sha256(raw).hexdigest()
                        two.append(y)
                else:
                    x = np.frombuffer(take(2 * n), '<u2')
                    i = np.frombuffer(take(4 * listed), '<u4')
                    e = np.frombuffer(take(4 * listed), '<f4')
                    for u, to in enumerate((a, b)):
                        y = np.clip(np.rint(x + s * rng.standard_normal(n, 'f4')), 0, 65535).astype('<u2')
                        z = np.maximum(e + s[i] * rng.standard_normal(listed, 'f4'), 0).astype('<f4')
                        to.write(raw := y.tobytes() + i.tobytes() + z.tobytes())
                        lists[u]['frames'][q]['blocks'][p][2] = hashlib.sha256(raw).hexdigest()
                        y = y.astype('f4')
                        y[i] = z
                        two.append(y)
                if h['sites'][p][2] == 1 and p < 4:
                    green.append(two[0] - two[1])
            m = v > 200
            if m.sum() > 1000:
                got.append(np.median((.5 * (green[0] + green[1]))[m] ** 2 / (2 * v[m])) / .455)
        same((KEPT[name] / 'planes.bin').stat().st_size)
    for d, w in zip(dirs, lists):                                                 # this lane's own windows, listed as made
        text = json.dumps(w).encode()
        (d / 'window.json').write_bytes(text)
        (d / 'window.sha256').write_text(hashlib.sha256(text).hexdigest())
    return dirs, float(np.median(got))


for name in sys_argv:
    z = np.load(OUT / name / 'noise.npz')
    e = np.zeros(z['ref'].shape, bool)
    e[60:-60, 60:-60] = True
    P = z['P']
    for arms, scale in ((('today', 'rule', 'rule, no layer'), 1.), (('today, twice the noise',), 2.)):
        dirs, one = copies(name, scale)
        print('%s, noise %g times: one plane %.2f' % (name, scale, one), flush=True)
        with render.held('noise3-' + name, 14):
            for a in arms:
                g = []
                for d in dirs:
                    v, _ = finish(name, d, NAMES[a.split(', twice')[0]], tag='half')
                    m = np.fromfile(OUT / name / 'half/light-processor.f32', '<f4').reshape(-1, *P.shape)
                    g.append((.5 * (m[1] + m[2]), .5 * (v[0::2, 1::2, 1] + v[1::2, 0::2, 1]) * 14848))
                f = [(g[0][k] - g[1][k]) ** 2 / (2 * P) for k in (0, 1)]
                print('  %-24s' % a, ' | '.join('%s: merge %.3f, mean %.2f; finished %.3f' % (k, np.median(f[0][z[m] & e]) / .455, f[0][z[m] & e].mean(), np.median(f[1][z[m] & e]) / .455) for k, m in (('core', 'core'), ('filled', 'fill'), ('edge', 'edge'), ('plain', 'plain'))), flush=True)
    for d in dirs:
        for f in ('planes.bin', 'window.json', 'window.sha256'):
            (d / f).unlink()
        d.rmdir()
