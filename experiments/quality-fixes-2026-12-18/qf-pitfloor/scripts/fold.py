"""The fold in a replay on kept planes, many arms at once, on the card. Imported.

The arithmetic is fw.py's of lane qf-finewinners (written there from pyramid.rs), cut down and with other places to change it. An arm is a dict; everything unset is
today's fold:
  gate 0        the ensemble gate off (no blend towards the mean of all planes)
  clamp 0       no final clamp to the planes' own range
  lift 0        no site lift
  pool 0        a level's evidence is its own energy only
  k             the smoothing of the band's energy: 'b5' (today's 5x5 binomial), 'round' (a circular kernel of the same width), 'b3', 'box9'
  p             the power at every level is multiplied by it
  roll          the evidence is taken from a place that many level-0 px to the left (placebo: edges made by the evidence must move with it)
  floor         (c, a, narrow): evidence times min(1, C / c) ^ a at levels 0 and 1 and in the relative rule, C = contrast squared of the finest band; narrow: level at
                which C is read (4 = 16 level-0 px), or a tuple of levels, the greatest of which counts
  rule          the rule of relative evidence at levels 2 to the base (exact form); 'cf' with its contrast floor of 4 to 8 %
  low           the rule's finest level, 2 unless said
  fall          where a level has no evidence of its own, the planes the next coarser level chose, in place of the mean of all: the coarser level's weight, times this
                number, is added to the level's own. Levels 0 to 'fallto' (1)
  only          {level: (map name, shift, reach)}: at those levels only the planes within `reach` of maps[name] + shift count, all alike. An oracle or its placebo, not a remedy
  near          {level: (map name, shift, reach)}: the same planes, but by their own weights
  hold          (map name, shift, reach): the last clamp's range is that of the planes within `reach` of the map only
  floorheld     1: with 'hold', only the range's lower end is held; the upper end is that of all planes
  scales        (finest, coarsest[, 'sure', or a number of level-0 px]): the engine's own STREHL_HULL=per-level (processor's fold only), tested by qf-haze.md; as the picture is built up from the coarse end, its light at each of these scales is held to the range that the planes' own light has
                there (the last clamp's rule, asked at every scale). No map, no second pass. 'sure': by the haze rule's
                own ramp, so only where some plane shows fine detail, and not on bare ground. A number: 'sure', with the range taken from that far to the left (placebo)
  foreign       (c, a, levels): evidence at levels 0 and 1 times min(1, E / (c X^2))^a; E = energy of the finest band, X = the light this plane has over the least of all planes,
                both read at `levels` (the greatest counts). (c, a, levels, 1): the haze rule's own evidence too. Fine detail in light that is not the place's own must be as strong as that light
  far           (map name, reach): the contrast floor acts only where the fine scale's winner without it lies over `reach` planes from the map
"""
import math
import os
import pathlib
import re

import numpy as np
import torch
import torch.nn.functional as TF

DEV, NB, F64 = os.environ.get('FOLD_DEV', 'cuda'), 7, torch.float64
B5 = torch.tensor([1., 4., 6., 4., 1.]) / 16
SLOTS = [[0, 6, 8, 10], [4, 1, 2, 11], [5, 7, 9, 3]]      # red, green, blue; each at (0,0), (1,0), (0,1), (1,1) of the 2 x 2
CUT = {'beF': (1024, 128, 768, 1280)}      # x, y, w, h inside the rectangle: what is read of it
OLD = pathlib.Path('C:/strehl-scratch/impl')
DUMPS = {'jav1': (OLD / 'qf-haze/dump', 1, (512, 0, 1280, 1152)), 'dfly0': (OLD / 'qf-review-haze/b/dump/dfly', 0, (2688, 256, 1408, 1408)),
         'dfly2': (OLD / 'qf-review-haze/b/dump/dfly', 2, (896, 896, 896, 896)), 'weevil0': (OLD / 'qf-review-finewinners/dump/weevil', 0, (2432, 1024, 896, 896)),
         'weevil1': (OLD / 'qf-review-finewinners/dump/weevil', 1, (2688, 384, 896, 896)), 'close0': (OLD / 'qf-review-finewinners/dump/close', 0, (896, 2048, 896, 896)),
         'beF': (pathlib.Path('G:/strehl-work/qf-review-hazerule/dump-sternocera'), 0, (1792, 640, 1792, 1408))}      # another lane's, read only
