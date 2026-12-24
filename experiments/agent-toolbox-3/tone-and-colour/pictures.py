"""Makes every picture and number of the note from the masters. One name a step, in this order:

    python prep.py                       area-averaged copies of the masters (first)
    python pictures.py cut               the ground key's cut, the hand outline, and "some plane was sharp", as selections
    python pictures.py beetle            the dark beetle: today, by hand, solved; whole and native crops
    python pictures.py aims              one solve at four stated aims
    python pictures.py hdr               the same statements on an HDR screen, with the gain map
    python pictures.py paper             the same statements on matte paper
    python pictures.py collection        one look on six specimens, and the version that failed
    python pictures.py noise             is the sparkle noise? two planes against each other
    python pictures.py settle            structure held to the measured noise, with its control
    python pictures.py latitude          the lightness each place may be given before its own noise shows
    python pictures.py gamut             how much of each animal's colour lies outside sRGB and Display P3
    python pictures.py price             which statement binds, and what it costs the others

Reads masters read only (paths in prep.py); writes work files to G: and pictures beside itself.
"""
import json
import subprocess
import sys

import cv2
import numpy as np
import tifffile

import kit as K
import prep
import today as T

HERE = __file__.replace('\\', '/').rsplit('/', 1)[0] + '/'
WORK = 'G:/strehl-work/tb3-tone-and-colour/'
P = WORK + 'prep/'
REC = WORK + 'rec/'                              # copies of the owner's recipes, one a subject
KEY = HERE + '../../quality-fixes-2026-12-18/qf-darkskin/'
STAGE = 'C:/strehl-scratch/impl/qf-sternocera/stage-c/'
UP = dict(stern=1, jav=1, gs=1)                  # quarter turns that put the head up
S = ('stern', 'jav', 'gs', 'ggs', 'gw', 'dfly')

LOOK = {('skin', 'q50'): (12, 13.5), ('skin', 'q90'): (15, 36), ('mirrors', 'q50'): (35, 70), ('animal', 'burnt'): (.05, .45),
        ('blaze', 'q50'): (80, 92), ('glints', 'q50'): (45, 100)}
FIRST = [('skin', 'q50')]
FREE = ('lift', 'form', 'roof', 'contrast', 'glints')


def b8(o):
    return np.ascontiguousarray((K.enc(o) * 255 + .5).astype(np.uint8)[..., ::-1])


def small(ims, f):
    return cv2.resize(np.hstack(ims), None, fx=f, fy=f, interpolation=cv2.INTER_AREA)


def jpg(name, im):
    cv2.imwrite(HERE + name, im, [1, 92])


def say(h, r):
    print('  handles', {k: round(v, 2) for k, v in h.items()})
    print('  reads  ', {'/'.join(k): round(v, 1) for k, v in r.items()}, flush=True)


def turn(x, s, back=False):
    return np.rot90(x, (-1 if back else 1) * UP.get(s, 0)).copy()


def load(s, sel):
    return K.parts(turn(np.load(P + s + '-4.npy'), s), turn(np.load(P + f'{s}-{sel}4.npy'), s))


