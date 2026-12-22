"""qf-unionnoise: the exposure test, ten planes at 6 s and the same ten at 25 s, as one picture pair.

    python -I -B arms.py stack                         both arms, the engine's own alignment, one set of settings
    python -B arms.py place <p1 depth.tif>             one place on the dark middle of the pronotum in all pictures -> tables/arms-places.json
    python -B arms.py level                            b25s: the 25 s master brought to the 6 s arm's light, as a master
    python -B arms.py draw                             the pair -> view/arms/
    python -B arms.py split <p1 depth.tif>             noise and detail of the two finished pictures and masters -> tables/arms-split.json
    python -B arms.py one <p1 depth.tif>               one plane alone, as the program builds it: tables/arms-one.json, view/one/

Runs inside one hold of the lock (steps.py). The alignment map of each arm is made by the run itself and kept in runs/<arm>/.
`place` starts from pass 1's picture: 400 px, dark, flat, near the middle of the pronotum, in focus in planes 68 to 77. Pass 1's and the
arm's maps carry it over (same focus positions), and the finest whole-pixel offset between the arms is read from the two pictures."""
import json
import pathlib
import shutil
import sys
import time

import cv2
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import render as r

ROOT = pathlib.Path('C:/strehl-scratch/impl/qf-unionnoise')
CAPS = 'C:/strehl-scratch/impl/rig/caps/javanica/'
ARM = {'a6': CAPS + 'stack-1797966867078-651', 'b25': CAPS + 'stack-1797968031987-651'}
FIRST = 68
C = 400


