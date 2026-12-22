"""qf-unionnoise: does the dark body's speckle belong to the animal, to the sensor or to the program?

    python -B speckle.py pick <p1 lum.npy> <nits.json> <p1 result.depth.tif> <places.json> [planes]
    python -B speckle.py read <places.json> <out.npz>
    python -B speckle.py say  <places.json> <in.npz> <out.json> [<name>=<lum.npy of a finished master on the common grid> ...]

`pick`: dark-body places of 256 px, off centre, flat, whose depth in pass 1 lies near one of a few planes.
`read`: the raw frames of planes k-1, k, k+1 in every pass. One four-shot group is put together with no demosaic: every pixel has two
        green samples of its own, their mean is taken. Windows are cut at ONE sensor place for all planes and passes.
`say`:  the cross-covariance of two groups at every offset. Two groups share no photon, so what is left is a pattern.
        On the sensor: offset zero. On the animal: the offset the alignment map predicts. Fine part: less the blur of 2 px.
        Controls: white dots planted per sensor site into the frames, and a band-limited pattern planted on the animal."""
import json
import pathlib
import re
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

sys.dont_write_bytecode = True
ROOT = pathlib.Path(r'C:\strehl-scratch\impl\qf-unionnoise')
TOOL = r'C:\strehl-scratch\impl\qf-hotsites\bin\strehl-raw-archive.exe'
CAPS = pathlib.Path(r'C:\strehl-scratch\impl\rig\caps\javanica')
PASS = {'p1': 'stack-1797937805213-651', 'p2': 'stack-1797942814101-651', 'p3': 'stack-1797948399444-651'}
W, H, X0, Y0, BLACK = 9504, 6336, 32, 20, 512
SEQ = [(0, 0), (1, 0), (1, -1), (0, -1)]          # (sy, sx): member m's site q sees member 0's site q + s (hot-site lane)
SIZE, PAD = 256, 32
WIN = SIZE + 2 * PAD
LAG = 14


def decode(folder, name):
    import rawpy
    (ROOT / 'tmp').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / 'tmp') as t:
        subprocess.run([TOOL, 'restore', str(folder / (name + '.straw')), '--output-dir', t], check=True, capture_output=True)
        with rawpy.imread(str(pathlib.Path(t) / name)) as r:
            v = r.raw_image_visible.copy()
            assert (r.raw_pattern == np.array([[0, 1], [3, 2]])).all()
    return v[Y0:Y0 + H, X0:X0 + W].astype(np.float32) - BLACK


