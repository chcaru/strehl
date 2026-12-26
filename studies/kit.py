"""What every study's program needs: its arguments, the photograph's files, a page to draw on, and an honest end.

    import pathlib, sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
    import kit
    G = kit.given(__file__, lines=1, lift=8.6)       # the files that study.toml names, and this program's own numbers
    P = kit.picture(G.master, G.turn, px=2400)       # linear light for a screen, upright, 2,400 px at the longer side
    kit.done(G, 'computed lines over captured light', 'lines.jpg')

A file is read, and never written. What the photograph lacks is said by `lacks('...')`, which ends the program with the
number 3: the runner turns that into a sentence and not into an error.
"""
import argparse
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import threading
import time
import tomllib

for _name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(_name, '4')
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402

cv2.setNumThreads(4)
SCRIPTS = pathlib.Path(os.environ.get('STREHL_SCRIPTS') or pathlib.Path(__file__).resolve().parents[1] / 'scripts')      # the bench
MOST, LEAST = 6., 8.                                  # GB: what a program may hold, and what must stay free on the PC
LACKS, LATER = 3, 4                                   # what a program ends with: the photograph lacks something, this PC lacks the memory
NOTES = {}                                            # what this file found on the way and `done` has to say
INK, DIM, HAIR, AMBER = (230, 226, 214), (150, 148, 142), (96, 95, 92), (232, 156, 44)
# Camera to screen for a kept window without its master: fitted on one beetle, on the one camera this was made with.
CAMERA = np.array([[2.0375e-4, -5.3227e-5, -3.242e-5], [-2.6789e-5, 1.3970e-4, -2.3916e-5], [-3.4526e-5, -9.4305e-5, 2.8784e-4]],
                  np.float32)
WORDS = {k: f"{v['what']} ({v['gives']})" for k, v in tomllib.loads(          # what a card may ask for: one list for all
    (pathlib.Path(__file__).resolve().parent / 'words.toml').read_text('utf-8')).items()}


class Lacks(ValueError):
    """What this photograph does not have, in a sentence."""


def lacks(words):
    raise Lacks(words)


def _hook(kind, why, where):
    if issubclass(kind, Lacks):
        print(f'LACKS: {why}', flush=True)
        os._exit(LACKS)
    sys.__excepthook__(kind, why, where)


def card(file):
    return tomllib.loads((pathlib.Path(file).resolve().parent / 'study.toml').read_text('utf-8'))


def given(file, words=None, **numbers):
    """The arguments of the program `file`: one for each file that its card names, `--turn`, `--out`, and its own numbers."""
    sys.excepthook = _hook
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors='replace')
    c = card(file)
    needs = c.get('needs', {})
    p = argparse.ArgumentParser(description=c.get('answers'), epilog='Its card and its README say more.')
    for name in needs.get('files', []) + needs.get('helps', []):
        more = {'nargs': '+'} if name == 'versions' else {}
        p.add_argument('--' + name.replace('_', '-'), required=name in needs.get('files', []), help=WORDS[name].replace('%', '%%'), **more)
    p.add_argument('--turn', type=int, default=1, help='quarter turns to the left that stand a file of the merge upright')
    p.add_argument('--out', required=True, help='a folder for what is made: new files, nothing is written over')
    for name, value in numbers.items():
        kind = {'type': type(value)} if not isinstance(value, bool) else {'type': lambda s: s.lower() in ('1', 'true', 'yes')}
        p.add_argument('--' + name.replace('_', '-'), default=value, help=f'{value!r} if nothing is said', **kind)
    G = p.parse_args(words)
    if getattr(G, 'lens_at', 'last') not in ('first', 'last'):
        p.error("--lens-at is first or last: which plane of the stack is the one nearest to the lens?")
    G.card, G.name = c, pathlib.Path(file).resolve().parent.name
    NOTES['outline'] = 'outline' in vars(G)
    G.out = pathlib.Path(G.out)
    if (SCRIPTS / 'bench/closed.py').is_file():             # a program that is started by hand asks too: no capture, no library
        about = importlib.util.spec_from_file_location('closed', SCRIPTS / 'bench/closed.py')
        closed = importlib.util.module_from_spec(about)
        about.loader.exec_module(closed)
        try:
            closed.refuse(G.out)
        except closed.Closed as why:
            sys.exit(f'REFUSED: {why}')
    G.out.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=_guard, daemon=True).start()
    return G


