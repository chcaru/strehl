"""The review's own measurements on real masters. One ticket for all that is named in a call.

    BENCH_PROGRAM=.. BENCH_STORE=<folder of your own with stacks.json> BENCH_LOCKS=.. python heavy.py crops which black edge

crops   12 places by the review's own random numbers, two subjects, against files that this script has written itself
which   the look against what the desktop's presets write: sizes, sharpening, Display P3
black   what goes black without a word, on five subjects, by threshold
edge    check 1c again: the line "one pixel aside" on every place, and what the pinned edge costs in clipped colour
"""
import contextlib, io, json, os, pathlib, shutil, sys

os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
os.environ['OPENCV_IO_MAX_IMAGE_PIXELS'] = str(2 ** 31)
import cv2
import numpy as np
import tifffile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'scripts'))
from bench import pace
from bench.photograph import home
from bench.picture import develop, look, stack

FIVE = ('green-scarab', 'black-jewel-beetle', 'cyphogastra-crossed', 'cyphogastra-night', 'dragonfly')
WORK = home() / 'review'
WORK.mkdir(exist_ok=True)


def quiet(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        r = f(*a, **k)
    return r, out.getvalue()


def read(path):
    return cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_UNCHANGED)[..., ::-1]


def export(S, name, recipe, *extra, master=None, limit=None, seed=True, end='.tiff'):
    """`strehl develop`, typed here; the file as it lies."""
    out, r = WORK / (name + end), WORK / f'{name}.json'
    out.unlink(missing_ok=True)
    r.write_text(json.dumps(recipe), 'utf-8')
    env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')} | {'LOCALAPPDATA': str(WORK)}
    if limit:
        env['STREHL_COLOUR_LIMIT'] = ','.join(f'{k}={v}' for k, v in limit.items())
    pace.run([os.environ['BENCH_PROGRAM'], 'develop', master or S.master, '--recipe', r, *(['--seed-ground-key'] if seed else []),
              '--out', out, *extra], env, WORK / f'{name}.log', heavy=f'review {name}')
    return out


def own(S):
    return dict(S.settings)


def bare(S):
    r = dict(S.settings) | {'ground_key_seeded': True}
    r.pop('backdrop', None)
    return r


def crops():
    r = np.random.default_rng(90210)
    for name in ('green-scarab', 'cyphogastra-night'):
        S, _ = quiet(stack, name)
        W, H = S.size
        p = develop(S)
        shutil.rmtree(p.folder, ignore_errors=True)             # a crop, and not a piece of a whole
        file = np.rot90(read(export(S, f'crops-{name}', own(S))), S.turn)
        lit = file[::16, ::16].max(2) > 3 * 257
        ys, xs = np.nonzero(lit)
        at = [(int(xs[i] * 16), int(ys[i] * 16)) for i in r.integers(len(ys), size=9)] + \
             [(int(r.integers(W)), int(r.integers(H))) for _ in range(3)]
        differ = aside = darker = 0
        off = develop(S, {'exposure': S.settings.get('global', {}).get('exposure', 0) + .01})
        for x, y in at:
            a = quiet(look, S, at=(x, y), size=400)[0].arrays[0][0]
            b = quiet(look, off, at=(x, y), size=400)[0].arrays[0][0]
            x0, y0 = min(max(x - 200, 0), W - 400), min(max(y - 200, 0), H - 400)
            f = file[y0:y0 + 400, x0:x0 + 400]
            g = file[y0:y0 + 400, x0 + 1:x0 + 401] if x0 + 401 <= W else file[y0:y0 + 400, x0 - 1:x0 + 399]
            differ += int((a != f).sum()); aside += bool((a != g).any()); darker += bool((b != f).any())
        print(f'crops {name}: {differ} of {12 * 480000} values differ; one pixel aside {aside} of 12 places differ; '
              f'0.01 stops lighter {darker} of 12', flush=True)