def alone(tag, cap, wmap, k):
    """One plane of a capture through the engine, restoration off: runs/<tag>/master.tiff."""
    work, out = r.WORK / tag, r.RUNS / tag
    for d in (work, out):
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
    (work / 'cache').mkdir()
    shutil.copyfile(wmap, work / 'warpmap.txt')
    env = r.base_env(work, work / 'cache')
    env.update(STREHL_WARPMAP=str(work / 'warpmap.txt'), STREHL_COVER='0', STREHL_OPTICAL_RESTORE='off', STREHL_FRAME_PARITY='%d-%d' % (k, k))
    before = r.listing(cap)
    rc, stopped, low, peak = r.run_watched([r.EXE, 'stack', cap, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'), '--linear-master', str(out / 'master.tiff')], env, out / 'render.log')
    (out / 'result.tiff').unlink(missing_ok=True)
    shutil.rmtree(work, ignore_errors=True)
    print(tag, 'exit', rc, stopped, 'input unchanged', before == r.listing(cap), flush=True)
    if rc or stopped:
        raise SystemExit(1)


def one(depth):
    """Plane 9: arm A's group passes, arm B's slipped and is rebuilt. Plane 7: both pass. Pass 1's same plane is the witness for detail.
    detail kept: covariance of the witness with B over that with A, light finer than about 2 px, green. colour: how far B's red and blue lie from its green, against A."""
    import noise
    import speckle as s
    import tifffile
    P = json.load(open(ROOT / 'tables' / 'arms-places.json'))
    w = P['dark-mid-2']
    ox, oy = w['b25']['x0'] - w['a6']['x0'], w['b25']['y0'] - w['a6']['y0']
    X0, Y0, NX, NY = 2560, 1888, 3584, 2304
    pm, am = ROOT / 'maps' / 'p1.warpmap.txt', ROOT / 'runs' / 'a6' / 'warpmap.txt'
    P1, A = s.placements(pm), s.placements(am)
    z = cv2.resize(tifffile.TiffFile(depth).pages[0].asarray().astype(np.float32), (s.W, s.H), interpolation=cv2.INTER_NEAREST)
    out = ROOT / 'view' / 'one'
    out.mkdir(parents=True, exist_ok=True)
    res, cap = {}, []
    for plane in (9, 7):
        k = plane - 1
        for t, c, m, i in (('one-a%d' % plane, ARM['a6'], am, k), ('one-b%d' % plane, ARM['b25'], ROOT / 'runs' / 'b25' / 'warpmap.txt', k),
                           ('one-p%d' % plane, CAPS + s.PASS['p1'], pm, FIRST + k)):
            alone(t, c, m, i)
        R = {t: tifffile.memmap(ROOT / 'runs' / ('one-%s%d' % (t, plane)) / 'master.tiff', mode='r') for t in 'abp'}
        q = np.float32([[0, 0], [NX, 0], [0, NY]])
        mx, my = w['a6']['moved']
        M = cv2.getAffineTransform(q, np.float32([back(P1[FIRST + k], *s.to_sensor(A[k], X0 + u - mx, Y0 + v - my)) for u, v in q]))
        a = np.array(R['a'][Y0:Y0 + NY, X0:X0 + NX, :3], np.float32)
        b = np.array(R['b'][Y0 + oy:Y0 + oy + NY, X0 + ox:X0 + ox + NX, :3], np.float32)
        p = cv2.warpAffine(np.array(R['p'][..., 1], np.float32), M, (NX, NY), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP)
        near = np.abs(noise.med(cv2.warpAffine(z, M, (NX, NY), flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP)) - FIRST - k) <= 1
        ma = np.stack([noise.med(a[..., c]) for c in range(3)], -1)
        g = [float(np.median(ma[..., c][near] / np.maximum(noise.med(b[..., c])[near], 1e-9))) for c in range(3)]
        b *= np.float32(g)
        p *= float(np.median(ma[..., 1][near] / np.maximum(noise.med(p)[near], 1e-9)))
        # The most B can hold without clipping is about a quarter of what A can: blocks with bright points are left out.
        top = noise.blocks(b[..., 1]).max(2) < .15
        ok = near & top & (ma[..., 1] > 0)
        ok[:4] = ok[-4:] = False
        ok[:, :4] = ok[:, -4:] = False
        reg = [noise.register(a[..., c], b[..., c]) for c in range(3)]
        tile = np.array([[ok[y * 4:y * 4 + 4, x * 4:x * 4 + 4].sum() >= 8 for x in range(NX // 128)] for y in range(NY // 128)])
        H = lambda v: v - noise.blur(v, 2)                                                        # noqa: E731

        def held(v):
            h = H(v)
            t = 3 * np.kron(noise.rsd(h), np.ones((noise.N, noise.N), np.float32))
            return np.clip(h, -t, t)
        pp = noise.register(a[..., 1], p)[0]
        A1, B1, Q = held(a[..., 1]), held(reg[1][0]), held(pp)
        c = {n: noise.cov(u, v)[ok] / ma[..., 1][ok] ** 2 for n, u, v in (('pa', Q, A1), ('pb', Q, B1), ('aa', A1, A1), ('bb', B1, B1), ('ab', A1, B1))}
        rng = np.random.default_rng(0)
        boot = [(lambda j: c['pb'][j].sum() / c['pa'][j].sum())(rng.integers(0, ok.sum(), ok.sum())) for _ in range(300)]
        off = lambda u, v: [round(float(np.median((reg[u][i] - reg[v][i])[tile])), 3) for i in (1, 2)]                 # noqa: E731
        res['plane %d' % plane] = rec = {'blocks': int(ok.sum()), 'tiles': int(tile.sum()), 'detail of B over A': round(float(c['pb'].sum() / c['pa'].sum()), 3), 'error': round(float(np.std(boot)), 3),
                                         'repeats, % of the light': s.root(1e4 * c['ab'].mean()), 'A, all': s.root(1e4 * c['aa'].mean()), 'B, all': s.root(1e4 * c['bb'].mean()),
                                         'red of B off its green, against A, px': off(0, 1), 'blue': off(2, 1)}
        print('plane', plane, rec, flush=True)
        # The place with the most colour contrast at edges in A, unclipped, in focus.
        chroma = np.abs(noise.blur(a[..., 0] / np.maximum(noise.blur(a[..., 0], 40), 1e-6) - a[..., 1] / np.maximum(noise.blur(a[..., 1], 40), 1e-6), 1))
        e = cv2.boxFilter(np.where(np.kron(ok, np.ones((noise.N, noise.N))) > 0, np.minimum(noise.med(chroma).repeat(noise.N, 0).repeat(noise.N, 1), 1), 0), -1, (300, 300), borderType=cv2.BORDER_CONSTANT)
        y, x = np.unravel_index(np.argmax(e[200:-200, 200:-200]), (NY - 400, NX - 400))
        W3 = float(np.median(a[y:y + C, x:x + C, 1]))
        row = []
        for v in (a, b):
            v = np.clip(v[y:y + C, x:x + C] / W3 * .12, 0, 1)
            row += [np.where(v <= .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055), np.ones((C, 6, 3), np.float32)]
        f = 'plane%d_6s-25s_x%d_y%d_%d.png' % (plane, X0 + x, Y0 + y, C)
        cv2.imwrite(str(out / f), (np.concatenate(row[:-1], 1) * 255 + .5).astype(np.uint8)[..., ::-1])
        cap.append('%s: plane %d alone as the program builds it, no fold, restoration off; left 6 s (group passes), right 25 s (group %s); origins A (%d, %d), B (%d, %d); 400 px a panel, '
                   'not resampled; one linear scale, sRGB coded.' % (f, plane, 'slipped, rebuilt' if plane == 9 else 'passes', X0 + x, Y0 + y, X0 + x + ox, Y0 + y + oy))
    (out / 'captions.txt').write_text('\n'.join(cap) + '\n', encoding='utf-8', newline='\n')
    json.dump(res, open(ROOT / 'tables' / 'arms-one.json', 'w', newline='\n'), indent=1)


def stack():
    for tag, cap in ARM.items():
        if r.free_gb() < 27:
            raise SystemExit('memory')
        work, out = r.WORK / tag, r.RUNS / tag
        for d in (work, out):
            shutil.rmtree(d, ignore_errors=True)
            d.mkdir(parents=True)
        (work / 'cache').mkdir()
        r.LOCAL.mkdir(parents=True, exist_ok=True)
        env = r.base_env(work, work / 'cache')
        env.update(STREHL_COVER='0', STREHL_HALVES_DUMP=str(out / 'halves'))
        before, master = r.listing(cap), out / 'master.tiff'
        cmd = [r.EXE, 'stack', cap, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'), '--linear-master', str(master)]
        rc, stopped, low, peak = r.run_watched(cmd, env, out / 'render.log')
        same = before == r.listing(cap)
        for m in (work / 'cache').rglob('*.warpmap.txt'):                   # the map this run solved
            shutil.copyfile(m, out / 'warpmap.txt')
        print(tag, 'exit', rc, stopped, 'input unchanged', same, 'lowest %.1f GB peak %.1f GB' % (low, peak), time.strftime('%H:%M:%S'), flush=True)
        (out / 'run.json').write_text(json.dumps(dict(tag=tag, capture=cap, exe=r.EXE, exe_sha256=r.sha(r.EXE), exit=rc, input_unchanged=same,
                                                     master_sha256=r.sha(master) if master.exists() else None)), encoding='utf-8')
        (out / 'result.tiff').unlink(missing_ok=True)
        shutil.rmtree(work / 'cache', ignore_errors=True)
        if rc or stopped or not same:
            raise SystemExit(1)


def back(P, sx, sy):
    """Picture pixel at which a plane shows a sensor pixel (speckle.to_sensor the other way)."""
    import speckle as s
    ar, ai, bx, by = P
    u, v = sx - (2 * bx + s.W / 2 - .5), sy - (2 * by + s.H / 2 - .5)
    d = ar * ar + ai * ai
    return (ar * u + ai * v) / d + s.W / 2 - .5, (-ai * u + ar * v) / d + s.H / 2 - .5


def place(depth):
    import noise
    import speckle as s
    import tifffile
    y = np.load(ROOT / 'lum' / 'p1-hdr.npy', mmap_mode='r')
    z = cv2.resize(tifffile.TiffFile(depth).pages[0].asarray().astype(np.float32), (s.W, s.H), interpolation=cv2.INTER_NEAREST)
    best = []
    for y0 in range(2000, 3500, 50):
        for x0 in range(3000, 5900, 50):
            w = np.s_[y0:y0 + C, x0:x0 + C]
            v = np.asarray(y[w])
            m, q = float(np.median(v)), np.percentile(z[w], (15, 50, 85))
            if q[0] >= FIRST and q[2] <= FIRST + 9 and m < 4:
                best.append((float(np.median(np.abs(v - noise.blur(v, 1)))) / m, x0, y0, m, *q))
    if not best:
        raise SystemExit('no place in focus')
    best.sort()
    two = [best[0]] + [b for b in best if max(abs(b[1] - best[0][1]), abs(b[2] - best[0][2])) >= C][:1]
    P1 = s.placements(ROOT / 'maps' / 'p1.warpmap.txt')
    M = {t: s.placements(ROOT / 'runs' / t / 'warpmap.txt') for t in ARM}
    L = {t: np.load(ROOT / 'lum' / (t + '-hdr.npy'), mmap_mode='r') for t in ARM}
    res = {}
    for n, b in zip(('dark-mid', 'dark-mid-2'), two):
        k = int(round(b[5])) - FIRST
        c = s.to_sensor(P1[FIRST + k], b[1] + C / 2 - .5, b[2] + C / 2 - .5)
        at = {}
        ref = np.asarray(y[b[2] - 40:b[2] + C + 40, b[1] - 40:b[1] + C + 40])
        for t in ARM:
            x, yy = back(M[t][k], *c)
            x, yy = int(round(x - C / 2 + .5)), int(round(yy - C / 2 + .5))
            # Within 60 px: where pass 1's picture of the place fits best.
            big = np.asarray(L[t][yy - 60:yy + C + 60, x - 60:x + C + 60])
            g = lambda v: (noise.blur(np.sqrt(np.maximum(v, 0)), 1.5) - noise.blur(np.sqrt(np.maximum(v, 0)), 8)).astype(np.float32)
            S = cv2.matchTemplate(g(big), g(ref)[40:-40, 40:-40], cv2.TM_CCOEFF_NORMED)
            _, top, _, (dx, dy) = cv2.minMaxLoc(S)
            at[t] = dict(x0=x - 60 + dx, y0=yy - 60 + dy, moved=[dx - 60, dy - 60], fit=round(float(top), 3))
        res[n] = dict(p1=dict(x0=b[1], y0=b[2]), nits=round(b[3], 2), depth=[float(q) for q in b[4:]], **at)
        print(n, res[n])
    json.dump(res, open(ROOT / 'tables' / 'arms-places.json', 'w', newline='\n'), indent=1)


def level():
    """The 25 s arm's pixels times one gain, in a copy of the 6 s arm's master: the same recipe, black ground and tone anchor then hold for both."""
    import noise
    import tifffile
    g = noise.gain(np.load(ROOT / 'lum' / 'a6.npy'), np.load(ROOT / 'lum' / 'b25.npy'))
    d = ROOT / 'runs' / 'b25s'
    d.mkdir(exist_ok=True)
    shutil.copyfile(ROOT / 'runs' / 'a6' / 'master.tiff', d / 'master.tiff')
    a, b = tifffile.memmap(d / 'master.tiff', mode='r+'), tifffile.memmap(ROOT / 'runs' / 'b25' / 'master.tiff', mode='r')
    for i in range(0, a.shape[0], 512):
        a[i:i + 512] = np.asarray(b[i:i + 512]) * g
    a.flush()
    print('gain', g)


def split(depth):
    """Dark pronotum only. Both arms on one pixel grid (whole px, then tiles by phase ramp). Light finer than about 2 px, over the light,
    held within 3 robust sigmas a block. repeats: covariance of the two arms. differs: an arm's own variance less that. detail kept: how strongly pass 1's
    detail shows in B over how strongly it shows in A (its noise is in neither), by the focus plane that is sharp there."""
    import noise
    import speckle as s
    import tifffile
    P = json.load(open(ROOT / 'tables' / 'arms-places.json'))
    w = P['dark-mid']
    ox, oy = w['b25']['x0'] - w['a6']['x0'], w['b25']['y0'] - w['a6']['y0']
    X0, Y0, NX, NY = 2816, 1888, 3328, 1920
    P1, A = s.placements(ROOT / 'maps' / 'p1.warpmap.txt'), s.placements(ROOT / 'runs' / 'a6' / 'warpmap.txt')
    k = 5
    mx, my = w['a6']['moved']
    q = np.float32([[0, 0], [NX, 0], [0, NY]])
    to = np.float32([back(P1[FIRST + k], *s.to_sensor(A[k], X0 + u - mx, Y0 + v - my)) for u, v in q])
    M = cv2.getAffineTransform(q, to)
    z = cv2.resize(tifffile.TiffFile(depth).pages[0].asarray().astype(np.float32), (s.W, s.H), interpolation=cv2.INTER_NEAREST)
    Z = cv2.warpAffine(z, M, (NX, NY), flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP)
    res = {}
    nits = None
    for kind, end in (('finished', '-hdr'), ('master', '')):
        L = {t: np.load(ROOT / 'lum' / (t + end + '.npy'), mmap_mode='r') for t in ('p1', 'a6', 'b25s')}
        a = np.array(L['a6'][Y0:Y0 + NY, X0:X0 + NX], np.float32)
        b = np.array(L['b25s'][Y0 + oy:Y0 + oy + NY, X0 + ox:X0 + ox + NX], np.float32)
        p = cv2.warpAffine(np.array(L['p1'], np.float32), M, (NX, NY), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP)
        gb = float(np.median(noise.med(a) / np.maximum(noise.med(b), 1e-9)))
        b, bx, by = noise.register(a, b * gb)
        p, px, py = noise.register(a, p * float(np.median(noise.med(a) / np.maximum(noise.med(p), 1e-9))))
        m = noise.med(a)
        if nits is None:
            nits = m
        zz = noise.med(Z)
        ok = np.zeros_like(m, bool)
        ok[4:-4, 4:-4] = True
        ok &= (nits >= .3) & (nits < 5) & (zz >= 67.5) & (zz < 77.5)
        r = res[kind] = {'25 s brought to 6 s by': round(gb, 4), 'left between the arms, px, median': round(float(np.median(np.hypot(bx, by))), 2)}
        H = {}
        for t, v in (('a', a), ('b', b), ('p', p)):
            h = v - noise.blur(v, 2)
            q3 = 3 * np.kron(noise.rsd(h), np.ones((noise.N, noise.N), np.float32))
            H[t] = np.clip(h[:q3.shape[0], :q3.shape[1]], -q3, q3)
        c = {u + v: noise.cov(H[u], H[v]) / np.maximum(m, 1e-9) ** 2 for u, v in ('aa', 'bb', 'ab', 'pa', 'pb')}
        fine = lambda v: noise.rsd(v - noise.blur(v, 1)) / np.maximum(m, 1e-9)                    # noqa: E731
        fa, fb, fp = fine(a), fine(b), fine(p)
        flat = fp <= np.percentile(fp[ok], 25)
        root = lambda v: round(float(100 * np.sign(v) * abs(v) ** .5), 2)                              # noqa: E731
        for name, g in (('all', ok), ('flattest quarter', ok & flat), ('planes 6 and 7', ok & (zz >= 72.5) & (zz < 74.5)),
                        ('planes 6 and 7, flattest quarter', ok & flat & (zz >= 72.5) & (zz < 74.5)), ('0.3 to 1 nits', ok & (nits < 1)), ('1 to 3 nits', ok & (nits >= 1) & (nits < 3))):
            n = int(g.sum())
            if n < 20:
                continue
            u = {q: float(v[g].mean()) for q, v in c.items()}
            r[name] = {'blocks': n, 'A, all of it': root(u['aa']), 'B, all of it': root(u['bb']), 'repeats': root(u['ab']), 'A differs': root(u['aa'] - u['ab']), 'B differs': root(u['bb'] - u['ab']),
                       'finish lane measure, 10th percentile, A B': [round(100 * float(np.percentile(f[g], 10)), 2) for f in (fa, fb)],
                       'finish lane measure, median, A B': [round(100 * float(np.median(f[g])), 2) for f in (fa, fb)]}
            print(kind, '|', name, '|', r[name])
        for k in range(10):
            g = ok & (np.abs(zz - 68 - k) <= .5)
            if g.sum() >= 20:
                t = c['pb'][g].sum() / c['pa'][g].sum()
                boot = [(lambda j: c['pb'][g][j].sum() / c['pa'][g][j].sum())(np.random.default_rng(i).integers(0, g.sum(), g.sum())) for i in range(200)]
                r['plane %d' % (k + 1)] = {'blocks': int(g.sum()), 'detail of B over A': round(float(t), 3), 'error': round(float(np.std(boot)), 3)}
                print(kind, '| plane', k + 1, '|', r['plane %d' % (k + 1)])
    json.dump(res, open(ROOT / 'tables' / 'arms-split.json', 'w', newline='\n'), indent=1)


def draw():
    import imagecodecs
    import crops
    out = ROOT / 'view' / 'arms'
    out.mkdir(parents=True, exist_ok=True)
    P = json.load(open(ROOT / 'tables' / 'arms-places.json'))
    m1, m2, c1, c2, c3 = 2610 / 16384, 2523 / 4096 * 128, 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
    p = (np.arange(1024) / 1023.) ** (1 / m2)
    lut = (10000 * (np.maximum(p - c1, 0) / (c2 - c3 * p)) ** (1 / m1)).astype(np.float32)
    A = {t: imagecodecs.avif_decode((ROOT / 'runs' / {'b25': 'b25s'}.get(t, t) / 'hdr.avif').read_bytes()) for t in ('p1', *ARM)}
    cap = []
    for n, w in P.items():
        for tags, name in ((('a6', 'b25'), 'left 6 s, right 25 s'), (('p1', 'a6', 'b25'), "pass 1's 107 planes at 6 s, ten planes at 6 s, ten planes at 25 s")):
            for ev in (0, 2):
                row = []
                for t in tags:
                    v = lut[A[t][w[t]['y0']:w[t]['y0'] + C, w[t]['x0']:w[t]['x0'] + C]] @ crops.M709.T / 203
                    v = np.clip(v * 2 ** ev, 0, 1)
                    row += [np.where(v <= .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055), np.ones((C, 6, 3), np.float32)]
                f = '%s_%s_x%d_y%d_%d%s.png' % (n, '-'.join(tags), w['a6']['x0'], w['a6']['y0'], C, '_2ev' if ev else '')
                cv2.imwrite(str(out / f), (np.concatenate(row[:-1], 1) * 255 + .5).astype(np.uint8)[..., ::-1])
                cap.append('%s: %s; origins %s; 400 px a panel, not resampled%s.' % (
                    f, name, ', '.join('%s (%d, %d)' % (t, w[t]['x0'], w[t]['y0']) for t in tags), ', two stops up' if ev else ''))
    (out / 'captions.txt').write_text('\n'.join(cap) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    {'stack': stack, 'place': place, 'level': level, 'draw': draw, 'split': split, 'one': one}[sys.argv[1]](*sys.argv[2:])