def cut():
    sys.path.insert(0, KEY)
    import common as C
    for s in S:
        m = tifffile.memmap(prep.SUBJ[s][1], mode='r')
        y = np.empty((C.H, C.W), np.float32)
        for a in range(0, C.H, 256):
            y[a:a + 256] = np.asarray(m[a:a + 256]) @ C.LUMA
        d, _, _ = C.seed(y)
        al = 1 - C.member(C.key(y, d['pedestal']), d['threshold'])
        for n in (2, 4):
            np.save(P + f'{s}-key{n}.npy', al.reshape(C.H // n, n, C.W // n, n).mean((1, 3)).astype(np.float32))
        print(s, d, flush=True)
    t = open(KEY + 'hand.py').read()
    d = {}
    exec(t[t.index('P = {'):t.index('for s, polys')], d)
    hand = np.zeros((C.H // 4, C.W // 4), np.uint8)
    for q in d['P']['stern']:
        cv2.fillPoly(hand, [np.array(q, np.int32) * 2], 1)
    np.save(P + 'stern-hand4.npy', hand.astype(np.float32))
    # the selection is lane tb3-language's idea ("seen", looks.py), written again here: no brightness is asked
    sharp = tifffile.TiffFile(STAGE + 'out/A/result.depth.tif').pages[1].asarray().astype(np.float32)
    r = np.clip((cv2.resize(sharp, hand.shape[::-1], interpolation=cv2.INTER_LINEAR) - 1.5) / 4.5, 0, 1)
    e = hand.shape[1]
    box = lambda x, z: cv2.blur(x, (2 * int(z * e) + 1,) * 2)
    m = np.maximum(np.clip((box(r, .006) - .42) / .3, 0, 1), np.clip((box(r, .03) - .62) / .18, 0, 1))
    m = cv2.erode(cv2.dilate(m, K._disc(int(.012 * e))), K._disc(int(.012 * e)))
    seen = np.clip((K.blur(m, 2) - .35) / .3, 0, 1).astype(np.float32)
    # well inside it everything is animal, however dark; near its edge the light must also stand over the ground
    inside = K.blur(cv2.erode(seen, K._disc(int(.012 * e))), 3)
    key = np.load(P + 'stern-key4.npy')
    np.save(P + 'stern-seen4.npy', seen * np.maximum(key, inside))
    w = hand > 0
    for n, x in (('some plane sharp', m > .5), ('ground key', key > .5), ('both', np.load(P + 'stern-seen4.npy') > .5)):
        print(f'{n}: misses {100 * (w & ~x).sum() / w.sum():.2f} % of the hand outline, adds {100 * (x & ~w).sum() / w.sum():.2f} %')


def region(p, x, y, w=380, h=380):
    """A native piece of the upright beetle with the parts that were found on the small copy."""
    v = np.maximum(np.array(np.rot90(tifffile.memmap(prep.SUBJ['stern'][1], mode='r'), 1)[y:y + h, x:x + w]), 0).astype(np.float32)
    return lay(p, v, *np.meshgrid(np.arange(x, x + w, dtype=np.float32), np.arange(y, y + h, dtype=np.float32)))


def lay(p, v, X, Y, turned=lambda g: g):
    up = lambda g: cv2.remap(turned(g), (X + .5) / 4 - .5, (Y + .5) / 4 - .5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    n = v.max(-1)
    body = np.minimum(up(p['body']), n)
    fine = np.clip(n - up(p['small'] - p['fine'] + p['body']), 0, n - body)
    return dict(rgb=v, small=n - body, fine=fine, body=body, B=up(p['B']), mid=p['mid'], alpha=up(p['alpha']))


CROPS = {'pits': (3700, 2600), 'green-mirror': (1700, 5500), 'bare-skin': (3900, 7300), 'leg': (5500, 2950), 'flank': (500, 7000),
         'blue-mirror': (4500, 4800)}


def hero():
    p = load('stern', 'seen')
    h, r = K.solve(p, LOOK, K.WEB, start=dict(depth=1.25), free=FREE, first=FIRST)
    return p, h, r


def beetle():
    p, h, r = hero()
    say(h, r)
    json.dump(h, open(HERE + 'sternocera-solved.json', 'w'), indent=1)
    m = tifffile.memmap(prep.SUBJ['stern'][1], mode='r')
    b = json.load(open(P + 'stern.json'))['baseline']
    lim = T.knee_limit(np.load(P + 'stern-4.npy')[::2, ::2], b)
    recs = dict(today=T.recipe(REC + 'stern.json'), byhand=T.recipe(REC + 'plate-e3h.json'))
    key = np.load(P + 'stern-key2.npy')
    H, W, _ = m.shape
    f = {k: (turn(v, 'stern', True) if isinstance(v, np.ndarray) else v) for k, v in p.items()}
    small4 = {k: np.empty((H // 4, W // 4, 3), np.float32) for k in ('today', 'byhand', 'solved')}
    full = {k: np.lib.format.open_memmap(WORK + f'full-{k}.npy', mode='w+', dtype=np.uint8, shape=m.shape) for k in small4}
    for y in range(0, H, 264):
        v = np.maximum(np.asarray(m[y:y + 264]), 0).astype(np.float32)
        X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(y, y + 264, dtype=np.float32))
        k2 = cv2.remap(key, (X + .5) / 2 - .5, (Y + .5) / 2 - .5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        o = dict(solved=K.enc(K.develop(lay(f, v, X, Y), h, K.WEB)))
        for k, rec in recs.items():
            o[k] = np.clip(T.sdr(v * k2[..., None], (X + .5) / W, (Y + .5) / H, rec, b, lim), 0, 1)
        for k, x in o.items():
            full[k][y:y + 264] = (x * 255 + .5).astype(np.uint8)
            small4[k][y // 4:(y + 264) // 4] = T.dec(x).reshape(66, 4, W // 4, 4, 3).mean((1, 3))
    ims = [b8(turn(small4[k], 'stern')) for k in ('today', 'byhand', 'solved')]
    jpg('sternocera-solved.jpg', ims[2])
    jpg('sternocera-today-byhand-solved.jpg', small(ims, .5))
    for n, (x, y) in CROPS.items():
        r = [np.array(np.rot90(full[k], 1)[y:y + 380, x:x + 380])[..., ::-1] for k in ('today', 'byhand', 'solved')]
        cv2.imwrite(HERE + f'crops/sternocera-{n}-x{x}-y{y}.png', np.hstack(r))
    g = ~cv2.dilate((turn(np.load(P + 'stern-hand4.npy'), 'stern') > 0).astype(np.uint8), K._disc(12)).astype(bool)
    e = turn(np.asarray(full['solved'][::4, ::4]).max(-1), 'stern')[g]
    print('  ground more than 48 px outside the hand outline: not zero in %.3f %%, median of the rest %s' % (100 * (e > 0).mean(), np.median(e[e > 0])))


def aims():
    p = load('stern', 'seen')
    arms = {'L* 12': (12, {}), 'L* 18': (18, {}), 'L* 25': (25, {}),
            'sculpture': (12, dict(depth=1.35, form=1.15, contrast=1.45, dust=.35))}
    ims = []
    for n, (l, s) in arms.items():
        a = dict(LOOK)
        a['skin', 'q50'], a['skin', 'q90'] = (l - .5, l + .5), (l + 3, l + 24)
        h, r = K.solve(p, a, K.WEB, start=dict(dict(depth=1.25), **s), free=('lift', 'roof', 'glints') if s else FREE, first=FIRST)
        print(n)
        say(h, r)
        o = b8(K.develop(p, h, K.WEB))
        cv2.putText(o, n, (30, 2330), cv2.FONT_HERSHEY_SIMPLEX, 2.2, (255, 255, 255), 9)
        cv2.putText(o, n, (30, 2330), cv2.FONT_HERSHEY_SIMPLEX, 2.2, (40, 40, 40), 3)
        ims.append(o)
    jpg('sternocera-four-aims.jpg', small(ims, .5))


def hdr():
    p, h0, _ = hero()
    a = dict(LOOK)
    a['blaze', 'q50'], a['animal', 'burnt'], a['glints', 'q50'], a['mirrors', 'q50'] = (130, 150), (0, .1), (45, 140), (45, 75)
    h, r = K.solve(p, a, K.HDR, start=dict(h0, reach=.6), free=('lift', 'form', 'roof', 'glints'), first=FIRST)
    say(h, r)
    sd, hd = K.develop(p, h0, K.WEB), K.develop(p, h, K.HDR)
    m, y0 = K.masks(p), K.lum(p['rgb'])
    over = lambda y, k, q: np.log2(np.percentile(y[m[k] & (p['w'] > 0)], q) / np.median(y[m['skin'] & (p['w'] > 0)]))
    for k in ('mirrors', 'blaze'):
        for q in (50, 90, 99):
            print(f'  {k} q{q}, stops over the skin: captured {over(y0, k, q):.1f}, SDR {over(K.lum(sd), k, q):.1f}, HDR {over(K.lum(hd), k, q):.1f}')
    print('  over paper white: %.2f %% of the frame' % (100 * (K.lum(hd) > 1).mean()))
    gain = np.log2((hd + 1 / 64) / (sd + 1 / 64)).max(-1)
    s = np.s_[1150:1750, 350:1350]
    g = np.repeat((np.clip(gain[s] / 2.3, 0, 1) * 255).astype(np.uint8)[..., None], 3, 2)
    jpg('sternocera-hdr-against-sdr.jpg', np.vstack([np.hstack([b8(x[s] * e) for x in (sd, hd)]) for e in (1, 2 ** -2.3)] + [np.hstack([g, 0 * g])]))
    r = np.array([[.627404, .329283, .043313], [.069097, .919541, .011362], [.016391, .088013, .895595]])
    v = np.clip(hd @ r.T * 203 / 10000, 0, 1) ** (2610 / 16384)
    v = ((3424 / 4096 + 2413 / 128 * v) / (1 + 2392 / 128 * v)) ** (2523 / 32)
    v[hd.max(-1) == 0] = 0
    (v * 65535 + .5).astype('<u2').tofile(WORK + 'hdr.raw')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{hd.shape[1]}x{hd.shape[0]}',
                    '-i', WORK + 'hdr.raw', '-vf', 'scale=out_color_matrix=bt2020:out_range=pc,format=yuv444p10le,setparams=color_primaries='
                    'bt2020:color_trc=smpte2084:colorspace=bt2020nc:range=pc', '-c:v', 'libaom-av1', '-still-picture', '1', '-crf', '12',
                    '-cpu-used', '6', '-threads', '1', '-frames:v', '1', HERE + 'sternocera-hdr-pq.avif'], check=True)


def paper():
    p, h0, _ = hero()
    black = float(K.lightness(K.MATTE.black / (1 + K.MATTE.black)))
    print('  black of the paper L* %.1f; the screen picture printed as it is:' % black)
    say(h0, K.read(K.sample(p), h0, K.MATTE, LOOK))
    a = dict(LOOK)
    a['skin', 'q50'], a['skin', 'q90'] = (black + 10, black + 12), (30, 48)
    h, r = K.solve(p, a, K.MATTE, start=h0, free=FREE, first=FIRST)
    say(h, r)
    see = lambda o: b8((o + K.MATTE.black) / (1 + K.MATTE.black))
    jpg('sternocera-on-matte-paper.jpg', small([see(K.develop(p, h0, K.WEB)), see(K.develop(p, h, K.MATTE))], .5))


def cell(i, w=600, h=600):
    i = cv2.resize(i, None, fx=(f := min(w / i.shape[1], h / i.shape[0])), fy=f, interpolation=cv2.INTER_AREA)
    o = np.zeros((h, w, 3), np.uint8)
    y, x = (h - i.shape[0]) // 2, (w - i.shape[1]) // 2
    o[y:y + i.shape[0], x:x + i.shape[1]] = i
    return o


def collection():
    good = {('skin', 'q50'): (13, 45), ('skin', 'q90'): (38, 68), ('mirrors', 'q50'): (40, 72), ('animal', 'burnt'): (0, .6),
            ('blaze', 'q50'): (80, 92), ('glints', 'q50'): (48, 100), ('skin', 'noise'): (0, 1.2)}
    fixed = {('skin', 'q10'): (7, 99), ('skin', 'q50'): (21, 25), ('skin', 'q90'): (0, 46), ('mirrors', 'q50'): (52, 64),
             ('glints', 'q50'): (55, 100), ('skin', 'noise'): (0, 1.2)}
    rows, big = [[], [], []], {}
    for s in S:
        p = load(s, 'seen' if s == 'stern' else 'key')
        a, k = turn(p['rgb'] * p['alpha'][..., None] if s != 'stern' else np.load(P + 'stern-4.npy') * np.load(P + 'stern-key4.npy')[..., None],
                    s, s != 'stern'), T.recipe(REC + f'{s}.json')
        if s == 'stern':
            a = turn(a, s, True)
        t = T.sdr(np.maximum(a, 0), *T.grid(*a.shape[:2]), k, json.load(open(P + s + '.json'))['baseline'])
        rows[0].append((np.clip(turn(t, s), 0, 1) * 255 + .5).astype(np.uint8)[..., ::-1])
        for i, (n, look, c) in enumerate((('fixed lightness', fixed, .3), ('floors', good, 1.5))):
            if n == 'floors' and s == 'dfly':
                look = {**look, ('skin', 'q50'): (7, 12), ('skin', 'q90'): (25, 45)}       # glass: its own statement
            h, r = K.solve(p, look, K.WEB, start=dict(depth=1.25 if i else 1.), free=FREE, first=FIRST, change=c)
            print(s, n)
            say(h, r)
            rows[2 - i].append(b8(K.develop(p, h, K.WEB)))
    jpg('collection-today-one-look.jpg', np.vstack([np.hstack([cell(i) for i in rows[r]]) for r in (0, 1)]))
    jpg('failed-collection-one-lightness.jpg', np.vstack([np.hstack([cell(i) for i in rows[r]]) for r in (0, 2)]))
    jpg('green-scarab-today-one-look.jpg', small([rows[0][2][150:2300], rows[1][2][150:2300]], .7))


def planes():
    pl = {k: tifffile.memmap(STAGE + f'one/p{k}.tiff', mode='r') for k in (98, 102, 104, 106, 108, 110, 112)}
    high = lambda y: (y - K.blur(y, 2.))[8:-8, 8:-8]
    return pl, high


def noise():
    pl, high = planes()
    rob = lambda x: 1.4826 * np.median(np.abs(x - np.median(x)))
    print('fine structure of one plane, robust sigma against the noise model; specks over 6 sigma, seen again (3 sigma) in the next plane')
    for n, (x, y) in {'thorax': (3700, 2600), 'wing, right': (3900, 7300), 'wing, low': (2300, 8000), 'flank': (500, 7000), 'ground': (600, 1200)}.items():
        ys = {k: K.lum(np.array(m[y:y + 380, x:x + 380]).astype(np.float32)) for k, m in pl.items()}
        best, k = None, sorted(ys)
        for a, b in zip(k, k[1:]):
            ha, hb, sg = high(ys[a]), high(ys[b]), K.sigma(cv2.blur(ys[a], (9, 9)), K.FULL)[8:-8, 8:-8]
            i, j = ha > 6 * sg, hb > 3 * sg
            if i.sum() > 30:
                best = max(best or (0,), (j[i].mean(), 100 * i.mean(), j.mean(), a, b))
        l = float(np.median(ys[104]))
        print(f'  {n}: light {l * K.RANGE_DN:.0f} DN, sigma {rob(high(ys[104])) * K.RANGE_DN:.2f} DN, model {float(K.sigma(l, K.FULL)) * K.RANGE_DN:.2f};',
              'no specks' if best is None else 'specks %.2f %% of pixels, again %.2f, by chance %.3f (planes %d, %d)' % (best[1], best[0], *best[2:]))


def settle():
    p, h, _ = hero()
    h, rng, rows = dict(h, lift=h['lift'] + 1.5), np.random.default_rng(3), []
    for n, (x, y) in {'flank': (500, 7000), 'wing, right': (3900, 7300), 'thorax': (3300, 2300)}.items():
        c = region(p, x, y, 300, 300)

        def shown(v):
            m = v.max(-1)
            b = np.minimum(c['body'], m)
            return K.develop(dict(c, rgb=v, small=m - b, body=b, fine=np.clip(c['fine'], 0, m - b)), h, K.FULL)
        v, s, d = c['rgb'], 8., K.RANGE_DN
        dn = v * d / s                                                       # control: an eighth of the light and its own noise
        dim = (np.maximum(rng.normal(dn, np.sqrt(K.G_E * dn + K.READ_DN ** 2)), 0) / d).astype(np.float32)
        arms = [shown(z) for z in (v, K.settle(v)[0], dim * s, K.settle(dim)[0] * s)]
        sd = [np.percentile(np.maximum(cv2.blur(l * l, (9, 9)) - cv2.blur(l, (9, 9)) ** 2, 0), 10) ** .5 for l in (K.lightness(K.lum(o)) for o in arms)]
        print(f'  {n}: L* spread in the flattest tenth: as captured {sd[0]:.2f}, settled {sd[1]:.2f}; at an eighth of the light {sd[2]:.2f}, settled {sd[3]:.2f}')
        rows.append(np.hstack([b8(o) for o in arms]))
    cv2.imwrite(HERE + 'crops/sternocera-settle-300px.png', np.vstack(rows))


def latitude():
    """L* = 116 Y^(1/3) - 16, so noise of a relative size r is 38.7 Y^(1/3) r in L*; at most `see` of it gives a ceiling on L* itself."""
    p, h, _ = hero()
    y0, w, see, ims = K.lum(p['rgb']), p['w'] > 0, 1., []
    m = K.masks(p)
    for med in (K.WEB, K.FULL):
        top = np.clip(3 * see * y0 / K.sigma(y0, med) - 16, 0, 100)
        q = [float(np.percentile(top[m['skin'] & w], a)) for a in (10, 50, 90)]
        L = K.lightness(K.lum(K.develop(p, h, med)))
        print(f'  {med.name}: ceiling on the skin L* q10 {q[0]:.0f}, q50 {q[1]:.0f}, q90 {q[2]:.0f}; the solved picture stands over it on '
              f'{100 * float(np.mean((L > top)[m["skin"] & w])):.1f} % of the skin')
        c = cv2.applyColorMap((top * 2.55).astype(np.uint8), cv2.COLORMAP_CIVIDIS)
        c[~w] = 0
        ims.append(c)
    jpg('sternocera-latitude-web-and-full.jpg', small(ims, .4))


def gamut():
    p3 = np.linalg.inv(np.array([[1.2249401763, -.2249401763, 0], [-.0420569547, 1.0420569547, 0], [-.0196375546, -.0786360456, 1.0982736001]]))
    # the matrix above takes Display P3 to linear sRGB; its inverse takes the master's samples to P3
    for s in S:
        v = np.load(P + f'{s}-4.npy')
        a = np.load(P + f'{s}-key4.npy') > .98
        v = v[a & (K.lum(v) > 20 / K.RANGE_DN)]
        t = v.max(-1)
        out = lambda x: 100 * float(np.mean(x.min(-1) < -.01 * t))
        bright = K.lum(v) > np.percentile(K.lum(v), 90)
        print(f'  {s}: outside sRGB {out(v):.1f} % of the animal, outside Display P3 {out(v @ p3.T):.1f} %; the brightest tenth '
              f'{100 * float(np.mean((v.min(-1) < -.01 * t)[bright])):.1f} % and {100 * float(np.mean(((v @ p3.T).min(-1) < -.01 * t)[bright])):.1f} %')


def price():
    p = load('stern', 'seen')
    h, r, c = K.solve(p, LOOK, K.WEB, start=dict(depth=1.25), free=FREE, first=FIRST, price=True)
    say(h, r)
    for k, v in c.items():
        print('  without', '/'.join(k), {'/'.join(a): x for a, x in v.items()})


if __name__ == '__main__':
    for step in sys.argv[1:]:
        print('==', step, flush=True)
        globals()[step]()