def which():
    S, _ = quiet(stack, 'green-scarab')
    h, said = quiet(look, S, at='whole')
    a = np.asarray(h.arrays[0][0]).astype(np.float32) / 257
    H, W = a.shape[:2]
    print(f'which: a look at the whole is {W} x {H} and is called {h.kinds}', flush=True)
    long = max(W, H)
    f = np.rot90(read(export(S, 'which-size', own(S), '--long-edge', long)), S.turn).astype(np.float32) / 257
    h2, w2 = min(H, f.shape[0]), min(W, f.shape[1])
    d = np.abs(a[:h2, :w2] - f[:h2, :w2]).max(2)
    on = f[:h2, :w2].max(2) > 8
    print(f'  against the export at that long edge ({f.shape[1]} x {f.shape[0]}): on the subject {np.median(d[on]):.1f} of 255 at the '
          f'middle, {np.percentile(d[on], 95):.1f} at the 95th, {d.max():.0f} at most; {100 * (d[on] > 1).mean():.0f} % of its pixels over 1',
          flush=True)
    sizes = {}
    for tag, extra in (('2560 px', ['--long-edge', 2560]), ('2560 px, sharpened as the desktop begins', ['--long-edge', 2560, '--sharpen-amount', '0.5'])):
        sizes[tag] = np.rot90(read(export(S, 'which-' + str(len(sizes)), own(S), *extra)), S.turn).astype(np.float32) / 257
    p, q = sizes.values()
    on = p.max(2) > 8
    d = np.abs(p - q).max(2)
    print(f'  2560 px with against without sharpening 0.5: {np.median(d[on]):.1f} at the middle, {np.percentile(d[on], 95):.1f} at the 95th of 100')
    full = develop(S).whole()
    x, y = 3168, 4752
    crop = quiet(look, S, at=(x, y), size=400)[0].arrays[0][0]
    small = p[round(y * 2560 / 9504) - 54:round(y * 2560 / 9504) + 54, round(x * 2560 / 9504) - 54:round(x * 2560 / 9504) + 54]
    sheet = [np.asarray(crop, np.float32) / 257, *(cv2.resize(s[round(y * 2560 / 9504) - 54:round(y * 2560 / 9504) + 54,
             round(x * 2560 / 9504) - 54:round(x * 2560 / 9504) + 54], (400, 400), interpolation=cv2.INTER_NEAREST) for s in (p, q))]
    cv2.imwrite(str(WORK / 'which.png'), np.hstack(sheet).round().astype(np.uint8)[..., ::-1])
    p3 = np.rot90(read(export(S, 'which-p3', own(S), '--color-space', 'display-p3')), S.turn)
    # the P3 file, turned into linear sRGB: how much of it no sRGB look can show
    m = np.array([[1.2249402, -0.2249402, 0], [-0.0420570, 1.0420570, 0], [-0.0196376, -0.0786361, 1.0982736]], np.float32)
    v = p3[::3, ::3].astype(np.float32) / 65535
    lin = np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4) @ m.T
    s = np.asarray(full[::3, ::3]).astype(np.float32) / 65535
    on = v.max(2) > 8 / 255
    out = (lin < -.002).any(2) | (lin > 1.002).any(2)
    back = np.clip(lin, 0, 1)
    back = np.where(back <= .0031308, back * 12.92, 1.055 * back ** (1 / 2.4) - .055)
    d = 255 * np.abs(back - s).max(2)
    print(f'  Display P3 (the desktop\'s preset Print): {100 * out[on].mean():.1f} % of the subject holds colour outside sRGB; brought back '
          f'it differs from the look by {np.median(d[on]):.1f} at the middle, {np.percentile(d[on], 95):.1f} at the 95th', flush=True)