WINDOWS = {'cyA': 'cy/w0', 'cyB': 'cy/w1', 'beP': 'be/w0', 'cx0': 'cx/w0', 'cx1': 'cx/w1', 'cx2': 'cx/w2'}      # window.py's


def opened(tag):
    return Dump(tag) if tag in DUMPS else Window(pathlib.Path('G:/strehl-work/qf-pitfloor/window') / WINDOWS[tag])


def conv(v, ky, kx, st=1):
    c, r = v.shape[0], len(kx) // 2
    v = TF.pad(v[None], (r, r, r, r), mode='replicate')
    v = TF.conv2d(v, kx.to(v).view(1, 1, 1, -1).expand(c, 1, 1, -1), stride=(1, st), groups=c)
    return TF.conv2d(v, ky.to(v).view(1, 1, -1, 1).expand(c, 1, -1, 1), stride=(st, 1), groups=c)[0]


def blur5(v, st=1):
    return conv(v, B5, B5, st)


def smooth(v, k):
    if k == 'b5':
        return blur5(v)
    if k == 'b3':
        b = torch.tensor([1., 2., 1.]) / 4
        return conv(v, b, b)
    if k == 'box9':
        b = torch.ones(9) / 9
        return conv(v, b, b)
    y, x = torch.meshgrid(torch.arange(-4., 5), torch.arange(-4., 5), indexing='ij')      # round: a Gaussian of the binomial's variance, cut to a circle
    w = torch.exp(-(x * x + y * y) / 2) * (x * x + y * y <= 16.5)
    return TF.conv2d(TF.pad(v[None], (4,) * 4, mode='replicate'), (w / w.sum()).to(v)[None, None])[0]


def up(v, h, w):
    for ax, n in ((2, w), (1, h)):
        m = v.shape[ax]
        i = torch.arange(m, device=v.device)
        a, b = v.index_select(ax, (i - 1).clamp(min=0)), v.index_select(ax, (i + 1).clamp(max=m - 1))
        s = list(v.shape)
        s[ax] = 2 * m
        v = torch.stack([.125 * a + .75 * v + .125 * b, .5 * (v + b)], ax + 1).reshape(s).narrow(ax, 0, n)
    return v


def gauss(v):
    g = [v]
    for _ in range(NB):
        g.append(blur5(g[-1], 2))
    return g


def lap(g):
    return [a - up(b, *a.shape[1:]) for a, b in zip(g[:-1], g[1:])] + [g[-1]]


def site_lift(v, back=False):
    v = v.clone()
    for sl in SLOTS:
        a, b, c, d = v[sl]
        ll = a if back else .25 * (a + b + c + d)
        e = TF.pad(ll[None, None], (1, 1, 1, 1), mode='replicate')[0, 0]
        px, py = .125 * (e[1:-1, 2:] - e[1:-1, :-2]), .125 * (e[2:, 1:-1] - e[:-2, 1:-1])
        pxy = (e[2:, 2:] - e[2:, :-2] - e[:-2, 2:] + e[:-2, :-2]) / 64
        if back:
            lh, hl, hh = b + px, c + py, d + pxy
            v[sl] = torch.stack([ll - lh - hl + hh, ll + lh - hl - hh, ll - lh + hl - hh, ll + lh + hl + hh])
        else:
            v[sl] = torch.stack([ll, .25 * (b + d - a - c) - px, .25 * (c + d - a - b) - py, .25 * (a + d - b - c) - pxy])
    return v