def _held():
    """(GB in use now, the most so far) of this program, both as promised by the PC."""
    import psutil
    m = psutil.Process().memory_info()
    return getattr(m, 'private', m.rss) / 2 ** 30, getattr(m, 'peak_pagefile', m.rss) / 2 ** 30


def _guard():
    """Ends this program before it takes the memory of the PC: over MOST GB of its own, or under LEAST left for all others."""
    import psutil
    while True:
        held, free = _held()[0], psutil.virtual_memory().available / 2 ** 30
        if held > MOST or free < LEAST and held > 1:
            print(f'LATER: it needs more memory than this PC can give now: it held {held:.1f} GB, and {free:.1f} GB were free. '
                  'A smaller window or a smaller side takes less', flush=True)
            os._exit(LATER)
        time.sleep(.25)


def new(G, name):
    """A file name in the folder for what is made. One that is there already is never written over."""
    file = G.out / name
    if file.exists():
        raise FileExistsError(f'{file} is there already: name a new folder with --out')
    return file


# --- light ------------------------------------------------------------------------------------------------------------

def decode(v):
    v = np.asarray(v, np.float32)
    return np.where(v <= .04045, v / 12.92, ((np.maximum(v, 0) + .055) / 1.055) ** 2.4).astype(np.float32)


def encode(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055).astype(np.float32)


def u8(v):
    """Linear light as the bytes of a screen."""
    return (encode(v) * 255 + .5).astype(np.uint8)


def soft(a, r):
    return cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), float(r))


def ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def level(light):
    return light @ np.array([.2126, .7152, .0722], np.float32)


# --- the photograph's files -------------------------------------------------------------------------------------------

class Picture:
    """`light`: linear, 1.0 the white of the screen, upright, [i, j, red green blue]. `step`: pixels of the full picture to one
    of these. `size`: width and height of the full picture. `is_master`: it came from the merge and was toned here to be seen."""

    def __init__(self, light, step, size, is_master):
        self.light, self.step, self.size, self.is_master = light, step, size, is_master


def _open(file):
    """(the pixels, is it a master of the merge?). A TIFF that lies whole on disk is read from there."""
    import tifffile
    file = pathlib.Path(file)
    if not file.is_file():
        lacks(f'there is no file {file.name}')
    if file.suffix.lower() == '.npy':
        a, master = np.load(file, mmap_mode='r', allow_pickle=False), False
    elif file.suffix.lower() in ('.tif', '.tiff'):
        with tifffile.TiffFile(file) as t:
            tag = t.pages[0].tags.get('ImageDescription')
            master = bool(tag) and str(tag.value).startswith('Strehl scene-linear master')
        try:
            a = tifffile.memmap(file, mode='r')
        except ValueError:
            a = tifffile.imread(file)
    else:
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = None
        with Image.open(file) as im:
            a, master = np.asarray(im.convert('RGB')), False
    if a.ndim != 3 or a.shape[2] < 3:
        lacks(f'{file.name} is no picture in three colours')
    return a[..., :3], master or a.dtype.kind == 'f'