def black():
    for name in FIVE:
        S, _ = quiet(stack, name)
        h, said = quiet(look, S, at='whole')
        shown = np.asarray(develop(S).whole()).max(2)
        shot = np.rot90(read(export(S, f'black-{name}', bare(S))), S.turn).max(2)
        key = develop(S).recipe().get('backdrop') or {}
        H, W = (v // 16 * 16 for v in shot.shape)
        gone = shown[:H, :W] <= 2 * 257
        mean = lambda v: v[:H, :W].reshape(H // 16, 16, W // 16, 16).mean((1, 3))
        light, dark = mean(shot) / 257, mean(shown) / 257
        words = []
        for at in (4, 8, 12, 16, 24, 32):
            b = (light >= at) & (dark <= 2)
            words.append(f'{at}: {int(b.sum())}')
        lit = int((shot[:H, :W] >= 8 * 257).sum())
        lost = (shot[:H, :W] >= 8 * 257) & gone
        half = lost.reshape(H // 16, 16, W // 16, 16).sum((1, 3))
        big = half[:H // 64 * 4, :W // 64 * 4].reshape(H // 64, 4, W // 64, 4).sum((1, 3))
        whole = (shot[:H, :W] >= 8 * 257).reshape(H // 16, 16, W // 16, 16).sum((1, 3))[:H // 64 * 4, :W // 64 * 4] \
            .reshape(H // 64, 4, W // 64, 4).sum((1, 3))
        bad = (big * 2 >= whole) & (whole >= 64 * 64 // 4)
        print(f'black {name}: key {key.get("key")}, threshold {key.get("threshold")}; blocks of 16 px at 2 or less whose light as shot is at least ... '
              f'of 255: {", ".join(words)}. Pixels of 8 or more: {lit}, of them black {int(lost.sum())} ({100 * lost.sum() / max(1, lit):.3f} %). '
              f'Places of 64 px with a quarter or more lit and half of that gone: {int(bad.sum())}. The look: '
              + ('says BLACK' if 'BLACK WHERE' in said else 'says nothing'), flush=True)
        np.savez_compressed(WORK / f'black-{name}.npz', light=light.astype(np.float32), dark=dark.astype(np.float32), lost=half.astype(np.int16))
        order = np.argsort(-big, axis=None)[:6]
        print('    most lost at', '; '.join(f'{int(i % big.shape[1]) * 64 + 32}, {int(i // big.shape[1]) * 64 + 32} ({int(big.flat[i])} px)' for i in order), flush=True)


def deeper(p):
    usual = p.once('usual', np.median)
    return p.light * np.clip(p.light / usual, .25, 1) ** .5


def warmer(p):
    g = p.light.mean(2, keepdims=True)
    return (g + (p.light - g) * 1.25) * np.array([1.15, 1, .8], np.float32)


def edge():
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
    import checks as lane                                       # its own places, its own functions, its own comparison
    S = lane.opened('green-scarab')
    places = lane.spots(S)
    plain = develop(S)
    settled, limit = {k: v for k, v in plain.recipe().items() if k != 'relief'}, plain._known()['limit']
    print('edge: of the untouched master', limit, {k: float(np.frombuffer(bytes.fromhex(v), '>f4')[0]) for k, v in limit.items()}, flush=True)
    for f in (lane.deeper, lane.warmer):
        crops, kinds = lane.eye(lane.no_whole(develop(f)), places)
        changed = WORK / f'{f.__name__}-master.tiff'
        shutil.copyfile(S.master, changed)
        code = develop(f).code

        class P:
            light = np.array(np.rot90(tifffile.memmap(S.master, mode='r'), S.turn))
            once = staticmethod(code.once)
        a = tifffile.memmap(changed, mode='r+')
        a[:] = np.rot90(f(P), -S.turn)
        a.flush()
        del a
        for tag, given in (('pinned', limit), ('its own', None)):
            file = np.rot90(read(export(S, f'edge-{f.__name__}-{tag.replace(" ", "-")}', settled, master=changed, limit=given, seed=False)), S.turn)
            n, v = lane.compare(file, places, crops)
            aside, _ = lane.compare(file, places, crops, dx=1)
            dull = [not lane.there(file, q, c).any() for q, c in zip(places, crops)]
            same_when_dull = sum(np.array_equal(lane.there(file, q, c, 1), c) for q, c, z in zip(places, crops, dull) if z)
            on = file[::4, ::4].max(2) > 8 * 257
            low = (file[::4, ::4].min(2) == 0)[on].mean()
            print(f'  {f.__name__}, edge {tag}: {n} places and {v} values differ; one pixel aside {aside} differ, {24 - sum(dull)} are not wholly '
                  f'black, {same_when_dull} of the {sum(dull)} black ones are the same aside; a channel stands at 0 in {100 * low:.2f} % of the subject',
                  flush=True)
        changed.unlink()


if __name__ == '__main__':
    with pace.held('review ' + ' '.join(sys.argv[1:])):
        for name in sys.argv[1:]:
            globals()[name]()
