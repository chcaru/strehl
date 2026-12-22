"""qf-unionnoise: what two more stops of light do to the dark body in the raw four-shot groups, before any fold or restoration.

    python -B armsraw.py read <p1 lum.npy> <nits.json> <p1 depth.tif> <hot-sites list> <out.npz>
    python -B armsraw.py say  <in.npz> <out.json> [<planes, as 6,7>]

    python -B armsraw.py draw <in.npz> <out dir> <place number> [...]

Ten focus positions, three captures: pass 1 (planes 68 to 77, 6 s, the night before), arm A (6 s), arm B (25 s). Places of 256 px on the dark
pronotum. Every group is put together with no demosaic (speckle.group) and its light finer than about 2 px is taken over the light.
Two captures share no photon, so for each pair of captures of one plane:
    repeats     the covariance at the offset at which the animal lies in the second (found from the coarser light, not from the speckle)
    sensor      the covariance at offset zero on the sensor, where the animal's offset is 3 px or more
    differs     a capture's own variance less what repeats: noise, and what the small slips leave
Expected noise: the injected model (0.4040 DN of variance a DN, read 1.334 DN, ISO 100), through the same filter.
Hot sites: each mapped site's excess over the middle of its eight neighbours of the same colour, median of all frames of a capture."""
import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

sys.dont_write_bytecode = True
import speckle as s

CAP = {'p1': (s.PASS['p1'], 68), 'a6': ('stack-1797966867078-651', 0), 'b25': ('stack-1797968031987-651', 0)}
SECONDS = {'p1': 6, 'a6': 6, 'b25': 25}
MORE = 72                                                     # room round a window for the animal's offset from day to day


def sites(path):
    out = []
    for line in open(path, encoding='utf-8'):
        f = line.replace(',', ' ').split()
        try:
            out.append((int(f[0]), int(f[1])))
        except (ValueError, IndexError):
            continue
    h = np.array(out)
    return h[(h[:, 0] > 2) & (h[:, 0] < s.W - 3) & (h[:, 1] > 2) & (h[:, 1] < s.H - 3)]


def ring(a, x, y):
    """Middle of the eight nearest sites of the same colour."""
    g = (x + y) & 1
    G = [(-1, -1), (1, -1), (-1, 1), (1, 1), (0, -2), (0, 2), (-2, 0), (2, 0)]
    R = [(-2, -2), (0, -2), (2, -2), (-2, 0), (2, 0), (-2, 2), (0, 2), (2, 2)]
    v = np.stack([np.where(g, a[y + G[i][1], x + G[i][0]], a[y + R[i][1], x + R[i][0]]) for i in range(8)])
    return np.median(v, 0)


def read(lum, nits, depth, hot, out):
    import noise
    import tifffile
    y = np.load(lum, mmap_mode='r')
    n = json.load(open(nits))
    z = cv2.resize(tifffile.TiffFile(depth).pages[0].asarray().astype(np.float32), (s.W, s.H), interpolation=cv2.INTER_NEAREST)
    P1 = s.placements(s.ROOT / 'maps' / 'p1.warpmap.txt')
    c = []
    for y0 in range(1900, 3700, 128):
        for x0 in range(2900, 6200, 128):
            w = np.s_[y0:y0 + s.SIZE, x0:x0 + s.SIZE]
            v = np.asarray(y[w])
            m, q = float(np.median(v)), np.percentile(z[w], (15, 50, 85))
            t = float(np.interp(np.log(max(m, 1e-9)), n['log_light'], n['nits']))
            if .4 <= t <= 5 and q[0] >= 68 and q[2] <= 77:
                c.append((float(np.median(np.abs(v - noise.blur(v, 1)))) / m, x0, y0, t, float(q[1])))
    c.sort()
    B = []
    for q in c:
        if all(abs(q[1] - g['x0']) >= s.SIZE or abs(q[2] - g['y0']) >= s.SIZE for g in B):
            k = int(round(q[4])) - 68
            if abs(q[4] - 73.5) <= 1.8:                      # planes 6 and 7 of the arms: the two whose groups pass in both arms
                k = 5 if q[4] < 73.5 else 6
            sx, sy = s.to_sensor(P1[68 + k], q[1] + s.SIZE / 2 - .5, q[2] + s.SIZE / 2 - .5)
            B.append(dict(x0=q[1], y0=q[2], nits=round(q[3], 2), k=k, x=int(round(sx - s.WIN / 2)), y=int(round(sy - s.WIN / 2)), flat=round(q[0], 4)))
        if len(B) == 40:
            break
    print(len(B), 'places')
    h = sites(hot)
    keep = {'places': np.array(json.dumps(B)), 'sites': h}
    m = MORE
    for name, (d, first) in CAP.items():
        G = s.base_groups(s.CAPS / d)
        ex = []
        for k in range(10):
            with ThreadPoolExecutor(2) as pool:
                for i, a in enumerate(pool.map(lambda f: s.decode(s.CAPS / d, f), G[first + k])):
                    ex.append(a[h[:, 1], h[:, 0]] - ring(a, h[:, 0], h[:, 1]))
                    for j, b in enumerate(B):
                        if b['k'] == k:
                            keep['%s_%d_%d' % (name, j, i)] = a[b['y'] - m - 2:b['y'] + s.WIN + m + 2, b['x'] - m - 2:b['x'] + s.WIN + m + 2].copy()
        keep['hot_' + name] = np.median(np.stack(ex), 0)
        print(name, 'read', flush=True)
    np.savez(out, **keep)


