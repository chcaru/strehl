"""Part (d1): the five places under the second read, by lines 1, 2 and 4 of pass-lines-d.md. For this photograph only, not timed, not cleared.

    python -B places.py before     what the kept arrays say before any fold: how many px each place has to give, and the controls that must fail or pass
    python -B places.py tops       how high each cell stands in each shot, for the ringed cells. Reads the planes; no fold
    python -B places.py fold 1|2   the two merges, on the processor, each with its turn in the queue
    python -B places.py first      line 1
    python -B places.py finish     both merges through the finish with nothing held
    python -B places.py count      line 2
    python -B places.py price      line 4
    python -B places.py light      which way the light is off at each place, and whether a near plane has it. No fold

It reads the lead's window and its kept arrays, and writes into this lane's scratch alone."""
import tiles as T                                                               # first: it sets the limit of memory
import json, os, pathlib, pickle, sys                                           # noqa: E401
G = T.MINE.as_posix()
LEAD = T.G / 'qf-mends2'
WINDOW, KEPT = LEAD / 'store-clean/14889b9a5701f28257c2f7ca', T.KEPT
os.environ.update(BENCH_STORE=G + '/store', BENCH_HOME=G + '/store', BENCH_LOCKS=r'C:\strehl-scratch\impl\locks', BENCH_LANE='qf-strayplanes', BENCH_PROGRAM='G:/strehl-work/help-run/bin/strehl-main-9deea64dc.exe',
                  STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2')
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
sys.dont_write_bytecode = True
np, cv2 = T.np, T.cv2
D1 = T.MINE / 'd1'
FINISH, MASTER = 'black-jewel-beetle-b-deep', 'G:/strehl-work/qf-pitcard/whole/beetle-unset/master.tiff'
HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
ARMS = {'1': HAZE, '2': HAZE | {'STREHL_PYRAMID_PITS': 'two-reads'}}
AFTER = {'STREHL_GLINT_LAYER_RING': 'layer'}
AT, SIDE, RIM, ROUND, FLOOR, KEEP = (3328, 2816), 2080, 256, 25, 60, .6
STEEP, WITHIN = 4, 32                                                           # a step: the sharp pair moves by over so many planes within so many px
AWAY, TIMES, LEAST, FULL = 5, 2., .3, 14848.                                    # the ringed cells, as rings.py of qf-colourplanes has it
FIVE = {n: p[:2] for n, p in T.FIVE.items()}


def held(what):
    from bench import render
    if pathlib.Path(r'C:\strehl-scratch\impl\locks\quiet.flag').exists():
        sys.exit(f'the quiet flag stands before: {what}. Nothing was started')
    return render.held('qf-strayplanes ' + what, need=14)


def opened():
    """The window but for the 256 px at each cut edge, which no finish takes: as the lead opened it."""
    from bench import window
    w = window(str(WINDOW)).wide
    (x, y, a, b), (W, H) = w._rect, w._size
    left, top, right, low = RIM * bool(x), RIM * bool(y), RIM * (x + a < W), RIM * (y + b < H)
    w._place = [x + left, y + top, a - left - right, b - top - low]
    assert tuple(w.where(0, 0)) == AT and w.shape == (SIDE, SIDE), (w.where(0, 0), w.shape)
    return w


def as_of(w):
    return {'filled_by': w.build} | ({} if w.about.get('noise') else {'camera': 'ILCE-7CR:100'})


codes = lambda name: np.asarray(np.load(name, mmap_mode='r'), np.float32) / 257
shot = lambda name: codes(KEPT / f'rim-shot-{name}.npy')


class Asked:
    """The lead's measure over the part, with the reason of each px, and how strong the drawing is that both shots share."""

    def __init__(self):
        import deck
        self.m = deck.measure()
        import ast, subprocess                                                  # noqa: E401
        text = subprocess.run(['git', '-C', str(pathlib.Path(__file__).parent), 'show', '17c26a9f6:experiments/quality-fixes-2026-12-18/qf-mends2/rim.py'], capture_output=True, text=True, encoding='utf-8', check=True).stdout
        space = {'np': np, 'cv2': cv2, 'KEPT': KEPT, 'CELL': 32, 'SIDE': SIDE}
        exec(compile(ast.Module([n for n in ast.parse(text).body if getattr(n, 'name', '') == 'depth'], []), 'rim.py', 'exec'), space)
        self.one, self.two = shot('one'), shot('two')
        d, z = space['depth'](np, cv2)
        n = len(z['best'])
        near = np.zeros((n, n), np.float32)
        for i in range(n):
            for j in range(n):
                s = np.s_[max(i - 1, 0):i + 2, max(j - 1, 0):j + 2]
                near[i, j] = (z['sure'][s] & (np.abs(z['best'][s] - d[i * 32 + 16, j * 32 + 16]) <= 4)).sum()
        self.focus = cv2.resize((near >= 3).astype(np.uint8), (SIDE, SIDE), interpolation=cv2.INTER_NEAREST) > 0
        self.first = np.load(KEPT / 'rim-depth.npy')
        box = np.ones((2 * WITHIN + 1,) * 2, np.uint8)
        self.step = cv2.dilate(self.first, box) - cv2.erode(self.first, box) > STEEP
        g, band = (lambda u: cv2.GaussianBlur(u, (0, 0), self.m['WIDE'])), (lambda u: cv2.GaussianBlur(u, (0, 0), 1) - cv2.GaussianBlur(u, (0, 0), 4))
        a, b = band(self.one), band(self.two)
        self.strong = g((a * b).sum(-1)) >= 2 * (g(((a - b) ** 2).sum(-1)) / 2)
        f = D1 / 'tops.npz'
        self.ringed = None
        if f.exists():
            with np.load(f) as z:
                high = z['high']
            k, sharp = np.arange(len(high))[:, None, None], self.first[8::16, 8::16].astype(int)
            own = np.take_along_axis(high, sharp[None], 0)[0]
            other = np.where(np.abs(k - sharp) >= AWAY, high, -1).max(0)
            self.ringed = ((other > LEAST * FULL) & (other >= TIMES * own)).repeat(16, 0).repeat(16, 1)

    def __call__(self, v):
        said, keep, off, _ = self.m['asked'](np, cv2, v, self.one, self.two, self.focus)
        told, bad = said != 2, said == 1
        drawing = bad & np.isfinite(keep) & (np.nan_to_num(keep, nan=9) < KEEP)
        light = bad & ~drawing & (off > 1)
        return {'told': told, 'bad': bad, 'drawing': drawing, 'light': light, 'grain': bad & ~drawing & ~light, 'keep': keep}


def disc(x, y, r=ROUND):
    i, j = np.mgrid[:SIDE, :SIDE]
    return np.hypot(i - (y - AT[1]), j - (x - AT[0])) <= r


def back(a, b, at, lead, cut=None):
    """Does arm b give the drawing back at a place, against arm a? (yes, no or None; the figures)"""
    at = at if cut is None else at & cut
    lead = lead & at
    share = [float((v['drawing'] & at).sum() / max((v['told'] & at).sum(), 1)) for v in (a, b)]
    kept = float(np.nanmedian(b['keep'][lead])) if (lead & np.isfinite(b['keep'])).any() else float('nan')
    has, told = int((a['drawing'] & at).sum()), float((a['told'] & at).sum() / max(at.sum(), 1))
    word = None if has < (FLOOR if cut is None else 20) or told < .5 else bool(share[1] <= share[0] / 2 and kept >= KEEP)
    return word, {'px': has, 'told': round(told, 2), 'share': [round(s, 3) for s in share], 'kept': round(kept, 2), 'light': [int((v['light'] & at).sum()) for v in (a, b)], 'grain': [int((v['grain'] & at).sum()) for v in (a, b)]}


def pictures(q):
    """The controls, each made when it is asked for."""
    blur, mean = (lambda v, s: cv2.GaussianBlur(v, (0, 0), s)), (q.one + q.two) / 2
    yield 'the mean of the pair itself, must pass', mean, True
    yield 'that mean blurred by 2 px, must fail', blur(mean, 2), False
    yield 'the shots 10 planes away, must fail', (shot('far') + shot('far-two')) / 2, False
    yield 'the merge without the haze rule, must fail', codes(KEPT / 'merge-free-off.npy'), False
    yield 'a quarter of the mean with three of its blur, must fail', .25 * mean + .75 * blur(mean, 4), False


def before():
    q, a, _ = Asked(), T.opened('chosen')[0], None
    chosen = q(np.asarray(a[AT[1]:AT[1] + SIDE, AT[0]:AT[0] + SIDE], np.float32) / 257)
    one = q(codes(KEPT / 'merge-free.npy'))
    at = {n: disc(*p) for n, p in FIVE.items()}
    out = {}
    for n in FIVE:
        lead = at[n] & chosen['bad']
        out[n] = {'px in the disc': int(at[n].sum()), "the lead's px": int(lead.sum()), 'arm 1, not agreeing': int((one['bad'] & at[n]).sum()), 'by drawing': int((one['drawing'] & at[n]).sum()), 'by light': int((one['light'] & at[n]).sum()),
                  'by grain': int((one['grain'] & at[n]).sum()), 'told': round(float(one['told'][at[n]].mean()), 2), 'kept on the lead px, arm 1': round(float(np.nanmedian(one['keep'][lead])), 2), 'drawing twice the grain': round(float(q.strong[at[n]].mean()), 2), 'at a step': round(float(q.step[at[n]].mean()), 2)}
        print(n, out[n], flush=True)
    right = {n: True for n in FIVE}
    for word, v, must in pictures(q):
        its = q(v)
        for n in FIVE:
            ok, how = back(one, its, at[n], at[n] & chosen['bad'])
            good = ok is must or ok is None
            right[n] &= good
            print(word, '|', n, ok, how, '' if good else 'GOES WRONG', flush=True)
    print('controls right at', [n for n, v in right.items() if v])
    (D1 / 'before.json').write_text(json.dumps({'places': out, 'controls right': right}, indent=1), 'utf-8')


def tops():
    w = opened()
    high = []
    for k in range(len(w.numbers)):
        v = cv2.GaussianBlur(np.ascontiguousarray(w.planes[k], np.float32), (0, 0), 1.).max(2)
        n = SIDE // 16
        high.append(cv2.dilate(v[:n * 16, :n * 16].reshape(n, 16, n, 16).max((1, 3)), np.ones((5, 5), np.uint8)))
    np.savez(D1 / 'tops.npz', high=np.stack(high))
    print(len(high), 'planes; the highest', float(np.max(high)))


def fold(arm):
    from bench import fold as merge
    f = D1 / f'arm-{arm}.npz'
    assert not f.exists(), 'that arm stands'
    w = opened()
    with held(f'fold {arm}'):
        a = merge(w, ARMS[arm], on='processor', **as_of(w))
    more = {}
    if arm == '1':
        more = {'winner': np.stack([np.asarray(q).astype(np.int16) for q in a.winner]), 'chosen': np.stack([np.asarray(q if q is not None else np.full(a.light.shape[:2], -1.)).astype(np.float16) for q in a.chosen])}
    np.savez(f, light=np.asarray(a.light, np.float32), sizes=np.array(w.sizes), **more)
    print('arm', arm, 'kept;', str(a)[:900])


def first():
    kept = lambda n: pickle.loads((LEAD / f'clean/{n}.pkl').read_bytes())['light']
    with np.load(D1 / 'arm-1.npz') as z, np.load(KEPT / 'smears-on.npz') as s:
        mine = z['light']
        for n in ('fold-base', 'fold-plain'):
            d = np.abs(mine - kept(n))
            print('arm 1 against', n, ': most', float(d.max()), 'DN; values that differ', int((d > 0).sum()), 'of', d.size, flush=True)
            del d
        for n in ('winner', 'chosen'):
            a, b = z[n], s[n]
            print(n, 'values that differ', int((a != b).sum() - (np.isnan(a) & np.isnan(b)).sum()) if a.dtype.kind == 'f' else int((a != b).sum()), 'of', a.size, flush=True)


def finished():
    from bench import finish as carry, stack, through
    w, S = opened(), stack(MASTER)
    t = through(FINISH, on=S)
    print('the finish stands', flush=True)
    for arm in ARMS:
        f = D1 / f'free-{arm}.npy'
        if f.exists():
            continue
        with np.load(D1 / f'arm-{arm}.npz') as z:
            light = z['light']
        with held(f'finish {arm}'):
            v = carry(w, AFTER, light=light, **as_of(w))
        v = t.lay((w, v), freed=True).codes
        np.save(f, np.asarray(v[AT[1]:AT[1] + SIDE, AT[0]:AT[0] + SIDE]))
        del v
        print('arm', arm, 'finished; the same px as the lead\'s:', bool((np.load(f, mmap_mode='r') == np.load(KEPT / 'merge-free.npy', mmap_mode='r')).all()) if arm == '1' else '', flush=True)


def count():
    q, a = Asked(), T.opened('chosen')[0]
    chosen = q(np.asarray(a[AT[1]:AT[1] + SIDE, AT[0]:AT[0] + SIDE], np.float32) / 257)
    one, two = (q(codes(D1 / f'free-{n}.npy')) for n in ARMS)
    right = json.loads((D1 / 'before.json').read_text('utf-8'))['controls right']
    cuts = {'all px': None, 'drawing at least twice the grain': q.strong, 'without ringed cells': ~q.ringed, 'at a step': q.step, 'at no step': ~q.step}
    lots = {t['name']: t['at'][:2] for t in json.loads((T.WORK / 'places.json').read_text('utf-8')) if t['kind'] == 'lot'}
    for word, cut in cuts.items():
        got = {}
        for n, p in FIVE.items():
            at = disc(*p)
            got[n], how = back(one, two, at, at & chosen['bad'], cut)
            got[n] = got[n] if right[n] else None
            print(word, '|', n, got[n], how, 'ringed', round(float(q.ringed[at].mean()), 2), 'step', round(float(q.step[at].mean()), 2), flush=True)
        haze = None if None in (got['haze'], got['stump']) else got['haze'] and got['stump']
        five = [haze] + [got[n] for n in ('strip', 'sliver', '(i)', '(ii)')]
        print(word, '| come back', five.count(True), 'cannot tell', five.count(None), '->', 'cannot tell' if five.count(None) >= 2 else 'MET' if five.count(True) >= 4 else 'MISSED', flush=True)
    for n, p in lots.items():
        at = disc(*p)
        print('by lot', n, back(one, two, at, at & chosen['bad'])[1], flush=True)


def patched(w, light, near, lot, many, sign, where):
    """`many` smooth patches of 40 px laid by lot: a third past the greatest or least near plane and 6 DN. Dark ones are as deep as the light ones are high."""
    out, put = light.copy(), []
    c = 40
    cells = np.argwhere(where)
    for i, j in cells[lot.permutation(len(cells))]:
        if len(put) == many:
            break
        if any(max(abs(i - a), abs(j - b)) < 3 for a, b in put):
            continue
        s = np.s_[i * c:i * c + c, j * c:j * c + c]
        high, low = near.high[s].mean((0, 1)), near.low[s].mean((0, 1))
        if not (np.isfinite(high).all() and np.isfinite(low).all()):
            continue
        rise = high / 3 + 6
        if sign < 0 and (low - rise < 0).any():
            continue
        yy, xx = np.mgrid[:2 * c, :2 * c] - (c - .5)
        m = np.clip((20 - np.hypot(yy, xx)) / 4 + .5, 0, 1)[..., None].astype(np.float32)
        a, b = i * c - c // 2, j * c - c // 2
        s = np.s_[a:a + 2 * c, b:b + 2 * c]
        out[s] = out[s] * (1 - m) + (high + rise if sign > 0 else low - rise) * m
        put.append((int(i), int(j)))
    return out, put


def price():
    import bench                                                                # its name price is the call, and the module is asked for its constants
    P = sys.modules['bench.price']
    w = opened()
    light = {n: np.load(D1 / f'arm-{n}.npz')['light'] for n in ARMS}
    plain = pickle.loads((LEAD / 'clean/fold-plain.pkl').read_bytes())['light']
    told = {}

    def run(word, a, b):
        p = P.price(w, a, b)
        x = {n: getattr(p, n) for n in ('new_light', 'light_gone', 'more_light', 'new_dark', 'dark_gone', 'more_dark')}
        print(word, {n: int(v.sum()) for n, v in x.items()}, 'of', int(p.judged.sum()), 'judged', flush=True)
        return p, x

    p, x = run('BY THE FIRST RULE, arm 1 to arm 2:', light['1'], light['2'])
    print(p, flush=True)
    for n in ('new_light', 'new_dark'):
        print('  ', n, [p.where(*q) for q in np.argwhere(x[n])])
    near, judged = P._near(w, P.CELL), p.judged
    was = P.OVER, P.UNDER, P.STEP
    P.OVER, P.UNDER, P.STEP = 1.1, .9, 3.
    p, x = run('BY THE FINER RULE, arm 1 to arm 2:', light['1'], light['2'])
    for n in ('new_light', 'new_dark'):
        at = [p.where(*q) for q in np.argwhere(x[n])]
        print('  ', n, at)
        print('   touches a place:', {m: [q for q in at if abs(q[0] - a) <= 20 + ROUND and abs(q[1] - b) <= 20 + ROUND] for m, (a, b) in FIVE.items()})
    lot = np.random.default_rng(291)
    for sign, n in ((1, 'new_light'), (-1, 'new_dark')):
        lit = P._mean(light['1'].max(-1)[:judged.shape[0] * 40, :judged.shape[1] * 40], 40) > (40 if sign > 0 else 120)
        inner = np.zeros_like(judged)
        inner[1:-1, 1:-1] = True
        v, put = patched(w, light['1'], near, lot, 20, sign, judged & lit & inner)
        _, y = run(f'PLANTED, {len(put)} patches, {n}:', light['1'], v)
        print('   found', sum(bool(y[n][q]) for q in put), 'of', len(put), '; elsewhere', int(y[n].sum()) - sum(bool(y[n][q]) for q in put))
    p, y = run('KNOWN VEILS, the merge without the rule to the one with it:', plain, light['1'])
    at = [p.where(*q) for q in np.argwhere(y['new_light'])]
    for a, b in ((4336, 3152), (4208, 3504)):
        print('   within 60 px of', (a, b), [q for q in at if np.hypot(q[0] - a, q[1] - b) <= 60])
    lot = np.random.default_rng(301)
    grain = lot.normal(0, 1, light['1'].shape).astype(np.float32) * np.sqrt(4.4 + .404 * np.maximum(light['1'], 0)) / 3
    _, y = run('SILENT, arm 1 with a third of one shot\'s grain:', light['1'], light['1'] + grain)
    print('   cells named', int(y['new_light'].sum() + y['new_dark'].sum()), 'of', int(judged.sum()))
    P.OVER, P.UNDER, P.STEP = was


def light():
    """The broad light of both arms against the two sharp shots, finished and in the merge's own light, and against every plane within 5 of the pair."""
    w, q, g = opened(), Asked(), lambda v: cv2.GaussianBlur(v, (0, 0), q.m['WIDE'])
    shots = g((q.one + q.two) / 2)
    pics = {n: codes(D1 / f'free-{n}.npy') for n in ARMS}
    said, wide = {n: q(v) for n, v in pics.items()}, {n: g(v) for n, v in pics.items()}
    let = q.m['asked'].__globals__['LIGHT'] + q.m['asked'].__globals__['SHARE'] * shots
    raw = {n: np.load(D1 / f'arm-{n}.npz')['light'] for n in ARMS}
    for n, p in FIVE.items():
        x, y, r = p[0] - AT[0], p[1] - AT[1], ROUND + 15
        s = np.s_[y - r:y + r, x - r:x + r]
        i, j = np.mgrid[-r:r, -r:r]
        at, mid = np.hypot(i, j) <= ROUND, np.hypot(i, j) <= 8
        off = {k: (np.abs(wide[k][s] - shots[s]) / let[s]).max(-1) > 1 for k in ARMS}
        print(f'\n{n}: off in light, of {int(at.sum())} px, drawing lost or not: arm 1', int((off['1'] & at).sum()), 'arm 2', int((off['2'] & at).sum()), '; counted by its light alone', *(int((said[k]['light'][s] & at).sum()) for k in ARMS))
        first = q.first[s].astype(int)
        lo, hi = first[at].min() - 5, first[at].max() + 6
        near = {k: g(np.ascontiguousarray(w.planes[int(k)][s], np.float32)) for k in range(max(lo, 0), min(hi, len(w.numbers) - 1) + 1)}
        nums = np.array(list(near))
        v = np.stack(list(near.values()))
        ok = ((nums[:, None, None] >= first - 5) & (nums[:, None, None] <= first + 6))[..., None]
        top, low = np.where(ok, v, -np.inf).max(0), np.where(ok, v, np.inf).min(0)
        pair = np.where(((nums[:, None, None] == first) | (nums[:, None, None] == first + 1))[..., None], v, 0).sum(0) / 2
        for k in ARMS:
            m = off[k] & at
            d, own = wide[k][s] - shots[s], g(raw[k][s])
            med = lambda u, m: np.round(np.median(u[m], 0), 1).tolist() if m.any() else None
            print(' arm', k, 'in the middle, 8 px round: steps from the shots, red green blue', med(d, mid), 'of', med(shots[s], mid), '| merge light, DN', med(own, mid), 'the pair', med(pair, mid), 'least and most near plane', med(low, mid), med(top, mid))
            if not m.any():
                continue
            c = np.argmax(np.abs(d) / let[s], -1)
            one = lambda u: np.take_along_axis(u, c[..., None], -1)[..., 0][m]
            a, t, b = one(own), one(top), one(low)
            print('   where off:', 'brighter', int((one(d) > 0).sum()), 'darker', int((one(d) < 0).sum()), '| most off in red, green, blue', np.bincount(c[m], minlength=3).tolist(), '| steps there', np.round(np.percentile(one(d), (10, 50, 90)), 1).tolist(), 'of', round(float(np.median(one(shots[s]))), 1),
                  '| inside the near planes', int(((a <= t * 1.02) & (a >= b * .98)).sum()), 'over all', int((a > t * 1.02).sum()), 'under all', int((a < b * .98).sum()), '; over by', round(float(np.median((a / np.maximum(t, 1))[a > t * 1.02])), 2) if (a > t * 1.02).any() else '-')
            for f, word in ((lambda u: u, ''),):
                near_is = np.abs(np.where(ok[..., 0], np.take_along_axis(v, np.broadcast_to(c[None, ..., None], (*v.shape[:3], 1)), -1)[..., 0], np.inf) - np.take_along_axis(own, c[..., None], -1)[..., 0]).argmin(0)
                print('   the nearest plane is so many from the first of the pair:', dict(zip(*(q_.tolist() for q_ in np.unique((nums[near_is] - first)[m], return_counts=True)))))


if __name__ == '__main__':
    D1.mkdir(exist_ok=True)
    {'before': before, 'tops': tops, 'fold': fold, 'first': first, 'finish': finished, 'count': count, 'price': price, 'light': light}[sys.argv[1]](*sys.argv[2:])