def base_groups(folder):
    out = []
    for line in open(folder / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e['event'] == 'capture_buffered':
            f = sorted(e['data']['response']['files'], key=lambda f: f['member_index'])
            if (f[0].get('tier') or e['data'].get('tier') or 'base') == 'base':
                out.append([v['name'] for v in f])
    return out


def placements(path):
    f = lambda h: struct.unpack('>d', bytes.fromhex(h))[0]                                   # noqa: E731
    out = {}
    for s in open(path, encoding='utf-8'):
        m = re.match(r'(\d+) placed (\w{16}) (\w{16}) (\w{16}) (\w{16})', s)
        if m:
            out[int(m[1])] = tuple(f(m[i]) for i in range(2, 6))
    return out


def to_sensor(P, x, y):
    ar, ai, bx, by = P
    x, y = x - (W / 2 - .5), y - (H / 2 - .5)
    return ar * x - ai * y + 2 * bx + W / 2 - .5, ai * x + ar * y + 2 * by + H / 2 - .5


def pick(lum, nits, depth, out, planes=4):
    import noise
    import tifffile
    y = np.load(lum)
    n = json.load(open(nits))
    z = tifffile.TiffFile(depth).pages[0].asarray().astype(np.float32)
    print('depth map', z.shape, float(z.min()), float(z.max()))
    z = cv2.resize(z, (W, H), interpolation=cv2.INTER_NEAREST)
    fine = np.abs(noise.blur(y, 0) - noise.blur(y, 2))
    c = []
    for y0 in range(512, H - 512 - SIZE, 128):
        for x0 in range(512, W - 512 - SIZE, 128):
            s = np.s_[y0:y0 + SIZE, x0:x0 + SIZE]
            m = float(np.median(y[s]))
            v = float(np.interp(np.log(max(m, 1e-9)), n['log_light'], n['nits']))
            r = float(np.hypot(x0 + SIZE / 2 - W / 2, y0 + SIZE / 2 - H / 2))
            if not .5 <= v <= 6 or r < 1800:
                continue
            q = np.percentile(z[s], (15, 50, 85))
            # Glints in every place; the middle of |fine| does not see them.
            c.append((float(np.median(fine[s])) / m, x0, y0, v, r, float(q[1]), float(q[2] - q[0])))
    c = [k for k in c if k[6] <= 6 and 3 <= k[5] <= 103]
    if not c:
        raise SystemExit('no place')
    c.sort()
    c = c[:len(c) // 2]
    best = []
    left = list(c)
    for _ in range(int(planes)):                                                             # the planes that hold most places
        k = max(range(3, 104), key=lambda k: sum(abs(q[5] - k) <= 1 for q in left))
        got, use = [], [q for q in left if abs(q[5] - k) <= 1]
        for q in use:
            if all(abs(q[1] - g[1]) >= SIZE or abs(q[2] - g[2]) >= SIZE for g in got):
                got.append(q)
        best += [dict(plane=k, x0=q[1], y0=q[2], nits=round(q[3], 2), r=round(q[4]), depth=round(q[5], 1), spread=round(q[6], 1), flat=round(q[0], 4))
                 for q in got[:12]]
        left = [q for q in left if abs(q[5] - k) > 6]
    json.dump(best, open(out, 'w', newline='\n'), indent=0)
    for b in best:
        print(b)


def window(b, maps):
    """The one sensor window of a place: about the middle of where the planes of all passes see it."""
    k = b['plane']
    q = np.array([to_sensor(maps[p][i], b['x0'] + SIZE / 2 - .5, b['y0'] + SIZE / 2 - .5) for p in maps for i in (k - 1, k, k + 1)])
    c = q.mean(0)
    return int(round(c[0] - WIN / 2)), int(round(c[1] - WIN / 2))


def read(places, out):
    B = json.load(open(places))
    maps = {p: placements(ROOT / 'maps' / (p + '.warpmap.txt')) for p in PASS}
    keep = {}
    for p, d in PASS.items():
        G = base_groups(CAPS / d)
        assert len(G) == 107, (p, len(G))
        for k in sorted({b['plane'] + i for b in B for i in (-1, 0, 1)}):
            with ThreadPoolExecutor(2) as ex:
                for m, a in enumerate(ex.map(lambda n: decode(CAPS / d, n), G[k])):
                    for i, b in enumerate(B):
                        if abs(b['plane'] - k) <= 1:
                            x, y = window(b, maps)
                            # Two sites more on every side: the members look up to one site off.
                            keep['%s_%d_%d_%d' % (p, i, k, m)] = a[y - 2:y + WIN + 2, x - 2:x + WIN + 2].copy()
            print(p, k, flush=True)
    np.savez(out, **keep)


def colour(x, y):
    """0 red, 1 green, 2 blue at the active area's sites (RGGB: 0 1 / 3 2)."""
    return np.where((x + y) & 1, 1, np.where(y & 1, 2, 0))


def group(frames, x, y, c=1):
    """The mean of one colour's own samples at every pixel of member 0's grid."""
    yy, xx = np.mgrid[y - 2:y + WIN + 2, x - 2:x + WIN + 2]
    C = colour(xx, yy) == c
    s, n = np.zeros((WIN, WIN)), np.zeros((WIN, WIN))
    for (sy, sx), f in zip(SEQ, frames):
        v = np.s_[2 - sy:2 - sy + WIN, 2 - sx:2 - sx + WIN]                                     # site q = p - s
        s += np.where(C[v], f[v], 0)
        n += C[v]
    assert (n == (2 if c == 1 else 1)).all()
    return s / n


def fine(v, s=2.):
    return v - cv2.GaussianBlur(v, (0, 0), s, borderType=cv2.BORDER_REFLECT)


def ready(v, clip):
    """Fine part over the window's light, in per cent, held within `clip` robust sigmas."""
    m = np.median(v)
    f = fine(v) / m * 100
    if clip:
        s = 1.4826 * np.median(np.abs(f - np.median(f)))
        f = np.clip(f, -clip * s, clip * s)
    f = f[8:-8, 8:-8]
    return f - f.mean()


def cross(a, b):
    """Covariance of a(x) and b(x + d) for d on a grid of whole px within LAG, no wrap."""
    n = 2 * a.shape[0]
    F = np.fft.ifft2(np.conj(np.fft.fft2(a, (n, n))) * np.fft.fft2(b, (n, n))).real
    F = np.roll(F, (LAG, LAG), (0, 1))[:2 * LAG + 1, :2 * LAG + 1]
    d = np.abs(np.arange(-LAG, LAG + 1))
    return F / np.outer(a.shape[0] - d, a.shape[1] - d)


def at(S, dx, dy):
    """The surface at a fractional offset (cubic)."""
    return float(cv2.remap(S.astype(np.float32), np.float32([[dx + LAG]]), np.float32([[dy + LAG]]), cv2.INTER_CUBIC)[0, 0])


def root(v):
    return round(float(np.sign(v) * abs(v) ** .5), 2)


def say(places, npz, out, *masters):
    B = json.load(open(places))
    D = np.load(npz)
    maps = {p: placements(ROOT / 'maps' / (p + '.warpmap.txt')) for p in PASS}
    M = {s.split('=')[0]: np.load(s.split('=', 1)[1], mmap_mode='r') for s in masters}
    rng = np.random.default_rng(5)
    res = {}
    for arm in ('real', 'dots on the sensor', 'pattern on the animal'):
        for clip in (3, 0):
            acc = {}
            for i, b in enumerate(B):
                k = b['plane']
                x, y = window(b, maps)
                g, pos = {}, {}
                site = 4 * rng.standard_normal((WIN + 4, WIN + 4)) / 100
                soft = cv2.GaussianBlur(rng.standard_normal((WIN + 80, WIN + 80)), (0, 0), .8)
                soft *= .04 / soft.std()
                for p in PASS:
                    for j in (k - 1, k, k + 1):
                        f = [D['%s_%d_%d_%d' % (p, i, j, m)].astype(np.float64) for m in range(4)]
                        pos[p, j] = to_sensor(maps[p][j], b['x0'] + SIZE / 2 - .5, b['y0'] + SIZE / 2 - .5)
                        if arm == 'dots on the sensor':
                            f = [v + site * np.median(v) for v in f]
                        v = group(f, x, y)
                        if arm == 'pattern on the animal':
                            dx, dy = pos[p, j][0] - x - WIN / 2, pos[p, j][1] - y - WIN / 2
                            v = v + np.median(v) * cv2.warpAffine(soft, np.float64([[1, 0, dx - 40], [0, 1, dy - 40]]), (WIN, WIN), flags=cv2.INTER_LANCZOS4)
                        g[p, j] = ready(v, clip)
                def put(name, p, q):
                    S = cross(g[p], g[q])
                    d = pos[q][0] - pos[p][0], pos[q][1] - pos[p][1]
                    if np.hypot(*d) < 2.5 or max(map(abs, d)) > LAG - 3:
                        return acc.setdefault(name + ', left out', []).append(1)
                    yy, xx = np.mgrid[-LAG:LAG + 1, -LAG:LAG + 1]
                    far = (np.hypot(xx, yy) > 3.5) & (np.hypot(xx - d[0], yy - d[1]) > 4.5)
                    near = max(at(S, d[0] + u, d[1] + v) for u in np.arange(-1, 1.01, .25) for v in np.arange(-1, 1.01, .25))
                    acc.setdefault(name, []).append((at(S, *d), S[LAG, LAG], float(np.median(S[far])), float(S[far].std()), near, np.hypot(*d),
                                                     (g[p] ** 2).mean()))
                for p in PASS:
                    put('two planes apart, one pass', (p, k - 1), (p, k + 1))
                    put('neighbouring planes, one pass', (p, k), (p, k + 1))
                for p, q in (('p1', 'p2'), ('p1', 'p3'), ('p2', 'p3')):
                    put('same plane, two passes', (p, k), (q, k))
                if arm == 'real':
                    s = np.s_[b['y0'] - 24:b['y0'] + SIZE + 24, b['x0'] - 24:b['x0'] + SIZE + 24]
                    R = {n: ready(np.asarray(v[s], np.float64), clip) for n, v in M.items()}
                    for u, v in (('p1', 'p2'), ('p1f', 'p2f')):
                        if u in R and v in R:
                            t = cross(R[u], R[v])
                            acc.setdefault('finished master ' + u + ' and ' + v, []).append((t[LAG - 1:LAG + 2, LAG - 1:LAG + 2].max(), 0, 0, 0, 0, 0, (R[u] ** 2).mean()))
            print('\n%s, %s' % (arm, 'held within 3 sigma' if clip else 'as it is'))
            print('%-34s %7s %7s %8s %8s %8s %8s %8s %7s' % ('per cent of the light', 'places', 'offset', 'animal', 'best', 'sensor', 'nothing', 'scatter', 'group'))
            for n, v in acc.items():
                if n.endswith('left out'):
                    print('%-34s %7d' % (n, len(v)))
                    continue
                v = np.array(v)
                m = v.mean(0)
                e = v[:, 1].std() / max(len(v) - 1, 1) ** .5
                rec = dict(places=len(v), offset=round(float(np.median(v[:, 5])), 1), animal=root(m[0]), best=root(m[4]), sensor=root(m[1]),
                           nothing=root(m[2]), sensor_var=round(float(m[1]), 3), sensor_var_error=round(float(e), 3), scatter=root(m[3]), group=root(m[6]))
                res.setdefault(arm, {}).setdefault('held' if clip else 'as it is', {})[n] = rec
                print('%-34s %7d %7.1f %8.2f %8.2f %8.2f %8.2f %8.2f %7.2f   sensor variance %.3f +- %.3f' % (
                    n, len(v), rec['offset'], rec['animal'], rec['best'], rec['sensor'], rec['nothing'], rec['scatter'], rec['group'], m[1], e))
    lev = [float(np.median(group([D['p1_%d_%d_%d' % (i, b['plane'], m)] for m in range(4)], *window(b, maps)))) for i, b in enumerate(B)]
    res['green level, DN'] = [round(v, 1) for v in lev]
    print('\ngreen level of the places, DN: lowest %.0f, median %.0f, highest %.0f' % (min(lev), np.median(lev), max(lev)))
    json.dump(res, open(out, 'w', newline='\n'), indent=1)


if __name__ == '__main__':
    {'pick': pick, 'read': read, 'say': say}[sys.argv[1]](*sys.argv[2:])