def cut(fr, dx=0, dy=0):
    """One group's green mean in the window moved by whole px, on the sensor grid."""
    m = MORE
    v = [f[m + dy:m + dy + s.WIN + 4, m + dx:m + dx + s.WIN + 4].astype(np.float64) for f in fr]
    return v


def offset(a, b):
    """Where the animal of window a lies in b (whole-window light between 2 and 8 px), whole px, and how well it fits."""
    g = lambda v: (cv2.GaussianBlur(v, (0, 0), 2) - cv2.GaussianBlur(v, (0, 0), 8)).astype(np.float32)
    A, B = g(np.log(np.maximum(a, 1))), g(np.log(np.maximum(b, 1)))
    S = cv2.matchTemplate(B, A[MORE:-MORE, MORE:-MORE], cv2.TM_CCOEFF_NORMED)
    _, top, _, (x, y) = cv2.minMaxLoc(S)
    return x - MORE, y - MORE, float(top)


def say(npz, out, planes='all', worse=''):
    """worse: `noise` adds noise to arm B's frames until they are as noisy for their light as arm A's: a control on the figures for B.
    planes: `all`, or the arm's planes to use, from 1, as 6,7."""
    D = np.load(npz)
    B = json.loads(str(D['places']))
    use = [j for j, b in enumerate(B) if planes == 'all' or str(b['k'] + 1) in planes.split(',')]
    print('planes', planes, 'places', len(use), 'by plane', {k + 1: sum(B[j]['k'] == k for j in use) for k in range(10)})
    names = list(CAP)
    # The noise of one group through the filter, for 1 DN of white noise a site.
    rng = np.random.default_rng(0)
    unit = np.mean([(s.ready(s.group(list(rng.standard_normal((4, s.WIN + 4, s.WIN + 4)) * 1. + 1000), 0, 0), 0) ** 2).mean() * 100 for _ in range(6)])
    res = {'filter': round(float(unit), 4)}
    for clip in (3, 0):
        T, own, lev, model = {}, {n: [] for n in names}, {n: [] for n in names}, {n: [] for n in names}
        for j in use:
            b = B[j]
            F = {n: [D['%s_%d_%d' % (n, j, i)] for i in range(4)] for n in names}
            if worse:
                L, q = (float(np.median(sum(F[n]))) / 4 for n in ('b25', 'a6'))
                add = np.maximum((L / q) ** 2 * (.4040 * np.maximum(np.stack(F['b25']), 0) * q / L + 1.334 ** 2) - (.4040 * np.maximum(np.stack(F['b25']), 0) + 1.334 ** 2), 0) ** .5
                F['b25'] = list(np.stack(F['b25']) + add * np.random.default_rng(j).standard_normal(add.shape))
            wide = {n: sum(F[n]) / 4 for n in names}
            wide = {n: cv2.blur(v, (2, 2)) for n, v in wide.items()}
            at = {n: s.group(cut(F[n]), b['x'], b['y']) for n in names}
            for n in names:
                L = float(np.median(at[n]))
                lev[n].append(L)
                own[n].append((s.ready(at[n], clip) ** 2).mean())
                model[n].append(unit * (.4040 * L + 1.334 ** 2) / L ** 2 * 1e4)
            for p, q in (('p1', 'a6'), ('p1', 'b25'), ('a6', 'b25')):
                dx, dy, fit = offset(wide[p], wide[q])
                if fit < .5 or max(abs(dx), abs(dy)) > MORE - 6:
                    T.setdefault((p, q, 'lost'), []).append(1)
                    continue
                # The colour pattern must stay in step: the window moves by even steps, the rest is read off the surface.
                ex, ey = 2 * round(dx / 2), 2 * round(dy / 2)
                g = s.group(cut(F[q], ex, ey), b['x'], b['y'])
                S = s.cross(s.ready(at[p], clip), s.ready(g, clip))
                u = max((s.at(S, dx - ex + i, dy - ey + k), i, k) for i in np.arange(-1.5, 1.51, .25) for k in np.arange(-1.5, 1.51, .25))
                Z = s.cross(s.ready(at[p], clip), s.ready(at[q], clip))
                T.setdefault((p, q, 'repeats'), []).append(u[0])
                T.setdefault((p, q, 'offset'), []).append(np.hypot(dx + u[1], dy + u[2]))
                if np.hypot(dx, dy) >= 3:
                    T.setdefault((p, q, 'sensor'), []).append(Z[s.LAG, s.LAG])
        name = 'held within 3 sigma' if clip else 'as it is'
        r = res[name] = {}
        mean = lambda v: float(np.mean(v))
        print('\n' + name + ', % of the light, light finer than about 2 px, one four-shot group')
        for n in names:
            r[n] = dict(level=round(float(np.median(lev[n])), 1), all=s.root(mean(own[n])), model_noise=s.root(mean(model[n])))
            print('  %-4s %2d s  level %6.1f DN   all of it %.2f   noise by the model %.2f' % (n, SECONDS[n], r[n]['level'], r[n]['all'], r[n]['model_noise']))
        for p, q in (('p1', 'a6'), ('p1', 'b25'), ('a6', 'b25')):
            v = T.get((p, q, 'repeats'))
            if not v:
                print(p, q, 'no place')
                continue
            c = mean(v)
            z = T.get((p, q, 'sensor'), [])
            e = np.std(v) / len(v) ** .5
            r[p + ' ' + q] = dict(places=len(v), lost=len(T.get((p, q, 'lost'), [])), offset=round(float(np.median(T[p, q, 'offset'])), 1), repeats=s.root(c), repeats_var_error=round(e, 3),
                                  differs={n: s.root(mean(own[n]) - c) for n in (p, q)}, sensor=s.root(mean(z)) if z else None,
                                  sensor_var=[round(mean(z), 3), round(float(np.std(z) / len(z) ** .5), 3)] if z else None)
            print('  %s and %s' % (p, q), r[p + ' ' + q])
        # Three captures, three covariances: each capture's own share of the common pattern, and what is left of its variance.
        k = {q: r[q]['repeats'] ** 2 for q in ('p1 a6', 'p1 b25', 'a6 b25') if q in r}
        if len(k) == 3:
            pat = {'p1': k['p1 a6'] * k['p1 b25'] / k['a6 b25'], 'a6': k['p1 a6'] * k['a6 b25'] / k['p1 b25'], 'b25': k['p1 b25'] * k['a6 b25'] / k['p1 a6']}
            r['solved'] = {n: {'animal': s.root(v), 'the rest': s.root(r[n]['all'] ** 2 - v), 'noise by the model': r[n]['model_noise']} for n, v in pat.items()}
            print('  solved', r['solved'])
    h, hot = D['sites'], {n: D['hot_' + n] for n in names}
    res['hot sites'] = {}
    for lo, hi in ((5, 20), (20, 80), (80, 1e4)):
        k = (hot['p1'] >= lo) & (hot['p1'] < hi)
        t = {n: round(float(np.median(hot[n][k])), 1) for n in names}
        ratio = hot['b25'][k] / np.maximum(hot['a6'][k], 1)
        t.update(sites=int(k.sum()), b25_over_a6=[round(float(np.percentile(ratio, q)), 2) for q in (10, 50, 90)])
        res['hot sites']['%g to %g DN in pass 1' % (lo, hi)] = t
        print('hot sites, %g to %g DN in pass 1:' % (lo, hi), t)
    json.dump(res, open(out, 'w', newline='\n'), indent=1)


