"""votes.py: my own probes of slice 2's lines 1 to 4, through the program and not through the author's tests.
A window of my own making (random drawing at every size in every plane, so that no place is left to the mean of all planes), in the
form that `window` keeps, and twice more with some of its planes never in it. What a voted fold must be is what MAIN's program
makes of the window without those planes.   python -B votes.py <part>, part = make | card | real"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import hashlib, json, os, pathlib, shutil, subprocess
G = pathlib.Path('G:/strehl-work/tb-review-s3'); LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
MAIN = pathlib.Path('G:/strehl-work/help-run/bin/strehl-main-4abc586fd.exe'); MINE = pathlib.Path('G:/strehl-work/tb-build-s3/bin/strehl-v3.exe')
FROM = pathlib.Path('G:/strehl-work/tb-build-s3/home/store/531e6a02b6ae96ffe5af4cbe')
os.environ.update(BENCH_STORE=str(G / 'home'), BENCH_PROGRAM=str(MINE)); os.environ.pop('BENCH_LOCKS', None)
sys.path.insert(0, str(G / 'at-head/scripts'))
import numpy as np
sys.stdout.reconfigure(encoding='utf8')
HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
LEFT, RIGHT = (2, 3), (6, 7, 8, 9)                       # places in the row; pairs, so the half-stacks stay as they were
sha = lambda b: hashlib.sha256(b).hexdigest()


def keep(folder, head, stacks, numbers):
    folder.mkdir(parents=True, exist_ok=True); at, frames = 0, []
    with open(folder / 'planes.bin', 'wb') as f:
        for q, planes in zip(numbers, stacks):
            blocks = []
            for p in planes:
                b = p.astype('<u2').tobytes(); assert (p == p.astype('<u2')).all()
                f.write(b); blocks.append([at, 0, sha(b)]); at += len(b)
            frames.append(dict(head['frames'][0], plane=q, chunk=0, blocks=blocks))
    n = head['rect'][2] * head['rect'][3]; whole = np.zeros(12 * n, '<f4').tobytes(); (folder / 'whole.f32').write_bytes(whole)
    text = json.dumps(dict(head, frames=frames, whole_sha256=sha(whole))).encode()
    (folder / 'window.json').write_bytes(text); (folder / 'window.sha256').write_text(sha(text))


def make():
    head = json.loads((FROM / 'window.json').read_text()); w, h = head['rect'][2:]; rng = np.random.default_rng(11)
    stacks = []
    for q in range(12):
        one = []
        for s in range(12):
            a = np.full((h, w), 3000. + 60 * q)
            for step in (1, 2, 4, 8, 16, 32, 64):
                a += np.kron(rng.integers(-160, 161, (h // step + 1, w // step + 1)), np.ones((step, step)))[:h, :w]
            one.append(np.round(a))
        one.append(np.full((h, w), 4.)); stacks.append(np.array(one))
    numbers = [40 + 3 * q for q in range(12)]
    shutil.rmtree(G / 'own', ignore_errors=True)
    for name, out in (('all', ()), ('no-left', LEFT), ('no-right', RIGHT)):
        there = [q for q in range(12) if q not in out]
        keep(G / 'own' / name, head, [stacks[q] for q in there], [numbers[q] for q in there])


def quiet():
    if (LOCKS / 'quiet.flag').exists(): raise SystemExit('the quiet flag stands: nothing more is started')


import bench                                                          # noqa: E402
def run(program, window, recipe=None, rule=None, without=None, **more):
    """The bytes of a fold on the card, and its mark."""
    quiet(); w = bench.Window(window, str(program), G / 'home', 1).wide
    a = bench.fold(w, recipe, rule=rule, without=without, filled_by=w.build, **more)
    return a, sha(a.light.tobytes())[:12]


def said(what, ok, seen): print(('ok    ' if ok else 'WRONG ') + what, '|', seen, flush=True)


def card():
    all_, noleft, noright = (G / 'own' / n for n in ('all', 'no-left', 'no-right'))
    num = lambda qs: ' || '.join(f'h.plane == {40 + 3 * q}.0' for q in qs)
    both = lambda t: f'fn out(h: Here) -> bool {{ {t} }}\nfn vote(h: Here) -> f32 {{ return select(1.0, 0.0, out(h)); }}\nfn bounds(h: Here) -> vec2f {{ return vec2f(select(1.0, 0.0, out(h))); }}'
    for name, recipe in (('plain', {}), ('haze', HAZE), ('haze, join untied', {**HAZE, 'STREHL_PYRAMID_ONE_EXPOSURE': 'untied'})):
        try: today, a = run(MAIN, all_, recipe, without='gate')
        except Exception as e: print(name, 'not possible here:', str(e)[:200]); continue
        b = run(MINE, all_, recipe, without='gate')[1]; said(f'{name}: no rule, main and v3', a == b, (a, b))
        for t in ('return 1.0;', 'return 3.0 + h.weight + h.size;', 'return select(1.0, 0.0, h.plane == 41.0);'):
            f, c = run(MINE, all_, recipe, f'fn vote(h: Here) -> f32 {{ {t} }}', without='gate'); said(f'{name}: a vote of 1, {t}', a == c and f.rule['did']['weights_less'] == 0, c)
        c = run(MINE, all_, recipe, 'fn vote(h: Here) -> f32 { return select(1.0, 0.99, h.plane == 58.0 && h.size == 8.0); }', without='gate')[1]
        said(f'{name}: control, one plane at one size at 0.99', a != c, c)
        # Whole planes never there: main's program on the window without them is the judge.
        for side, folder, qs in (('left', noleft, LEFT), ('right', noright, RIGHT)):
            want, d = run(MAIN, folder, recipe, without='gate'); f, e = run(MINE, all_, recipe, both(f'return {num(qs)};'), without='gate')
            said(f'{name}: planes {qs} silenced = never there', d == e and f.rule['did']['nobody_votes'] == 0, (d, e, f.rule['did']['weights_nothing']))
            vote_only = run(MINE, all_, recipe, f'fn vote(h: Here) -> f32 {{ return select(1.0, 0.0, {num(qs)}); }}', without='gate')[1]
            near = run(MINE, all_, recipe, both(f'return ({num(qs)}) && h.size != 16.0;'), without='gate')[1]
            said('   controls: all in; not kept from the bounds; let in at 16 px alone', len({d, a, vote_only, near}) == 4, (a, vote_only, near))
            if side == 'left': L = want.light
            else: R = want.light
        # Two rules side by side: left of a line these, right of it those. Far from it each side is a fold that never had them.
        w = bench.Window(all_, str(MINE), G / 'home', 1).wide; x0, y0 = w.where(0, 0); mid = x0 + w.shape[1] // 2
        mask = np.zeros(w.shape, 'f4'); mask[:, w.shape[1] // 2:] = 1
        for how, t, more in (('h.x', f'if h.x < {mid}.0 {{ return {num(LEFT)}; }} return {num(RIGHT)};', {}),
                             ('an array', f'if field(SIDE, h) < 0.5 {{ return {num(LEFT)}; }} return {num(RIGHT)};', dict(fields={'side': mask}))):
            f = run(MINE, all_, recipe, both(t), without='gate', **more)[0].light
            col = lambda a, b: np.flatnonzero((a != b).any((0, 2)))
            wl, wr = col(f, L), col(f, R)
            said(f'{name}: side by side by {how}', wl.min() > 0 and wr.max() < f.shape[1] - 1 and wl.min() < f.shape[1] // 2 < wr.max(),
                 f'line at column {f.shape[1] // 2} of {f.shape[1]}: the left fold to the bit up to column {wl.min() - 1}, the right one from {wr.max() + 1} on')
        # Votes that are one power of two for all planes change no quotient; without the haze switch that is today's to the bit.
        t = 'return exp2(-1.0 - (floor(h.x / 16.0) + floor(h.y / 48.0)) % 5.0);'
        c = run(MINE, all_, recipe, f'fn vote(h: Here) -> f32 {{ {t} }}', without='gate')[1]
        print('      ', name, ': one power of two for all planes', 'the same bytes' if c == a else 'other bytes', '(no haze switch: must be the same)')


def twin():
    """Soft votes by h.x, h.y, h.size, h.plane and an array, on my own numbers: the bench's numpy merge gives the planes' weights, the shares are mine."""
    from bench.replay import Merge
    w = bench.Window(G / 'own/all', str(MINE), G / 'home', 1).wide; x0, y0 = w.where(0, 0); rng = np.random.default_rng(3)
    arr = np.kron(rng.random((w.shape[0] // 10 + 1, w.shape[1] // 10 + 1)), np.ones((10, 10)))[:w.shape[0], :w.shape[1]].astype('f4')
    text = '''fn vote(h: Here) -> f32 {
        let wave = 0.5 + 0.5 * sin(0.05 * h.x + 0.031 * h.y + h.plane + 0.2 * h.size);
        return wave * field(A, h) + 0.1;
    }'''
    m = Merge(w, {}); k90 = -w.turn
    rows, cols = np.indices(w.shape); X, Y, A = (np.rot90(a, k90) for a in (x0 + cols, y0 + rows, arr))
    def shares(off):
        out = {}
        for k in range(m.bands + 1):
            # A weight stands in the middle of its four sites, half a pixel from the first: told in pixels, the array read at the nearest above.
            r, c = np.arange(m.shapes[k][0]) * (2 << k), np.arange(m.shapes[k][1]) * (2 << k)
            r, c = np.minimum(r, X.shape[0] - 2), np.minimum(c, X.shape[1] - 2)
            x = (X[np.ix_(r, c)] + X[np.ix_(r + 1, c + 1)]) / 2; y = (Y[np.ix_(r, c)] + Y[np.ix_(r + 1, c + 1)]) / 2
            a = arr[np.clip(np.floor(y + .5).astype(int) - y0 + off, 0, arr.shape[0] - 1), np.clip(np.floor(x + .5).astype(int) - x0, 0, arr.shape[1] - 1)]
            out[k] = lambda q, k=k, x=x, y=y, a=a: m.weights[k][q] * np.clip((.5 + .5 * np.sin(.05 * x + .031 * y + w.numbers[q] + .2 * (2 << k))) * a + .1, 0, 1)
        return out
    f = bench.fold(w, {}, rule=text, fields={'a': arr}, filled_by=w.build); today = bench.fold(w, {}, filled_by=w.build)
    def light(sh):
        lv = m.merged(sh) if sh else {k: v for k, v in enumerate(m.levels)}
        flat = np.clip(m.total([lv[k] for k in range(m.bands + 1)]), m.low, m.high)
        return w._stand(bench._picture(w, flat))
    for name, a, b in (('no rule', today.light, light(None)), ('the vote', f.light, light(shares(0))), ('control: array 2 px off', f.light, light(shares(2))), ('control: no vote', f.light, today.light)):
        d = np.abs(a.astype('f8') - b); print(f'twin, {name}: 99 % within {np.quantile(d, .99):.4f} DN, all within {d.max():.4f}', flush=True)


def real():
    """No rule, and a vote of 1, against main's own program on the kept scarab; what h.detail says where a plane has a weight."""
    folder = pathlib.Path('G:/strehl-work/tb3-window/store3/scarab')
    for name, recipe in (('defaults', None), ('haze', HAZE)):
        a, b = run(MAIN, folder, recipe)[1], run(MINE, folder, recipe)[1]; c = run(MINE, folder, recipe, 'fn vote(h: Here) -> f32 { return 1.0; }')[1]
        said(f'scarab, {name}: main, v3, v3 with a vote of 1', a == b == c, (a, b, c))
    for size in (4, 8, 16, 32, 64, 128):
        t = f'fn vote(h: Here) -> f32 {{ return select(1.0, 0.0, h.size == {size}.0 && h.weight > 0.0 && h.detail < 2.0); }}'
        f, c = run(MINE, folder, None, t); print(f'    at {size} px, planes with a weight and a detail under 2: {f.rule["did"]["weights_less"]:.2e} of all weights')


{'make': make, 'card': card, 'twin': twin, 'real': real}[sys.argv[1]]()
