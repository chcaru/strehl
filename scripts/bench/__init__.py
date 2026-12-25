"""The bench: open a photograph and make its picture; open one place of a focus stack and merge it again.

    from bench import stack, look, develop, window, fold
    S = stack('green-scarab')
    look([S, develop(S, {'shadows': 20})], at=(3100, 4700))
    w = window(stack, at=(x, y), size=800)
    a = fold(w, {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}, on='processor')

help() opens every call; README.md beside this file says how far a window is to be trusted. The work
is the engine's own (`strehl stack --keep-window`, `strehl window`); this file finds the program, turns
the picture upright and reads arrays.
"""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

import numpy as np

from .help import call, help, needs as _needs, which as _which
from .made import made_stack
from .shelf import put, shelf, use              # from now on `bench.shelf` is the call; the module: see its page

__all__ = ['stack', 'stacks', 'look', 'renders', 'field', 'develop', 'offer', 'asks', 'window', 'fold', 'shelf', 'use', 'put',
           'help', 'made_stack']

# What the desktop renders a four-shot stack under. `window(switches=...)` adds to it.
RENDER = {
    'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off', 'STREHL_DEPTH_MAP': 'on',
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback',
    'STREHL_TONE_GROUND': 'key', 'STREHL_GROUND_REGION': 'robust', 'STREHL_PIXEL_SHIFT': 'remosaic',
    'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused', 'STREHL_RESTORE_GLINTS': 'carry',
}
# How hard to work, not what to make: no sample depends on these.
PACE = {'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}
STAGES = ('gate', 'clamp', 'lift', 'pooled', 'haze', 'noise')


def _program(program):
    p = pathlib.Path(program or os.environ.get('BENCH_PROGRAM') or 'none given')
    if not p.is_file():
        raise FileNotFoundError(f'{p}: name the engine, program=... or BENCH_PROGRAM')
    return p


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _aloud(what):
    print('bench:', what, file=sys.stderr, flush=True)


def _environment(folder, switches):
    """This process's environment without a single STREHL_* name, then `switches`. The program's
    settings folder is an empty one under `folder`, so the owner's settings play no part."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
    env['LOCALAPPDATA'] = str(folder / 'settings')
    env['STREHL_CACHE_DIR'] = str(folder / 'cache')
    return env | switches


def _run(cmd, env, log):
    with open(log, 'w', encoding='utf-8') as f:
        done = subprocess.run([str(c) for c in cmd], env=env, stdout=f, stderr=subprocess.STDOUT)
    said = pathlib.Path(log).read_text(encoding='utf-8', errors='replace')
    if done.returncode:
        raise RuntimeError(f'{cmd[1]} ended with {done.returncode}; {log} says:\n{said[-3000:]}')
    return said


@call
def window(stack, at, size=800, *, store=None, map=None, switches=None, turn=1, program=None):
    """Opens one place of a stack: every plane there, its noise, and what the merge made of it.

    When: This place looks painted, or too soft. Did the shots hold more than the picture shows?
    Changes: nothing of the photograph, and nothing beside the capture. It keeps a folder in the store; delete
        that, and the next call makes it again. It never asks.
    Group: See
    Asked as: why does it look like this, painted, flat, waxy, smeared, plastic, plasticky, patch, halo, artefact,
        fault, dirty, collar, soft, which plane, which frame, which frames saw it, walk through the planes,
        through focus, placement, grain or noise, how much is real and how much is noise, speckle, texture
        lost, sharp in one plane, inspect, open a place, look closely, dark pit
    Arguments:
        stack (a folder of shots): the capture, with the journal that the rig wrote beside it.
        at (x, y in pixels): the middle of the place, in the full-size picture standing upright.
        size (pixels): the side of the square that you will judge. More is kept round it.
        store (a folder): where windows are kept and found again. Without one, BENCH_STORE.
        map (a warp map file): places the planes as an earlier render did; without one the engine places
            them itself.
        switches (engine switches, {name: value}): added to what the desktop renders with.
        turn (quarter turns to the left): stands the file upright. 1 for a camera on its side, 0 for one
            held level.
        program (a built strehl): the engine. Without one, BENCH_PROGRAM.
    Example:
        import numpy
        m = made_stack()                                 # a small beetle that a program drew
        x, y = m.places['pit']                           # a pit beside a bright mirror
        w = window(m.stack, at=(x, y), size=200, store=m.store)
        print(w.worst)     # sensor steps from the whole render. Nothing is proved here: so small a stack is kept whole
        k = w.numbers.index(m.sharp['pit'])              # the plane that is sharp there
        numpy.hstack([w.planes[k - 3], w.planes[k], w.planes[k + 3], w.whole])
    Gives: a window: .planes[k], .noise, .variance[k], .whole, .numbers, .worst, .where(i, j), .wide.
        help(w) says what each is. Light is in sensor steps above black, in the camera's own colours.
        Grain or noise? What is real stands at the same spot in planes[k] and planes[k + 1], where both are
        sharp: two shots do not share their noise. The root of variance[k] is how far noise alone strays.
    Costs: the first call for a place is one whole render of the stack, on the graphics card: about 32 GB of
        memory for 131 planes of a real stack, so see what is free first. The window then lies on disk, about
        7 GB for those planes at size 800, and ten places are 70 GB. Nobody deletes them: w.folder is where
        this one lies. The same call finds it again at once.
    Cannot: say in words why a place looks as it does: fold it with one part left out after another. A place
        nearer to the picture's edge than half its size is refused: move it, or make it smaller. A stack of one
        shot a plane needs switches={'STREHL_PIXEL_SHIFT': 'off'}.
    Near: fold, lost, look
    """
    program, store = _needs(program, store)
    stack = pathlib.Path(stack).resolve()
    x, y = (int(round(v)) for v in at)
    place = [x - size // 2, y - size // 2, size, size]
    if min(place) < 0:
        raise ValueError(f'a window of {size} round {x}, {y} reaches outside the picture')
    switches = RENDER | (switches or {})
    files = [(p.name, p.stat().st_size, p.stat().st_mtime_ns)
             for p in sorted(stack.iterdir()) if p.is_file()]
    asked = json.dumps([_sha(program.read_bytes()), str(stack), files, place, turn, switches,
                        _sha(pathlib.Path(map).read_bytes()) if map else None])
    note = store / 'asked' / (_sha(asked.encode())[:24] + '.json')
    if note.is_file():
        kept = store / json.loads(note.read_text())['kept']
        if (kept / 'window.json').is_file():
            return _placed(Window(kept, program, store, turn), place, note)
    work = pathlib.Path(tempfile.mkdtemp(prefix='fill-', dir=store))
    try:
        paths = {}
        if map:
            shutil.copyfile(map, work / 'map.txt')
            paths = {'STREHL_WARPMAP': str(work / 'map.txt')}
        said = _run([program, 'stack', stack, '--merge', 'pyramid', '--srgb',
                     '--out', work / 'photo.tiff', '--linear-master', work / 'master.tiff',
                     '--keep-window', ','.join(str(v) for v in place + [turn % 4]),
                     '--window-store', store],
                    _environment(work, switches | PACE | paths), store / 'last-fill.log')
        line = next(s for s in said.splitlines() if s.startswith('kept window     : '))
        kept = pathlib.Path(line.split(': ', 1)[1].rsplit(' (', 1)[0])
    finally:
        shutil.rmtree(work, ignore_errors=True)
    note.parent.mkdir(exist_ok=True)
    note.write_text(json.dumps({'kept': kept.name, 'stack': str(stack), 'place': place}))
    return _placed(Window(kept, program, store, turn), place, note)


def _placed(w, place, note):
    """`w` at an upright place: two places near each other share what was kept. How far its fold is
    from the whole render there is measured once and written in the note."""
    size = w._size[::-1] if w.turn % 2 else w._size
    w._place = list(_upright(place, size, -w.turn))
    known = json.loads(note.read_text())
    if 'worst' not in known:
        known['worst'] = float(np.abs(fold(w).light - w.whole).max())
        note.write_text(json.dumps(known))
    w.worst = known['worst']
    if not w.worst <= 1:
        _aloud(f'this window is up to {w.worst:.1f} DN from the whole render at the place')
    return w


class Window:
    """A place of a stack, opened. Rows and columns [i, j] of every array are the place's, upright. `numbers`
    says which plane of the stack planes[k] is; `sizes` the sizes of detail that the merge works in, in
    pixels; `recipe` the engine switches it was filled under; `worst` the largest distance between its merge
    and the whole render's, in sensor steps (DN). `build` is the program that filled it, `program` the one that
    folds it, `turn` the quarter turns that stand it upright, `folder` and `store` where it lies, `frames`
    and `about` the engine's own notes."""

    def __init__(self, folder, program=None, store=None, turn=1, place=None):
        self.folder = pathlib.Path(folder)
        self.program, self.turn = program, turn % 4
        self.store = pathlib.Path(store or self.folder.parent)
        self.about = json.loads((self.folder / 'window.json').read_text())
        self._rect = [2 * v for v in self.about['rect']]            # lying, master pixels
        self._size = [2 * v for v in self.about['grid']]
        self._place = place or self.about['place']                  # lying, master pixels
        self.frames = self.about['frames']
        self.numbers = [f['plane'] for f in self.frames]
        self.sizes = [2 << k for k in range(len(self.about['thresholds']) + 1)]
        self.recipe = dict(self.about['recipe'])
        self.build = self.about['build']                            # that filled it
        self.worst = None                                           # DN; `window` measures it

    @property
    def wide(self):
        """The same window with its border: everything that was kept. A cut edge spoils what lies
        near it, the more the brighter the picture beyond the cut. Trust a place 896 px from a cut
        edge to 0.13 DN; at 384 px it can be 9 DN off. The picture's own edge is no cut."""
        return Window(self.folder, self.program, self.store, self.turn, self._rect)

    @property
    def shape(self):
        """Rows and columns of the place, upright."""
        w, h = self._place[2:]
        return (w, h) if self.turn % 2 else (h, w)

    def where(self, i, j):
        """The address (x, y) of row i, column j in the full-size upright picture."""
        x, y, w, h = _upright(self._place, self._size, self.turn)
        return int(x + j), int(y + i)

    @property
    def planes(self):
        """planes[k]: placed plane k as the merge takes it, float32 [i, j, red green blue], DN."""
        return _Lazy(len(self.frames), lambda k: self._stand(_picture(self, self._read(k)[:-1])))

    @property
    def variance(self):
        """variance[k]: the noise variance the merge reckons with there, DN squared, [i, j]."""
        return _Lazy(len(self.frames), lambda k: self._stand(_spread(self._read(k)[-1])))

    @property
    def noise(self):
        """[plane, size of detail]: the share of a pixel's noise power left at each size, as
        measured for that plane; NaN where white noise stands in."""
        n = len(self.about['thresholds'])
        return np.array([(f['beta'] + [np.nan] * n)[:n] for f in self.frames], np.float32)

    @property
    def whole(self):
        """The whole render's merge there, before the glint layer and the restoration."""
        _, _, w, h = self.about['rect']
        data = (self.folder / 'whole.f32').read_bytes()
        self._same(data, self.about['whole_sha256'], 'whole.f32')
        flat = np.frombuffer(data, '<f4').reshape(-1, h, w)
        return self._stand(_picture(self, flat))

    def _read(self, k):
        _, _, w, h = self.about['rect']
        n, out = w * h, []
        with open(self.folder / 'planes.bin', 'rb') as f:
            for at, listed, sha in self.frames[k]['blocks']:
                f.seek(at)
                data = f.read(4 * n if listed > n else 2 * n + 8 * listed)
                self._same(data, sha, f'plane {self.numbers[k]}')
                if listed > n:
                    p = np.frombuffer(data, '<f4')
                else:
                    p = np.frombuffer(data, '<u2', n).astype(np.float32)
                    places = np.frombuffer(data, '<u4', listed, 2 * n)
                    p[places] = np.frombuffer(data, '<f4', listed, 2 * n + 4 * listed)
                out.append(p.reshape(h, w))
        return np.array(out)

    def _same(self, data, sha, what):
        if _sha(data) != sha:
            raise ValueError(f'{what} is not as it was kept: {self.folder} has changed on disk. '
                             'Fill the window again')

    def _stand(self, a, corner=(0, 0)):
        """`a`, over the kept rectangle from `corner` on, lying: the place of it, upright."""
        x, y = (self._place[q] - self._rect[q] - corner[q] for q in (0, 1))
        w, h = self._place[2:]
        if x < 0 or y < 0:
            raise ValueError('the place reaches past what was folded')
        return np.rot90(a[y:y + h, x:x + w], self.turn)


class _Lazy:
    def __init__(self, n, get):
        self._n, self._get = n, get

    def __len__(self):
        return self._n

    def __getitem__(self, k):
        return self._get(range(self._n)[k])


def _upright(rect, size, turn):
    """A rectangle (x, y, w, h) of the lying file as it lies in the picture turned upright."""
    (x, y, w, h), (width, height) = rect, size
    return [(x, y, w, h), (y, width - x - w, h, w), (width - x - w, height - y - h, w, h),
            (height - y - h, x, h, w)][turn % 4]


def _spread(a):
    """A sample of the merge's grid over the 2 x 2 pixels it stands for."""
    return a.repeat(2, 0).repeat(2, 1)


def _picture(w, planes):
    """Merged or placed site planes as one picture: colour, or for a stack of single shots the
    mosaic, which has one colour a pixel and so no third axis."""
    sites, (n, h, wide) = w.about['sites'], planes.shape
    if n == 4:
        out = np.empty((2 * h, 2 * wide), np.float32)
        for p, (dx, dy, _) in zip(planes, sites):
            out[dy::2, dx::2] = p
        return out
    out = np.empty((2 * h, 2 * wide, 3), np.float32)
    for p, (dx, dy, c) in zip(planes, sites):
        out[dy::2, dx::2, c] = p
    return out


class Folded:
    """One fold of a window. `light`: the merge there, before the glint layer and the restoration,
    [i, j, red green blue]. `chosen[k]`: 1 where size k chooses planes, 0 where it averages all;
    None without the gate.
    From the processor also `winner[k]`, the plane of the stack with the most weight at size k (-1:
    none had any), and `sure[k]`, its share of the weight. `w.sizes[k]` is size k in pixels. After
    on='both', `equal` says whether card and processor gave the same bits. `same_build` is False
    where another build filled the window: for a look only. `about` has the rest, `said` the program's own
    lines."""


@call
def fold(w, recipe=None, *, without=None, on='card', filled_by=None, leave_out=None):
    """Merges an opened place again: other switches, or one part of the merge left out.

    When: The shots hold it and the picture does not. Which part of the merge spoiled it, and what mends it?
    Changes: nothing. It is a try: neither the window, the photograph nor any file is touched. It never asks.
    Group: Change the merge
    Asked as: merge again, another merge, try a switch, what if, which part of the merge did it, clamp, haze,
        veil, grey film, milky glow, dirty collar round a dark pit, bright edge, gate, flat fill, leave out,
        cause, test a setting, grain back, stack again, which plane won, winner, only some planes, only these
        frames, front half of the frames, two wings overlap, only the front one, soft, placement or merge
    Arguments:
        w (a window): what `window` gave.
        recipe (engine switches, {name: value}): the whole list. One that is not named stands at the engine's
            default. Without a recipe, the list the window was filled under, `w.recipe`; to add one to that,
            `w.recipe | {name: value}`.
        without (the name of a part): left out of this merge. 'clamp': no place may end darker than its
            darkest plane or brighter than its brightest. 'gate': where nothing is sharp, all planes are
            averaged. 'haze': blurred light of other planes veils no dark skin (if the recipe has it on).
            On real beetles it did not mend pits whose floor was filled.
            'pooled': sharpness judged over a neighbourhood (left out only with on='processor'). 'lift': the
            four sites of a colour laid on one point. 'noise': each plane's own noise.
        on ('card', 'processor' or 'both'): where it is merged. Only the processor names the winner.
        filled_by (a build's name): folds a window that another build filled, for a look only.
        leave_out (a check's name): for the checks of the bench itself.
    Example:
        import numpy
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['pit'], size=200, store=m.store)
        a = fold(w)                                      # the merge as it was
        b = fold(w, without='clamp')                     # and without its last clamp
        c = fold(w, w.recipe | {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'})    # the haze switch on
        print(abs(b.light - a.light).max(), abs(c.light - a.light).max())       # how much each did, sensor steps
        numpy.hstack([a.light, b.light, c.light])
    Gives: a merge: .light, .chosen[s], and from the processor .winner[s] and .sure[s], for each size of detail
        w.sizes[s]. help(a) says what each is. It is the merge itself, before the glint layer, the
        restoration and the tone, so compare merges with each other, not with a finished picture.
    Costs: seconds, on the graphics card or on many cores. Nothing is kept.
        For a real stack it takes some 3.4 GB of memory.
    Cannot: merge the whole stack: `strehl stack` does, see docs/proposals/agent-toolbox-4/tonight.md. A
        switch that acts before the merge needs a new window(switches=...), one that acts after it a whole
        render. The refusal says which.
    Not yet:
        haze: fold(w, w.recipe | {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}).
        strikes: fill a new window with switches={'STREHL_SITE_HITS': 'reject'}.
        inside, mask: fold twice and mix the two .light arrays with your mask.
        planes: only some planes, only these frames: find them in w.planes and w.numbers, and merge those in
            numpy: numpy.mean([w.planes[k] for k in range(3, 7)], 0) is the plainest.
        rule, placebo, weights, sum, stop: read w.planes and write the merge in numpy.
        engine: give window(program=...) your own build; the window is then filled again.
        again, surfaces, mix, placement, noise, why: nothing stands in for it.
    Near: window, develop
    """
    out = pathlib.Path(tempfile.mkdtemp(prefix='fold-', dir=w.store))
    try:
        cmd = [_program(w.program), 'window', w.folder, '--on', on, '--out', out / 'fold']
        cmd += ['--as-filled'] if recipe is None else []
        for name, value in (recipe or {}).items():
            cmd += ['--set', f'{name}={value}']
        cmd += ['--winner'] if on != 'card' else []
        cmd += ['--without', without] if without else []
        cmd += ['--filled-by', filled_by] if filled_by else []
        cmd += ['--leave-out', leave_out] if leave_out else []
        try:
            said = _run(cmd, _environment(w.store, {}), out / 'log.txt')
        except RuntimeError as why:
            raise RuntimeError(_which(str(why))) from None
        return _folded(w, out / 'fold', on, said)
    finally:
        shutil.rmtree(out, ignore_errors=True)


def _folded(w, d, on, said):
    a = Folded()
    a.about, a.said = json.loads((d / 'fold.json').read_text()), said
    a.same_build = a.about['same_build']
    if not a.same_build:
        _aloud(f'for a look only: another build filled this window, {w.build}')
    wide, high = a.about['size']
    corner = [2 * p - q for p, q in zip(a.about['at'], w._rect)]
    short = [w._place[q] + w._place[q + 2] - w._rect[q] - corner[q] - 2 * n
             for q, n in ((0, wide), (1, high))]
    if max(short) > 0:
        raise ValueError('the place reaches past what was folded')

    def level(name, k, kind):
        lw, lh = a.about['levels'][k]
        v = np.fromfile(d / name.format(k), kind).reshape(lh, lw)
        # Sample s of level k lies on sample s * 2**k of the merge's grid.
        row, col = (np.minimum((np.arange(n) + (1 << k >> 1)) >> k, m - 1)
                    for n, m in ((high, lh), (wide, lw)))
        return w._stand(_spread(v[np.ix_(row, col)]), corner)

    first = 'processor' if on == 'processor' else 'card'
    flat = np.fromfile(d / f'light-{first}.f32', '<f4').reshape(-1, high, wide)
    a.light = w._stand(_picture(w, flat), corner)
    a.chosen = [level(f'chosen-{first}-{{}}.f32', k, '<f4') if judged else None
                for k, judged in enumerate(a.about[first]['judged'])]
    if on != 'card':
        every = range(len(a.about['levels']))
        a.winner = [level('winner-{}.i32', k, '<i4') for k in every]
        a.sure = [level('share-{}.f32', k, '<f4') for k in every]
    if on == 'both':
        a.equal = a.about['differ']['values'] == 0
    return a


# Below, for these files take _program, _environment and _upright from here. As with the shelf, bench.look is the call.
from .photograph import stack, stacks                                           # noqa: E402
from .look import look                                                          # noqa: E402
from .renders import renders                                                    # noqa: E402
from .field import field                                                        # noqa: E402
from .develop import develop                                                    # noqa: E402
from .offer import asks, offer                                                  # noqa: E402