def draw(npz, out, *which):
    """One raw four-shot group of each capture, 320 px, no demosaic, no fold, no sharpening: pass 1, 6 s, 25 s. One scale by the window's light."""
    D = np.load(npz)
    B = json.loads(str(D['places']))
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    cap = []
    for j in map(int, which):
        b = B[j]
        F = {n: [D['%s_%d_%d' % (n, j, i)] for i in range(4)] for n in CAP}
        wide = {n: cv2.blur(sum(v) / 4, (2, 2)) for n, v in F.items()}
        row, at = [], []
        for n in CAP:
            dx, dy, fit = offset(wide['p1'], wide[n])
            ex, ey = 2 * round(dx / 2), 2 * round(dy / 2)
            v = np.stack([s.group(cut(F[n], ex, ey), b['x'], b['y'], c) for c in (0, 1, 2)], -1)
            v = v / np.median(v, (0, 1)) * .10                                                         # each colour's middle on one grey
            v = np.clip(v, 0, 1)
            row += [np.where(v <= .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055), np.ones((s.WIN, 6, 3))]
            at.append('%s (%d, %d)' % (n, b['x'] + ex, b['y'] + ey))
        f = 'raw-group_p1-6s-25s_plane%d_x%d_y%d_%d.png' % (b['k'] + 1, b['x'], b['y'], s.WIN)
        cv2.imwrite(str(out / f), (np.concatenate(row[:-1], 1) * 255 + .5).astype(np.uint8)[..., ::-1])
        cap.append('%s: one raw four-shot group each of pass 1 (6 s), arm A (6 s), arm B (25 s); no demosaic, fold or sharpening; sensor origins %s; %d px a panel, '
                   'not resampled; every colour scaled to one middle value.' % (f, ', '.join(at), s.WIN))
    with open(out / 'captions.txt', 'a', encoding='utf-8', newline='\n') as h:
        h.write('\n'.join(cap) + '\n')


if __name__ == '__main__':
    {'read': read, 'say': say, 'draw': draw}[sys.argv[1]](*sys.argv[2:])