def picture(file, turn=1, px=2400, at=None, tone=True):
    """A picture, upright, in linear light. `px` is the longer side that is wanted; `at` = (x, y, w, h) reads one place of the
    full picture at full size instead. A master of the merge is toned: its 98th part in a hundred is brought near white; `tone=False` leaves its light alone."""
    a, master = _open(file)
    turn = turn % 4 if master else 0                                       # a finished picture stands upright as it lies
    size = a.shape[1::-1] if turn % 2 == 0 else a.shape[:2]
    if at is None:
        n = max(1, int(np.ceil(max(a.shape[:2]) / px)))
        h, w = a.shape[0] // n * n, a.shape[1] // n * n
        out = np.empty((h // n, w // n, 3), np.float32)
        for y in range(0, h, 64 * n):                                      # in strips: never the whole picture as floats
            out[y // n:(y + 64 * n) // n] = cv2.resize(_linear(a[y:y + 64 * n, :w]), (w // n, min(64 * n, h - y) // n),
                                                       interpolation=cv2.INTER_AREA)
        light, step = np.ascontiguousarray(np.rot90(out, turn)), n
    else:
        x, y, w, h = (int(round(v)) for v in at)
        x, y = min(max(x, 0), max(size[0] - w, 0)), min(max(y, 0), max(size[1] - h, 0))
        W, H = size
        x0, y0, w0, h0 = [(x, y, w, h), (H - y - h, x, h, w), (W - x - w, H - y - h, w, h), (y, W - x - w, h, w)][turn]
        light, step = np.ascontiguousarray(np.rot90(_linear(a[y0:y0 + h0, x0:x0 + w0]), turn)), 1
    if master and tone:
        light = _toned(light, a)
    return Picture(light, step, tuple(int(v) for v in size), master)


def _linear(a):
    a = np.asarray(a)
    return a.astype(np.float32) if a.dtype.kind == 'f' else decode(a.astype(np.float32) / np.iinfo(a.dtype).max)


def _toned(light, whole):
    q = np.asarray(whole[::16, ::16], np.float32)
    ground = np.median(q[level(q) <= np.percentile(level(q), 25)], 0)
    top = max(float(np.percentile(level(q), 98)), 1e-6)
    v = np.maximum(light - ground * 1.6, 0) * (1.6 / top)
    n = v.max(-1, keepdims=True)
    return v * (1 - np.exp(-n)) / np.maximum(n, 1e-6)


def animal(P, outline=None, what='the animal'):
    """Where the animal is, 0 to 1, for a picture on a dark ground; or `outline`, a file that is white there."""
    way = ', or --outline' if NOTES.get('outline') and what == 'the animal' else ''
    h, w = P.light.shape[:2]
    if outline:
        a = np.asarray(_grey(outline), np.float32)
        return cv2.resize(a / max(float(a.max()), 1e-6), (w, h), interpolation=cv2.INTER_AREA)
    v = encode(P.light.max(-1))
    rim = np.concatenate([v[:h // 60].ravel(), v[-(h // 60):].ravel(), v[:, :w // 60].ravel(), v[:, -(w // 60):].ravel()])
    dark = float(np.percentile(rim, 60))
    if dark > .2:
        lacks(f'it needs a dark ground round {what}{way}: here the rim of the picture is light')
    from scipy import ndimage
    r = max(1., min(h, w) / 900)
    grain = soft(np.abs(v - soft(v, 2 * r)), 6 * r)                          # a haze on the ground has light and no detail
    m = (soft(v, r) > max(dark * 1.8, .035)) & ((grain > .008) | (soft(v, 2 * r) > .3))
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((int(6 * r) | 1,) * 2, np.uint8)) > 0
    m = ndimage.binary_fill_holes(m)
    lab, n = ndimage.label(m)
    if not n:
        lacks(f'it needs {what} on a dark ground{way}: nothing here is brighter than the rim of the picture')
    count = np.bincount(lab.ravel())[1:]
    keep = np.flatnonzero(count > .02 * count.max()) + 1                    # legs that a dark joint parts from the body stay
    m = np.isin(lab, keep)
    if not .02 < m.mean() < .92:
        lacks(f'it needs {what} on a dark ground{way}: what is brighter than the ground fills {100 * m.mean():.0f} % here')
    return soft(m, r)


def second(P, A, plain, crossed, turn=1):
    """Matte light and mirror light, from a plain pass and one under crossed polarisers: (matte, mirror, numbers). `P` and `A` are
    the plain picture as kit.picture gives it and its animal; the light itself is read again from the files, untoned.

    The second pass is laid on the first by its own detail. Plain light is mirror light and matte light; the crossed pass holds the
    matte light alone, a little darker. How much darker is taken where the animal shines least, and that is a guess."""
    H, X = (picture(f, turn, px=max(P.size) / P.step, tone=False) for f in (plain, crossed))
    if X.size != P.size:
        lacks('it needs two passes of one size, uncropped: these two are different pictures')
    H, X = H.light, X.light
    h, w = X.shape[:2]
    q = max(max(h, w) / 1500, 1)
    fine = []
    for v in (H, X):
        v = cv2.resize(level(v), (int(w / q), int(h / q)), interpolation=cv2.INTER_AREA)
        v = np.log(v / max(float(np.median(v)), 1e-7) + 4)
        v = soft(v, 1.5) - soft(v, 12)
        fine.append((v / (np.sqrt(soft(v * v, 25)) + .02)).astype(np.float32))
    mask = cv2.erode((cv2.resize(A, fine[0].shape[::-1]) > .5).astype(np.uint8), np.ones((9, 9), np.uint8))
    M = np.float32([[1, 0, 0], [0, 1, 0]])
    try:
        alike, M = cv2.findTransformECC(fine[0], fine[1], M, cv2.MOTION_AFFINE, (3, 200, 1e-6), mask, 5)
    except cv2.error:
        alike = 0
    if alike < .25 or np.abs(M[:, :2] - np.eye(2)).max() > .02:
        lacks(f'it needs a second pass of the same animal in the same place: these two agree in only {100 * max(alike, 0):.0f} parts of 100')
    M[:, 2] *= q
    moved = float(np.hypot(*((M[:, :2] - np.eye(2)) @ [w / 2, h / 2] + M[:, 2]))) * P.step          # at the middle of the picture
    X = np.stack([cv2.warpAffine(X[..., c], M, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP) for c in range(3)], -1)
    floor = [np.array([np.median(v[..., c][A < .02][::7]) if (A < .02).sum() > 999 else 0 for c in range(3)], np.float32) for v in (H, X)]
    H -= floor[0]
    X -= floor[1]
    small = [cv2.resize(soft(v, 4), (w // 8, h // 8), interpolation=cv2.INTER_AREA)[cv2.resize(A, (w // 8, h // 8)) > .97] for v in (H, X)]
    lit = small[1].max(-1) > np.percentile(small[1].max(-1), 40)
    part = small[0][lit] / np.maximum(small[1][lit], 1e-6)
    spread = np.percentile(part[:, 1], 90) / max(np.percentile(part[:, 1], 10), 1e-6)
    if spread < 1.6:
        lacks('it needs a second pass under another kind of light: these two are lit alike, so nothing parts shine from skin')
    k = np.percentile(part, 4, axis=0).astype(np.float32)
    X = np.maximum(X * k, 0, out=X)
    H -= X
    return X, np.maximum(H, 0, out=H), {'the_passes_agree': float(alike), 'moved_by_pixels': moved,
                                     'plain_light_over_crossed_on_matte_skin': [round(float(v), 2) for v in k],
                                     'times_more_shine_at_the_brightest_tenth': float(spread)}


def _grey(file):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    if pathlib.Path(file).suffix.lower() == '.npy':
        return np.load(file, mmap_mode='r', allow_pickle=False)
    with Image.open(file) as im:
        return np.asarray(im.convert('L'))


def depth(file, turn, P=None):
    """(plane of focus, how sure) for each cell of the merge's depth map, upright. With `P`, refused when it is of another
    picture: a depth map covers the whole master, so a picture that was cropped or turned afterwards does not fit it."""
    import tifffile
    if not pathlib.Path(file).is_file():
        lacks(f'there is no file {pathlib.Path(file).name}')
    with tifffile.TiffFile(file) as t:
        pages = [np.rot90(p.asarray(), turn).astype(np.float32) for p in t.pages[:2]]
    if pages[0].ndim != 2:
        lacks('the depth map has colours: it wants the numbers, *.depth.tif, and not the picture of them')
    d, c = pages if len(pages) == 2 else (pages[0], np.ones_like(pages[0]))
    if np.ptp(d) < 4:
        lacks(f'its depth map spans {np.ptp(d):.0f} planes, and with fewer than four there is no height to show')
    if P is not None:
        cell = P.size[0] / d.shape[1], P.size[1] / d.shape[0]
        if abs(cell[0] / cell[1] - 1) > .02 or abs(cell[0] - round(cell[0])) > .1:
            lacks(f'its depth map does not lie on this picture. Either the picture was cropped after the merge: then it wants the master itself, '
                  f'or a finished picture of the whole frame. Or the camera was held another way than turn={turn} says: turn=0 is a level one')
    return np.nan_to_num(d), np.nan_to_num(c)


def height(d, c, mask, shape, rough=1.6):
    """A smooth plane of focus for each pixel of `shape` out of the cells: wild cells left out, unsure ones filled from beside."""
    from numpy.lib.stride_tricks import sliding_window_view
    inside = cv2.resize(mask, d.shape[::-1], interpolation=cv2.INTER_AREA) > .6
    if inside.sum() < 200:
        lacks('too little of the animal lies under its depth map')
    core = cv2.erode(inside.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    sure = np.where(core, np.minimum(c / max(float(np.percentile(c[inside], 70)), 1e-6), 1) + .02, np.where(inside, .02, 0))
    r = 3
    D, W = (sliding_window_view(np.pad(a, r, m), (2 * r + 1,) * 2)[inside].reshape(-1, (2 * r + 1) ** 2)
            for a, m in ((d, 'edge'), (sure, 'constant')))
    o = np.argsort(D, 1)
    total = np.cumsum(np.take_along_axis(W, o, 1), 1)
    mid = np.take_along_axis(D, np.take_along_axis(o, (total < total[:, -1:] / 2).sum(1)[:, None].clip(0, D.shape[1] - 1), 1), 1)[:, 0]
    near = d.copy()
    near[inside] = mid
    w = np.where(np.abs(d - near) > max(4, .03 * np.ptp(d[inside])), 0, sure).astype(np.float32)
    out = None
    for s in (24, 6, 3, rough):
        n = soft(w, s)
        e, k = soft(w * d, s) / np.maximum(n, 1e-6), n / (n + .02)
        out = np.where(n > 1e-5, e, np.median(d[inside])).astype(np.float32) if out is None else out * (1 - k) + e * k
    D = cv2.resize(out, shape[::-1], interpolation=cv2.INTER_CUBIC)
    return soft(D, .75 * shape[1] / d.shape[1])


def nearer(D, lens_at):
    """The plane of focus counted so that more is nearer to the lens. Plane 0 is the first of the stack; `lens_at` says which end is near."""
    return D if lens_at == 'last' else -D


def length(mask, thin=.35):
    """(the length of the animal's body in pixels, however it lies): what is thin, as legs and feelers, does not count."""
    s = 900 / max(mask.shape)
    small = np.pad((cv2.resize(np.asarray(mask, np.float32), None, fx=s, fy=s, interpolation=cv2.INTER_AREA) > .5).astype(np.uint8), 2)
    r = thin * float(cv2.distanceTransform(small, cv2.DIST_L2, 5).max())
    thick = cv2.distanceTransform((cv2.distanceTransform(small, cv2.DIST_L2, 5) <= r).astype(np.uint8), cv2.DIST_L2, 5) <= r
    ys, xs = np.nonzero(thick & (small > 0))
    return max(cv2.minAreaRect(np.c_[xs, ys].astype(np.float32))[1]) / s


def places(file, names, what='places'):
    """The named places of this animal. A name that is missing is said, and never guessed."""
    if not file or not pathlib.Path(file).is_file():
        lacks(f"it needs places on this animal, named by somebody who looks: {', '.join(names)}. {WORDS['places']}")
    got = json.loads(pathlib.Path(file).read_text('utf-8'))
    out = {k: np.array(v, float) for k, v in got.items() if not isinstance(v, (str, dict))}
    missing = [n for n in names if n not in out]
    if missing:
        lacks(f"its {what} do not name {', '.join(missing)}")
    return out


class Planes:
    """A kept window of the bench, with its border. `light(k)`: plane k at half size, linear, for a screen; `counts(k)` the same in
    sensor steps above black, in the camera's own colours; `whole` the merge there, in light. `numbers` the planes' places in the stack."""

    def __init__(self, folder, turn=1, master=None, least=2):
        sys.path.insert(0, str(SCRIPTS))
        from bench import Window
        if not (pathlib.Path(folder) / 'window.json').is_file():
            lacks('it needs a kept window, every plane of one place: window(...) of the bench makes one')
        self.w = Window(folder, turn=turn).wide
        self.numbers, self.white = self.w.numbers, float(self.w.about['white'] - self.w.about['black'])
        if len(self.numbers) < least:
            lacks(f'it needs {least} planes at least, and this window holds {len(self.numbers)}')
        self.merge = self._half(self.w.whole)
        self.shape = self.merge.shape[:2]
        NOTES['numbers'] = {'colours': "borrowed from another camera's: no master of the merge was given"}
        self.camera = self._fit(master, turn) if master else CAMERA
        self.whole = self.seen(self.merge)

    def __len__(self):
        return len(self.numbers)

    def _half(self, a):
        if a.ndim == 2:
            lacks('it needs three colours at each pixel, and this stack has one shot a plane. A capture with pixel shift, four shots a plane, has them')
        h, w = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
        return cv2.resize(np.asarray(a[:h, :w], np.float32), (w // 2, h // 2), interpolation=cv2.INTER_AREA)

    def counts(self, k):
        return self._half(self.w.planes[k])

    def seen(self, counts):
        return np.maximum(counts @ self.camera.T if self.camera.shape == (3, 3) else counts, 0)

    def light(self, k):
        return self.seen(self.counts(k))

    def _fit(self, master, turn):
        x, y = self.w.where(0, 0)
        h, w = self.w.shape
        a, is_master = _open(master)
        if not is_master:
            return CAMERA
        full = np.asarray(np.rot90(a, turn)[y:y + h // 2 * 2, x:x + w // 2 * 2], np.float32)
        full = cv2.resize(full, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
        A, B = soft(self.merge, 4)[::4, ::4].reshape(-1, 3), soft(full, 4)[::4, ::4].reshape(-1, 3)
        lit = B.max(1)
        w = (lit > np.percentile(lit, 30)) / np.maximum(lit, 1e-6)                 # every place counts alike, the bright ones no more
        for _ in range(6):                                                        # a glint that the master held back is left out
            got = np.linalg.lstsq(A * w[:, None], B * w[:, None], rcond=None)[0].T.astype(np.float32)
            off = np.abs(A @ got.T - B).max(1) / np.maximum(lit, 1e-6)
            w = (lit > np.percentile(lit, 30)) / np.maximum(lit, 1e-6) / np.maximum(off / .1, 1)
        NOTES['numbers'] = {'colours': 'fitted to this master'}
        return got


def block(W, side=900, at=None, planes=None):
    """Every plane of one square of a window, at half size, as one array of half floats [plane, i, j, colour] in sensor steps, and
    the square's corner (i, j). `at` is its middle in the full picture, a 0 in it the middle of the window; without it, or with two of
    them, where the window holds the most glints."""
    h, w = W.shape
    H, V = min(side, h), min(side, w)
    if at and any(at):
        x0, y0 = W.w.where(0, 0)
        at = at[0] or x0 + w, at[1] or y0 + h
        i, j = int((at[1] - y0) / 2 - H / 2), int((at[0] - x0) / 2 - V / 2)
        if not (-H / 2 < i < h - H / 2 and -V / 2 < j < w - V / 2):
            lacks(f'the place {at[0]:.0f}, {at[1]:.0f} is not in this window, which begins at {x0}, {y0} and is {2 * w} x {2 * h} pixels')
    else:                                                               # the cut edges are left out where that can be done
        L = np.sqrt(np.maximum(level(W.merge), 0))
        many = cv2.blur(np.abs(L - soft(L, 3)), (V, H))
        i0, j0 = (h - H) // 2, (w - V) // 2
        r = lambda n: min(120, n)
        some = many[H // 2 + r(i0):h - H // 2 - r(i0) + 1, V // 2 + r(j0):w - V // 2 - r(j0) + 1]
        i, j = (np.array(np.unravel_index(some.argmax(), some.shape)) + (r(i0), r(j0))) if some.size else (i0, j0)
    i, j = int(np.clip(i, 0, h - H)), int(np.clip(j, 0, w - V))
    ks = range(len(W)) if planes is None else planes
    out = np.empty((len(ks), H, V, 3), np.float16)
    for n, k in enumerate(ks):
        out[n] = np.clip(W.counts(k)[i:i + H, j:j + V], -6e4, 6e4)
    return out, (i, j)


def focus(B):
    """(the plane of focus of each pixel, how sure) of a block: where its fine detail is strongest along the planes."""
    E = np.empty(B.shape[:3], np.float32)
    for k in range(len(B)):
        g = np.sqrt(np.maximum(B[k][..., 1].astype(np.float32), 0) + 16)
        E[k] = soft((soft(g, .7) - soft(g, 2)) ** 2, 3)
    E = np.maximum(E - 1.5 * np.median(E, 0), 0) ** 2
    ks, best = np.arange(len(B), dtype=np.float32)[:, None, None], E.argmax(0)
    top, total = E.max(0), E.sum(0) + 1e-9
    E *= np.exp(-((ks - best) / 6) ** 2 / 2)
    near = E.sum(0)
    z = (E * ks).sum(0) / (near + 1e-9)
    sure = near / total * np.minimum(1, np.sqrt(top) / max(float(np.percentile(np.sqrt(top), 60)), 1e-9))
    return z.astype(np.float32), np.clip(sure, 0, 1).astype(np.float32)


def dense(z, c, sizes=(2, 4, 8, 16, 32, 64)):
    """The plane of focus everywhere: where it is unsure, taken from the nearest sure places."""
    w = c ** 2
    out, had = z * w, w.copy()
    for s in sizes:
        a, b = soft(z * w, s), soft(w, s)
        take = np.clip(1 - had, 0, 1) * np.clip(b * 4, 0, 1)
        out += take * a / np.maximum(b, 1e-9)
        had += take
    return (out / np.maximum(had, 1e-6)).astype(np.float32)


def glints(B, n=400, room=30, quiet=8):
    """Lone bright points of a block: (x, y, plane where each is sharpest), brightest first."""
    from scipy.ndimage import maximum_filter
    g = np.stack([soft(p[..., 1].astype(np.float32), 1.2) for p in B])
    top, arg = g.max(0), g.argmax(0)
    peak = (top == maximum_filter(top, 21)) & (top > np.percentile(top, 90))
    ys, xs = np.nonzero(peak)
    o = np.argsort(-top[ys, xs])
    h, w = top.shape
    return [(int(x), int(y), int(arg[y, x])) for x, y in zip(xs[o], ys[o])
            if room < x < w - room and room < y < h - room and quiet <= arg[y, x] < len(B) - quiet][:n]


def disc(B):
    """How many pixels the lens's disc grows a plane (its radius, at this block's size): from lone glints out of focus."""
    R, got = 44, []
    i, j = np.mgrid[-R:R + 1, -R:R + 1]
    away = np.hypot(i, j)
    for n in (12, 16, 20, 26):
        for side in (-1, 1):
            some = [B[k + side * n, y - R:y + R + 1, x - R:x + R + 1, 1].astype(np.float32) / max(float(B[k, y, x, 1]), 1)
                    for x, y, k in glints(B, 300, R, n)]
            if len(some) < 12:
                continue
            m = np.median(some, 0)
            line = np.array([m[(away >= r - .5) & (away < r + .5)].mean() for r in range(R)])
            half = (line[:max(3, int(.3 * n))].mean() + line[-12:].min()) / 2
            e = int(np.argmax(line < half))
            if 2 < e < R - 6:
                got.append((e - 1 + (line[e - 1] - half) / (line[e - 1] - line[e])) / n)
    if len(got) < 2:
        lacks('it needs lone glints that are followed out of focus on both sides, and this place has too few of them')
    return float(np.median(got))


def toned(v, gain=1., knee=1.):
    """Linear light of any height brought under white, its colour kept."""
    v = np.maximum(v, 0) * gain
    n = v.max(-1, keepdims=True)
    return v / (knee + n)


def exposure(light, share=99., to=1.5):
    """The gain that brings the bright part of some light to `to`."""
    return to / max(float(np.percentile(level(light), share)), 1e-9)


# --- a page, a film, and the end --------------------------------------------------------------------------------------

def font(size):
    from PIL import ImageFont
    return ImageFont.load_default(float(size))                 # the one that Pillow carries: no file of anybody's disk is named


def words(image, rows):
    """`image` (bytes, [i, j, 3]) with words on it: rows of (x, y, text, size, colour, anchor)."""
    from PIL import Image, ImageDraw
    im = Image.fromarray(np.ascontiguousarray(image))
    d = ImageDraw.Draw(im)
    for x, y, text, size, colour, anchor in rows:
        d.text((x, y), text, font=font(size), fill=tuple(colour), anchor=anchor)
    return np.asarray(im).copy()


def lines(image, rows):
    """Lines on an image: rows of (points [[x, y], ...], colour, width)."""
    out = np.ascontiguousarray(image)
    for points, colour, width in rows:
        cv2.polylines(out, [np.round(np.asarray(points, float) * 16).astype(np.int32)], False, tuple(int(c) for c in colour),
                      max(1, int(width)), cv2.LINE_AA, 4)
    return out


def fit(a, w=None, h=None):
    """An array brought to a width or a height, by area where it shrinks."""
    f = w / a.shape[1] if w else h / a.shape[0]
    size = (int(round(a.shape[1] * f)), int(round(a.shape[0] * f)))
    return cv2.resize(a, size, interpolation=cv2.INTER_AREA if f < 1 else cv2.INTER_CUBIC)


def trim(light, room=.05, least=.01):
    """A picture on black without its empty rim."""
    y0, y1, x0, x1 = box(soft(light.max(-1), 2), room, least)
    return light[y0:y1, x0:x1]


def box(mask, room=.04, least=.5):
    """The rows and columns that hold the animal, with some room: (y0, y1, x0, x1)."""
    ys, xs = np.flatnonzero((mask > least).any(1)), np.flatnonzero((mask > least).any(0))
    r = int(room * max(np.ptp(ys), np.ptp(xs)))
    return max(ys[0] - r, 0), min(ys[-1] + r + 1, mask.shape[0]), max(xs[0] - r, 0), min(xs[-1] + r + 1, mask.shape[1])


def save(G, name, image, quality=92):
    """A picture, as bytes or as linear light, under a new name in the folder for what is made."""
    from PIL import Image
    file = new(G, name)
    a = image if image.dtype == np.uint8 else u8(image)
    Image.fromarray(np.ascontiguousarray(a)).save(file, **({'quality': quality, 'subsampling': 0} if file.suffix == '.jpg' else {}))
    return file


def film(G, name, frames, fps=30, small=540):
    """A film out of an iterator of images (bytes). With ffmpeg on this PC an .mp4, run as a program of its own; without it a .gif
    of every third frame. Gives the file's name."""
    from PIL import Image
    tool = shutil.which('ffmpeg')
    frames = iter(frames)
    first = next(frames)
    h, w = (v // 2 * 2 for v in first.shape[:2])
    if tool:
        file = new(G, name + '.mp4')
        p = subprocess.Popen([tool, '-n', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(fps),
                              '-i', '-', '-threads', '4', '-c:v', 'libx264', '-preset', 'medium', '-crf', '21', '-pix_fmt', 'yuv420p',
                              '-movflags', '+faststart', str(file)], stdin=subprocess.PIPE)
        while first is not None:
            p.stdin.write(np.ascontiguousarray(first[:h, :w]).tobytes())
            first = next(frames, None)
        p.stdin.close()
        if p.wait():
            raise RuntimeError(f'ffmpeg ended with {p.returncode}')
        return file.name
    file, some, k = new(G, name + '.gif'), [], 0
    while first is not None:
        if k % 3 == 0:
            some.append(Image.fromarray(fit(first, w=min(small, w))).quantize(128))
        first, k = next(frames, None), k + 1
    some[0].save(file, save_all=True, append_images=some[1:], duration=3000 // fps, loop=0)
    return file.name


def strip(images, gap=6):
    """Images side by side on black, all brought to the height of the first."""
    h = images[0].shape[0]
    out = []
    for a in images:
        out += [a if a.shape[0] == h else fit(a, h=h), np.zeros((h, gap, 3), a.dtype)]
    return np.concatenate(out[:-1], 1)


def done(G, marks, *files, **numbers):
    """The end: which files were made, what a line under them has to say, and the numbers that were measured on the way."""
    made = {'study': G.name, 'files': [pathlib.Path(f).name for f in files], 'marks': marks,
            'numbers': {k: v.item() if hasattr(v, 'item') else v for k, v in numbers.items()} | NOTES.get('numbers', {}) | {'memory_gb': round(_held()[1], 2)}}
    new(G, 'made.json').write_text(json.dumps(made, indent=1), 'utf-8')
    print(f"{G.name}: made {', '.join(made['files'])} in {G.out}")
    print(f'  marks: {marks}')
    for k, v in made['numbers'].items():
        print(f"  {k.replace('_', ' ')}: {v if not isinstance(v, float) else round(v, 4)}")


def main():
    print(__doc__)


if __name__ == '__main__':
    main()