class Dump:
    def __init__(s, tag):
        s.dir, s.r, (s.x, s.y, s.w, s.h) = DUMPS[tag]
        s.tag, fr = tag, {}
        nums = lambda q: [float(v) for v in q.split(',')]      # noqa: E731
        for line in open(s.dir / 'notes.txt'):
            m = re.match(r'frame pass (\d+) n (\d+) .*?beta \[(.*?)\] p \[(.*?)\]', line)
            if m:
                fr.setdefault(int(m[1]), {})[int(m[2])] = (nums(m[3]), nums(m[4]))
            if line.startswith('finish'):
                s.fin = int(line.split()[1])
        s.last = max(fr)
        s.fr = [fr[s.last][j] for j in range(len(fr[s.last]))]
        s.lift = tag != 'jav1'
        s.n, s.size, s.cut = len(s.fr), (s.h, s.w), CUT.get(tag, (0, 0, s.w, s.h))
        s.x, s.y, (s.w, s.h) = s.x + s.cut[0], s.y + s.cut[1], s.cut[2:]

    def part(s, v, k=0):
        x, y, w, h = s.cut
        return np.array(v[..., y >> k:-(-(y + h) // 2 ** k), x >> k:-(-(x + w) // 2 ** k)])

    def raw(s, j):
        return s.part(np.memmap(s.dir / ('p%d-f%03d-r%d.f32' % (s.last, j, s.r)), np.float32, 'r').reshape(13, *s.size))

    def device(s):
        return s.part(np.memmap(s.dir / ('finish%d-r%d.f32' % (s.fin, s.r)), np.float32, 'r').reshape(12, *s.size))

    def blend(s, k, sz):
        f = next((f for f in (s.dir / ('finish%d-blend%d-r%d.f32' % (n, k, s.r)) for n in (s.fin, s.fin - 1)) if f.exists()), s.dir / 'none')
        return torch.from_numpy(s.part(np.fromfile(f, np.float32).reshape(-(-s.size[0] // 2 ** k), -(-s.size[1] // 2 ** k)), k).copy()).to(DEV) if f.exists() else torch.ones(sz, device=DEV)


class Window:
    """A folder written by window.py: planes.npy (plane, 12 site planes and the luma's variance, h, w) and window.json."""

    def __init__(s, d):
        import json
        s.dir = pathlib.Path(d)
        s.j = json.load(open(s.dir / 'window.json'))
        s.tag, s.fr = s.dir.name, [tuple(q) for q in s.j['beta_and_power']]
        s.x, s.y, s.w, s.h = s.j['rect_half_px']
        s.lift = True
        a = np.load(s.dir / 'planes.npy', mmap_mode='r')
        s.shape, s.start, s.n = a.shape, a.offset, len(s.fr)

    def raw(s, j):
        n = int(np.prod(s.shape[1:]))          # read and not mapped: mapped px count towards the memory in use
        return np.fromfile(s.dir / 'planes.npy', np.float32, n, offset=s.start + 4 * n * j).reshape(s.shape[1:])

    def device(s):
        return np.load(s.dir / 'fold-planes.npy')

    def blend(s, k, sz):
        f = s.dir / ('blend-%d.npy' % k)
        return torch.from_numpy(np.load(f).reshape(tuple(sz))).to(DEV) if f.exists() else torch.ones(sz, device=DEV)


class Moved:
    """The same stack with the pyramid's grid begun d level-0 px further in (d odd: every level's grid moves against the picture)."""

    def __init__(s, S, d):
        s.S, s.d, s.n, s.fr, s.lift, s.tag = S, d, S.n, S.fr, S.lift, S.tag
        s.x, s.y, s.w, s.h = S.x + d, S.y + d, S.w - d, S.h - d

    def raw(s, j):
        return s.S.raw(j)[:, s.d:, s.d:].copy()

    def blend(s, k, sz):
        return torch.ones(sz, device=DEV)


class Made:
    lift = False
    """Planes from an array maker: make(j) gives 13 x h x w."""

    def __init__(s, make, n, h, w, beta, p=(8., 8., 8., 8., 7.84, 5.6, 4.)):
        s.tag, s.n, s.h, s.w, s.x, s.y, s.make, s.fr = 'made', n, h, w, 0, 0, make, [(beta, list(p))] * n

    def raw(s, j):
        return s.make(j)

    def blend(s, k, sz):
        return torch.ones(sz, device=DEV)


def picture(v, c=None):
    """Twelve site planes to the picture's own px: 3 x 2h x 2w (or colour c alone)."""
    o = np.empty((3, 2 * v.shape[1], 2 * v.shape[2]), np.float32)
    for q in range(3):
        for i, (y, x) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
            o[q, y::2, x::2] = v[SLOTS[q][i]]
    return o if c is None else o[c]


class Plane:
    """One plane: its pyramids, and the evidence as an arm wants it."""

    def __init__(s, S, j):
        beta, s.p = S.fr[j]
        v = torch.from_numpy(S.raw(j)).to(DEV)
        s.v, s.beta = v[:12], beta
        s.g, s.var = gauss(.5 * (v[1:2] + v[2:3])), gauss(v[12:])
        s.l, s.c = lap(s.g), {}

    def energy(s, k, kernel):
        if (k, kernel) not in s.c:
            s.c[k, kernel] = smooth(s.l[k] ** 2, kernel)
        return s.c[k, kernel]

    def unit(s, k):
        return s.beta[k] * s.var[k].clamp(min=0)

    def lnx(s, k, a):
        """ln of the evidence over the floor, and None where the fold gives no weight."""
        kern, pool = a.get('k', 'b5'), a.get('pool', 1)
        key = ('x', k, kern, pool, a.get('roll', 0))
        if key not in s.c:
            ev, w = None, 0.
            for q in range(k + 1):
                e = s.energy(q, kern) / s.unit(q).clamp(min=1.)
                ev, w = (e, 1.) if ev is None or not pool else (2 * blur5(ev, 2) + e, 2 * w + 1)
            fl = 2 * s.unit(k)
            ex = (s.unit(k).clamp(min=1.) * ev / w - fl).clamp(min=0)
            x = torch.where(ex > 0, torch.log((ex / fl.clamp(min=1.) / 64).clamp(min=1e-38)), torch.full_like(ex, -math.inf))[0]
            s.c[key] = torch.roll(x, a.get('roll', 0) >> k, 1) if a.get('roll') else x
        return s.c[key]

    def contrast(s, q):
        """Mean energy of the finest band, noise off, over the light squared (8 DN added), at level q."""
        if ('C', q) not in s.c:
            e = (s.energy(0, 'b5') - s.unit(0)).clamp(min=0)
            for i in range(q):
                e = blur5(e, 2)
            s.c['C', q] = (e / (s.g[q].clamp(min=0) + 8) ** 2)[0]
        return s.c['C', q]

    def floor(s, f, sz):
        """ln of the contrast floor's factor at a level's size."""
        c, a, nar = f
        o = torch.zeros(1, device=DEV)
        for i, q in enumerate(nar if isinstance(nar, tuple) else (nar,)):
            z = TF.interpolate(s.contrast(q)[None, None], size=tuple(sz), mode='bilinear', align_corners=False)[0, 0]
            o = z if i == 0 else torch.maximum(o, z)
        return a * torch.log((o / c).clamp(1e-6, 1))

    def foreign(s, f, sz, least):
        """ln of the factor of 'foreign' at a level's size. least: {level: the least light of all planes}."""
        c, a, nar = f[:3]
        o = torch.zeros(1, device=DEV)
        e = (s.energy(0, 'b5') - s.unit(0)).clamp(min=0)
        for q in range(1, max(nar) + 1):
            e = blur5(e, 2)
            if q in nar:
                x = (s.g[q] - least[q]).clamp(min=0)
                z = TF.interpolate((e / (c * x * x).clamp(min=1e-3))[None], size=tuple(sz), mode='bilinear', align_corners=False)[0, 0]
                o = torch.maximum(o, z)
        return a * torch.log(o.clamp(1e-6, 1))

    def chain(s, a, conf=None, dim=None):
        """The rule's evidence, brought down from the finest band, by level."""
        cf, f = a.get('rule') == 'cf', a.get('floor')
        own = a['foreign'] if a.get('foreign') and len(a['foreign']) > 3 else None
        key = ('R', cf, f, a.get('far'), own)
        if key not in s.c:
            e = s.energy(0, 'b5') / s.unit(0).clamp(min=1.)
            if f:
                e = e * torch.exp(s.floor(f, e.shape[1:]) * (conf[0] if conf else 1.))[None]
            if own:
                e = e * torch.exp(s.foreign(own, e.shape[1:], dim))[None]
            out = {}
            for k in range(NB + 1):
                e = blur5(e, 2) if k else e
                z = e[0]
                if cf:
                    l = s.g[k][0]
                    d = ((z - 1).clamp(min=0) * (s.beta[0] * s.var[k][0].clamp(min=0)).clamp(min=1.)).sqrt() / l.clamp(min=1.)
                    z = z * ((d - .04) / .04).clamp(0, 1) * (l > 0)
                out[k] = z
            s.c[key] = out
        return s.c[key]


def fold(S, arms, maps=None, watch=None, took=None, clip=None, parts=None):
    """{name: twelve planes}. maps: {name: level-0 map of plane numbers}; 'win0' and 'win1' are the fine scales' own winners, for 'far'. clip: a dict to be filled: clip[arm] = green
    px (h, w, 4) set to the least (-1) or the greatest (1) of all planes by the last clamp;
    clip['least'] = the plane that has the least value there. watch: {place: (y, x, half)} at level 0; returns also, per arm, level and place, the weight of each plane there.
    parts: a dict to be filled: parts[arm] = what each scale gives to the sum, finest first.
    took: a dict to be filled: took[arm][level] = (plane with the most weight, mean plane by weight, its spread)."""
    top = {}
    rule = lambda a: (a['rule'] == 'cf', a.get('floor'), a.get('far'), a['foreign'] if a.get('foreign') and len(a['foreign']) > 3 else None)      # noqa: E731
    for n, a in arms.items():
        if a.get('rule'):
            top.setdefault(rule(a), None)
    def at(name, k, sz):
        m = maps[name]
        return m[::2 ** k, ::2 ** k][:sz[0], :sz[1]]

    def confined(a):
        if not a.get('far'):
            return None
        name, reach = a['far']
        return {k: ((at('win%d' % k, k, (99999, 99999)) - at(name, k, (99999, 99999))).abs() > reach).float() for k in (0, 1)}

    lo = hi = least = None
    held = {}
    mean = [None] * (NB + 1)
    dim, span = {}, {}
    dims = sorted({q for a in arms.values() if a.get('foreign') for q in a['foreign'][2]})
    for j in range(S.n if dims else 0):
        P = Plane(S, j)
        for q in dims:
            dim[q] = P.g[q].clone() if q not in dim else torch.minimum(dim[q], P.g[q])
    if top:
        for j in range(S.n):
            P = Plane(S, j)
            for key in top:
                cf, f, far, own = key
                a = dict(rule='cf' if cf else 'exact', floor=f, far=far, foreign=own)
                c = P.chain(a, confined(a) if far else None, dim)
                top[key] = c if top[key] is None else {k: torch.maximum(v, c[k]) for k, v in top[key].items()}
    num, den = ({n: [None] * (NB + 1) for n in arms} for _ in range(2))
    seen = {n: {} for n in arms}
    tk = {n: [None] * (NB + 1) for n in arms} if took is not None else None

    conf = {n: confined(a) for n, a in arms.items()}
    for j in range(S.n):
        P = Plane(S, j)
        if clip is not None:
            g = P.v[SLOTS[1]]
            least = torch.zeros(g.shape, dtype=torch.int16, device=DEV) if lo is None else torch.where(g < lo[SLOTS[1]], j, least)
        lo = P.v.clone() if lo is None else torch.minimum(lo, P.v)
        hi = P.v.clone() if hi is None else torch.maximum(hi, P.v)
        bands = {}
        for q in {a.get('lift', S.lift) for a in arms.values()}:
            G = gauss(site_lift(P.v) if q else P.v)
            bands[q] = lap(G)
            for k in range(1, NB + 1) if any(a.get('scales') for a in arms.values()) else ():
                u, v = span.get((q, k), (G[k], G[k]))
                span[q, k] = torch.minimum(u, G[k]), torch.maximum(v, G[k])
            del G
        for k in range(NB + 1):
            for q, b in bands.items():
                mean[k] = mean[k] or {}
                mean[k][q] = b[k] / S.n if q not in mean[k] else mean[k][q] + b[k] / S.n
        for key in {a['hold'] for a in arms.values() if 'hold' in a}:
            m = (at(key[0], 0, (S.h, S.w)) + key[1] - j).abs() <= key[2]
            u, v = held.get(key, (torch.full_like(P.v, 1e9), torch.full_like(P.v, -1e9)))
            held[key] = torch.where(m, torch.minimum(u, P.v), u), torch.where(m, torch.maximum(v, P.v), v)
        for n, a in arms.items():
            W = []
            for k in range(NB + 1):
                if k < NB:
                    x = P.lnx(k, a)
                    if a.get('floor') and k < 2:
                        x = x + P.floor(a['floor'], x.shape) * (conf[n][k] if conf[n] else 1.)
                    if a.get('foreign') and k < 2:
                        x = x + P.foreign(a['foreign'], x.shape, dim)
                    w = torch.where(torch.isfinite(x), torch.exp((a.get('p', 1.) * P.p[k] * x).clamp(-60, 80).to(F64)), torch.zeros((), dtype=F64, device=DEV))
                    if k == NB - 1:
                        w6 = w
                else:
                    w = blur5(w6[None], 2)[0]
                if a.get('rule') and k >= a.get('low', 2):
                    M = top[rule(a)][k]
                    ramp = ((M / 2 - .7) / .7).clamp(0, 1).to(F64)
                    w = w * torch.exp((P.chain(a, conf[n], dim)[k] / M.clamp(min=1e-20) / .5).clamp(1e-4, 1).to(F64).log() * 16 * ramp)
                for how in ('only', 'near'):
                    if k in a.get(how, {}):
                        name, shift, reach = a[how][k]
                        m = (at(name, k, w.shape) + shift - j).abs() <= reach
                        w = m.to(F64) if how == 'only' else w * m
                W.append(w)
            if a.get('fall'):
                for k in range(a.get('fallto', 1), -1, -1):
                    W[k] = W[k] + a['fall'] * up(W[k + 1][None], *W[k].shape)[0]
            for k in range(NB + 1):
                w, b = W[k], bands[a.get('lift', S.lift)][k]
                if den[n][k] is None:
                    den[n][k], num[n][k] = torch.zeros_like(w), torch.zeros(b.shape, dtype=F64, device=DEV)
                den[n][k] += w
                num[n][k] += w * b
                if tk is not None:
                    if tk[n][k] is None:
                        tk[n][k] = [torch.full_like(w, -1.), torch.full(w.shape, -1, dtype=torch.int16, device=DEV), torch.zeros_like(w), torch.zeros_like(w)]
                    t = tk[n][k]
                    m = (w > t[0]) & (w > 0)
                    t[0][m], t[1][m] = w[m], j
                    t[2] += w * j
                    t[3] += w * j * j
                for q, (y, x, h) in (watch or {}).items():
                    r = max(h >> k, 1)
                    seen[n].setdefault((q, k), []).append(w[(y >> k) - r:(y >> k) + r + 1, (x >> k) - r:(x >> k) + r + 1])
    if tk is not None:
        for n in arms:
            took[n] = {}
            for k in range(NB + 1):
                _, i, a1, a2 = tk[n][k]
                d = den[n][k].clamp(min=1e-300)
                took[n][k] = i.cpu().numpy(), (a1 / d).float().cpu().numpy(), (a2 / d - (a1 / d) ** 2).clamp(min=0).sqrt().float().cpu().numpy()
    out = {}
    for n, a in arms.items():
        v = None
        for k in range(NB, -1, -1):
            m = mean[k][a.get('lift', S.lift)]
            sel = (num[n][k] / den[n][k].clamp(min=1e-300)).float()
            bl = S.blend(k, den[n][k].shape) if a.get('gate', 1) else 1.
            z = torch.where(den[n][k] > 0, m + bl * (sel - m), m)
            if parts is not None:
                parts.setdefault(n, []).insert(0, z.clone())
            v = z if v is None else up(v, *z.shape[1:]) + z
            if a.get('scales') and a['scales'][0] <= k <= a['scales'][1]:
                b = [sl[0] for sl in SLOTS] if a.get('lift', S.lift) else list(range(12))      # with the lift the first of a colour's four is its light, the rest are differences
                u, w = span[a.get('lift', S.lift), k]
                how = a['scales'][2] if len(a['scales']) > 2 else 0
                if how and how != 'sure':
                    u, w = (torch.roll(t, how >> k, 2) for t in (u, w))
                t = ((top[rule(a)][k] / 2 - .7) / .7).clamp(0, 1) if how else 1.
                v[b] = v[b] + t * (torch.minimum(torch.maximum(v[b], u[b]), w[b]) - v[b])
        if a.get('lift', S.lift):
            v = site_lift(v, True)
        if clip is not None:
            g = SLOTS[1]
            clip[n] = ((v[g] > hi[g]).to(torch.int8) - (v[g] < lo[g]).to(torch.int8)).permute(1, 2, 0).cpu().numpy()
        if a.get('clamp', 1):
            u, w = held.get(a.get('hold'), (lo, hi))
            w = hi if a.get('floorheld') else w
            v = torch.minimum(torch.maximum(v, torch.where(u > 1e8, lo, u)), torch.where(w < -1e8, hi, w))
        out[n] = v.cpu().numpy()
        num[n] = den[n] = None
    if clip is not None:
        clip['least'] = least.permute(1, 2, 0).cpu().numpy()
    for n in seen:
        for q, w in seen[n].items():
            w = torch.stack(w)
            seen[n][q] = (w / w.sum(0).clamp(min=1e-300)).mean((1, 2)).cpu().numpy()          # each px its own share, then the mean over the px
    return out, seen
