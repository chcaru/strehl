"""through: other light taken through a kept finish, a single shot or a merge of one window, in the frame of the finished picture.

A finish in `finishes/` is rows, and the last one is the look: it reads the cleaned light, the outline and a few maps, and writes the picture. All rows
before it run once, over the merge that the picture is of, and what the last one reads is kept. Then the last row alone runs again over a copy of
that light with something else laid in: the finish's own program, its own outline, and its own wide levels of the whole picture. No code here knows any one finish."""
import hashlib
import importlib
import json
import os
import pathlib
import shutil
import types

import cv2
import numpy as np

from . import closed, near, photograph as ph, points
from .nearer import WHITE
from .help import call
from .shelf import Refused

made = importlib.import_module(f'{__package__}.remake')   # the file: `bench.remake` is the call in it
ROOM = 5e9                      # bytes that a last row may need on the disk, beside what is kept
SAME = 1e-5                     # by so much of its light a pixel may part from the merge and is still the merge's: programs count in steps and back
LACKS = 'without the glint layer and the restoration'
FREED = 'freed: the px that the finish had filled, covered or toned gave way too; to look at beside a mend, no picture to give away'
HELD = 'held.npy'               # which px keep the light of the finish, whatever is laid
BY = 'held-by.npy'              # and which row was the last to change each: its number in told.json, from 1 on
TONED = 'toned.npy'             # where a row toned what the merge showed: not held
STUMP = .5                      # of the root of the light, a shot's noise: a tone that moved a px by less leaves no stump beside a mend
RIM = 48                        # pixels round a place that go through the finish with it, for what the look reads round a pixel


class Through:
    """A finished picture whose light can be changed before its look. `codes`: the picture, 16 bits [y, x, red green blue], with nothing beyond
    the photograph; `corner`: the address (x, y) of its first pixel; `at(x, y, size)`: a square of it. `same`: whether the finish gave the
    pixels of the picture that was chosen. `laid`: what was laid in, a line each; `drawn`: how many pixels of that kept the light of the finish,
    because a row of it had filled, covered or toned them, and `drawn_at` in which mends. `marks`: what must be said of light that was laid in. `lay(...)`: the same with other light in it.
    `S`, the photograph."""

    _called = 'finished picture'

    def __init__(self, finish, S, folder, file='picture.npy', laid=(), drawn=0, marks=(), parts=(), freed=False):
        self.finish, self.S, self._folder, self._file, self.laid, self.drawn = finish, S, folder, file, list(laid), drawn
        self.marks, self._parts = list(marks), parts
        self._told = json.loads((folder / 'told.json').read_text('utf-8'))
        self.corner, self.same = tuple(self._told['corner']), self._told['same']
        self.key = f'{folder.name}/{file}'
        self._matrices, self._held_at, self._cut, self._freed = {}, None, None, freed

    @property
    def codes(self):
        return np.load(self._folder / self._file, mmap_mode='r')

    @property
    def stumps(self):
        """The mends that end inside a patch that a row had toned by what the merge showed there: [(x, y, px)], the middle of the mend and how many toned px lie right past its edge, the most
        first. What is left of the patch stays toned beside the mend."""
        if self._cut is None:
            self._cut, file = [], self._folder / TONED
            parts = self._parts if file.is_file() and not self._freed else ()
            if parts:
                toned, mine = np.load(file, mmap_mode='r'), np.zeros(np.load(file, mmap_mode='r').shape, bool)
                for i, j, _, m in parts:                                        # a patch that the next mend covers is no stump
                    mine[i:i + m.shape[0], j:j + m.shape[1]] |= m > 0
                for i, j, _, m in parts:
                    on = np.pad(m > 0, 1).astype(np.uint8)
                    n, which, _, middle = cv2.connectedComponentsWithStats(on)
                    y, x = np.nonzero(cv2.dilate(on, np.ones((3, 3), np.uint8)) > on)
                    r, c = y + i - 1, x + j - 1
                    ok = (r >= 0) & (c >= 0) & (r < mine.shape[0]) & (c < mine.shape[1])
                    y, x, r, c = (v[ok] for v in (y, x, r, c))
                    ok = np.asarray(toned[r, c]) & ~mine[r, c]
                    whose = cv2.dilate(which.astype(np.float32), np.ones((3, 3), np.uint8))[y[ok], x[ok]].astype(int)
                    self._cut += [(round(middle[q][0]) - 1 + j, round(middle[q][1]) - 1 + i, int(k)) for q, k in enumerate(np.bincount(whose, minlength=n)) if q and k]
            self._cut.sort(key=lambda q: -q[2])
        return self._cut

    @property
    def bare(self):
        """The finished picture itself, with nothing laid in."""
        return self if self._file == 'picture.npy' else Through(self.finish, self.S, self._folder)

    @property
    def drawn_at(self):
        """The mends in which the finish held px of its own: [(x, y, px, middle, largest, by)]. x, y is one of those px, amid them; middle and largest say how far their light is from the
        light that was to be laid there, in the root, where a shot's noise is about a half; `by` names the rows that filled, covered or toned them, each with its px. The first is the
        one that lacks most: px times middle."""
        if self._held_at is None:
            self._held_at, far = [], []
            own, up = (np.load(self._folder / n, mmap_mode='r') for n in (HELD, self._told['light']))
            by = np.load(self._folder / BY, mmap_mode='r') if (self._folder / BY).is_file() else None
            for i, j, light, m in self._parts if self.drawn else ():
                on = np.s_[i:i + light.shape[0], j:j + light.shape[1]]
                y, x = np.nonzero(np.asarray(own[on]) & (m > 0))
                was = np.asarray(up[on])[y, x].astype(np.float32)
                meant = was + np.minimum(m[y, x], 1)[:, None] * (light[y, x] - was)
                whose = np.zeros(len(y), np.uint8) if by is None else np.asarray(by[on])[y, x]
                off = np.abs(points.root(meant * WHITE) - points.root(was * WHITE)).max(1)
                which = cv2.connectedComponents((m > 0).astype(np.uint8))[1][y, x]          # each mend by itself, also where one mask holds many
                order = np.argsort(which, kind='stable')
                for q in np.split(order, np.flatnonzero(np.diff(which[order])) + 1) if len(order) else ():
                    amid = q[np.hypot(x[q] - np.median(x[q]), y[q] - np.median(y[q])).argmin()]
                    middle = float(np.median(off[q]))
                    self._held_at.append((int(x[amid]) + j, int(y[amid]) + i, len(q), round(middle, 2), round(float(off[q].max()), 2), ', '.join(
                        f'{self._told["rows"][k] if k else "a row that this store does not name"} {n}' for k, n in sorted(enumerate(np.bincount(whose[q])), key=lambda t: -t[1]) if n)))
                    far.append(len(q) * middle)
            self._held_at = [self._held_at[k] for k in np.argsort(far, kind='stable')[::-1]]
        return self._held_at

    def held_in(self, at):
        """Of a square [i, j] of the photograph, the px that keep the light of the finish though other light was laid there. Of the freed picture none."""
        own = np.array(np.load(self._folder / HELD, mmap_mode='r')[at])
        return own & bool(self._parts and not self._freed)

    def at(self, x, y, size=90):
        """The square of `size` pixels round x, y, 16 bits. Beyond the picture it is black."""
        codes, i, j = self.codes, int(y) - self.corner[1] - size // 2, int(x) - self.corner[0] - size // 2
        out = np.zeros((size, size, 3), np.uint16)
        part = codes[max(i, 0):max(i + size, 0), max(j, 0):max(j + size, 0)]
        out[max(-i, 0):max(-i, 0) + part.shape[0], max(-j, 0):max(-j, 0) + part.shape[1]] = part
        return out

    def _matrix(self, w):
        """The camera's colours to those of the light that the finish reads."""
        from .judge import _matrix
        key = str(w.folder)
        if key not in self._matrices:
            self._matrices[key] = _matrix([w.wide], types.SimpleNamespace(base=self, masters=()))
        return self._matrices[key]

    def lay(self, *some, bare=False, freed=False):
        """The same finish over other light: each is (w, light, inside). `light`: the number of a plane of the window w; or what finish(w, light=merge) gave.
        `inside`: the answer of fold(w, inside=...) or its .near, by the mask that it used; (x, y, r) or a list, as for fold; a mask; left out, the whole place. `bare=True` takes a merge as fold gave it too, in the camera's colours,
        without the glint layer and the restoration: at glints it differs from the finished picture though nothing was mended.
        `freed=True`: nothing is held. Also px that the finish had filled, covered or toned take the laid light: the freed shot, what a card or an eye shall hold an edge against.
        Or (other, inside): the px of another whole merge of this photograph, other = stack(its master). No window is needed; `inside` may be a mask of the whole photograph."""
        from . import _same_place
        from .finish import Finish
        from .rule import marks_of_light
        parts, words, marks, seal = [], [], [], hashlib.sha256(closed.sha(self._folder / HELD).encode())
        for one in some:
            if isinstance(one, tuple) and len(one) == 2 and isinstance(one[0], ph.Stack):
                mine, what = self._of_another(*one)
                parts += mine
                words += what
                marks.append('px of another merge')
                for i, j, v, m in mine:
                    for a in (np.array((i, j)), v, m):
                        seal.update(np.ascontiguousarray(a))
                continue
            if not isinstance(one, tuple) or len(one) not in (2, 3):
                raise ValueError('lay takes (w, light) or (w, light, inside), or (another merge, inside), once for each thing that is laid in')
            w, light, inside = (*one, None)[:3]
            size = tuple(w._size[::-1] if w.turn % 2 else w._size)
            if size != tuple(self.S.size):
                raise ValueError(f'the window is of a picture of {size}, and this photograph is {tuple(self.S.size)}')
            marks += getattr(w, 'marks', ())
            for known in (light, inside):                                       # two places of one size have one shape
                _same_place(w, known)
            if isinstance(light, (int, np.integer)):
                if light not in w.numbers:
                    raise ValueError(f'plane {light} is not in this window: it holds {w.numbers[0]} to {w.numbers[-1]}')
                if not bare:                                                    # it lacks the same two things as a bare merge, and one rule holds for both
                    raise ValueError(f'a bare shot lacks the glint layer and the restoration that the finished picture has: lay finish(w, light=w.planes[{w.numbers.index(light)}]) '
                                     f'for plane {light}. lay(..., bare=True) takes the shot as it is, and says so; then part of what differs is that lack')
                what, v = f'plane {light}, one shot {LACKS}', w.planes[w.numbers.index(light)]
                marks.append(f'a single shot {LACKS}')
            else:
                if not isinstance(light, Finish) and not bare:
                    raise ValueError('this merge lacks the glint layer and the restoration that the finished picture has: lay finish(w, light=merge) in its '
                                     'place. Where the window has no finish.json, lay(..., bare=True) takes it as it is; then lay the merge that was '
                                     'there before, w.whole, the same way beside it, or you see that lack and call it your change')
                what = 'a finished merge' if isinstance(light, Finish) else f'a merge {LACKS}'
                marks += [] if isinstance(light, Finish) else [what]
                v = np.asarray(getattr(light, 'light', light), np.float32)
                if v.shape != (*w.shape, 3) or not np.isfinite(v).all():
                    raise ValueError(f'light of {v.shape} is not whole light over the place of this window, {(*w.shape, 3)}')
                marks += light.marks if isinstance(light, Finish) else marks_of_light(light, np.array_equal(v, w.whole))
            v = np.ascontiguousarray(v)
            if not isinstance(light, Finish):
                v = v @ self._matrix(w)
            x0, y0 = w.where(0, 0)
            if inside is None:
                cuts = [(np.s_[0:w.shape[0], 0:w.shape[1]], np.ones(w.shape, np.float32), 'the whole place')]
            else:
                laid = near.masked(inside)                                      # what a mend or the shots of many places know of themselves
                spots, mask = near.places(w, inside if laid is None else laid)
                cuts = [(np.s_[0:w.shape[0], 0:w.shape[1]], mask, 'a mask')] if spots is None else [
                    (at := near._box(w, x, y, r), near.disc(w, x, y, r, at), f'{x:g}, {y:g}, {r:g} px to each side') for x, y, r, _ in spots]
            for at, m, where in cuts:
                parts.append((y0 + at[0].start, x0 + at[1].start, np.array(v[at]), m))     # a copy: `files` asks for it again, and a view would hold the whole place
                words.append(f'{what} at {where}')
                for a in (np.array(parts[-1][:2]), parts[-1][2], m):
                    seal.update(np.ascontiguousarray(a))
        if not parts:
            return self.bare
        if freed:
            seal.update(b'freed')
            marks.append(FREED)
        file = f'laid-{seal.hexdigest()[:20]}.npy'
        told = self._folder / f'{file}.json'
        if not (told.is_file() and (self._folder / file).is_file()):
            codes, drawn = self.run(parts, freed=freed)
            with closed.new(self._folder / file) as part, open(part, 'wb') as f:
                np.save(f, codes)
            ph.write(told, {'drawn': drawn, 'laid': words, 'marks': list(dict.fromkeys(marks))})
        return Through(self.finish, self.S, self._folder, file, words, json.loads(told.read_text('utf-8'))['drawn'], list(dict.fromkeys(marks)), parts, freed)

    def _of_another(self, other, inside):
        """The light of another whole merge of this photograph in the places of `inside`: parts for `run`, and a line for each. The kept light is that of the merge but
        where the finish filled or covered it, and there `run` keeps it: so the px of a master fit in as they are."""
        if tuple(other.size) != tuple(self.S.size):
            raise ValueError(f'the other merge is of a picture of {tuple(other.size)}, and this photograph is {tuple(self.S.size)}')
        light = np.rot90(ph.opened(other.master), self.S.turn)
        whole = types.SimpleNamespace(shape=light.shape[:2], where=lambda i, j: (j, i), numbers=(None,))
        spots, mask = near.places(whole, inside)
        name = f'another merge ({made._sha(other.master)[:12]})'
        if spots is None:                                                       # each island by itself: a box round all of them would be the whole picture
            import cv2
            n, which, box, _ = cv2.connectedComponentsWithStats((mask > 0).astype(np.uint8))
            cuts = []
            for q in range(1, n):
                x, y, w, h = (int(v) for v in box[q, :4])
                at = np.s_[y:y + h, x:x + w]
                cuts.append((at, np.where(which[at] == q, mask[at], 0).astype(np.float32), f'{x}, {y}, {w} x {h} px of a mask'))
        else:
            cuts = [(at := near._box(whole, x, y, r), near.disc(whole, x, y, r, at), f'{x:g}, {y:g}, {r:g} px to each side') for x, y, r, _ in spots]
        return [(at[0].start, at[1].start, np.array(light[at], np.float32), m) for at, m, _ in cuts], [f'{name} at {where}' for *_, where in cuts]

    def files(self, folder):
        """The files of the finish itself with this light in them, its TIFF and its JPGs, by their own names in a folder of yours; and laid.json beside them, which says what was
        laid in, the marks, and the hash of each file. A folder that holds one of the names is refused, and nothing is written. The last row of the finish runs once more."""
        folder = pathlib.Path(folder)
        closed.refuse(folder)
        names = [pathlib.Path(n).name for n in self.finish.card['pictures']]
        taken = [n for n in (*names, 'laid.json') if (folder / n).exists()]
        if taken:
            raise FileExistsError(f'{folder} holds {", ".join(taken)} already, and nothing is written over: name another folder')
        folder.mkdir(parents=True, exist_ok=True)
        self.run(self._parts, folder, self._freed)
        kept = {'finish': self.finish.name, 'laid': self.laid, 'marks': self.marks, 'px of the finish': self.drawn, 'mends with px of the finish': self.drawn_at, 'mends that end inside a toned patch': self.stumps, 'files': {n: closed.sha(folder / n) for n in names}}
        with closed.new(folder / 'laid.json') as part:
            part.write_text(json.dumps(kept, indent=1), 'utf-8')
        return [folder / n for n in names]

    def run(self, parts, folder=None, freed=False):
        """The last row over the kept light with `parts` in it: [(row, column, light, mask)], upright, in the colours of that light. Gives the picture, and how
        many pixels kept the finish's own light: none with `freed`. With a folder its files go there, where the picture is the one that `codes` shows."""
        t, last = self._told, self.finish.rows[-1]
        with made._place(ROOM + 2 * (self._folder / t['light']).stat().st_size) as work:
            for name in t['reads']:
                shutil.copyfile(self._folder / name, work / name)
            for name in last['gives']:                  # a row before it may have made the folder
                (work / name).parent.mkdir(parents=True, exist_ok=True)
            up, own, kept = np.load(work / t['light'], mmap_mode='r+'), np.load(self._folder / HELD, mmap_mode='r'), 0
            for i, j, light, m in parts:
                on = np.s_[i:i + light.shape[0], j:j + light.shape[1]]
                hold = np.asarray(own[on]) & (not freed)
                kept += int((hold & (m > 0)).sum())
                was = np.array(up[on])
                up[on] = np.where((hold | (m <= 0))[..., None], was, np.where((m >= 1)[..., None], light, was + m[..., None] * (light - was))).astype(up.dtype)
            up.flush()
            del up
            made._job(work, f'row {last["name"]!r}', program=str(self.finish.folder / last['program']), args=last.get('args', []), reads=t['reads'], outside=[])
            codes = _picture(work / self.finish.card['pictures'][0], t['frame'], self.S.size)[0]
            if folder is not None:
                if not np.array_equal(codes, self.codes):
                    raise RuntimeError('the finish gave other pixels this time than when the light was laid in: no file was written')
                for n in self.finish.card['pictures']:
                    with closed.new(folder / pathlib.Path(n).name) as part:
                        shutil.copyfile(work / n, part)
            return codes, kept

    def save(self, file, at=None, size=400):
        """A PNG under a new name: the square of `size` pixels round at, (x, y); without it the whole picture. Where light was laid in, NAME.png.json beside
        it says what, and its marks."""
        file = pathlib.Path(file)
        closed.refuse(file)
        a = np.asarray(self.codes if at is None else self.at(*at, size))
        with closed.new(file) as part:
            part.write_bytes(cv2.imencode('.png', (a // 257).astype(np.uint8)[..., ::-1])[1])
            if self.laid:
                part.with_name(file.name + '.json').write_text(json.dumps({'finish': self.finish.name, 'laid': self.laid, 'marks': self.marks}, indent=1), 'utf-8')
        return file

    def __repr__(self):
        h, w = self.codes.shape[:2]
        out = [f'{self.finish.name}: {w} x {h} px from {self.corner[0]}, {self.corner[1]} on, ' + (
            'the pixels of the picture that was chosen' if self.same else 'not the picture that was chosen: another merge') + (', with other light laid in:' if self.laid else '.')]
        out += [f'  {q}' for q in self.laid[:12]] + [f'  and {len(self.laid) - 12} more'] * (len(self.laid) > 12)
        if self.marks:
            out.append(f'  {", ".join(self.marks)}')
        if self.drawn:
            some = self.drawn_at
            out.append(f'  {self.drawn} px of that kept the light of the finish, a row of which had filled, covered or toned them, in {len(some)} mend{"s" * (len(some) != 1)}, .drawn_at. How far they are from the light '
                       'that was to be laid, in the root, middle and largest: ' + '; '.join(f'{x}, {y} ({n} px, {middle:g} and {most:g}; {who})' for x, y, n, middle, most, who in some[:8])
                       + (f'; and {len(some) - 8} more' if len(some) > 8 else '')
                       + '. There a mend stops px by px, with no soft edge, and an old smear may stay: look there, beside the shot with lay(..., freed=True)')
        if self.stumps:
            some = self.stumps
            out.append(f'  {len(some)} mend{"s end" if len(some) != 1 else " ends"} inside a patch that a rule of the finish had toned, .stumps: ' + '; '.join(f'{x}, {y} ({n} px of its edge)' for x, y, n in some[:8])
                       + (f'; and {len(some) - 8} more' if len(some) > 8 else '') + '. The rest of the patch stays toned and may stand beside the mend like a stump: grow the mend over the patch, or leave it out')
        return '\n'.join(out)


def _picture(file, frame, size):
    """The finished file without what lies beyond the photograph, and the address of its first pixel."""
    a = ph.opened(file) if file.suffix == '.npy' else __import__('tifffile').imread(file)
    x, y = frame
    left, top = max(-x, 0), max(-y, 0)
    a = a[top:top + size[1] - max(y, 0), left:left + size[0] - max(x, 0)]
    a = a if a.dtype == np.uint16 else a.astype(np.uint16) * 257
    return np.ascontiguousarray(a), [max(x, 0), max(y, 0)]


@call
def through(finish, *, on=None, let=None, take=None):
    """Takes one shot, or a merge, through a finish into its picture.

    When: The picture is finished, by rows of its own and not by Develop. Is it still true to the shot? Or: I changed the merge at one place: what does
        that make of the finished picture, without a whole render?
    Changes: nothing of a photograph and nothing of the finish. It keeps what the last row of the finish reads, and the pictures that it makes, in BENCH_STORE: the
        folder `through`. Delete that, and it is made again. `.save('file.png')` writes a file and `.files(folder)` some, and both refuse a name that is taken. It never asks.
    Group: Beside the calls
    Asked as: take a single shot through the finish of the finished picture, a shot through the finish, lay one shot beside the finished
        picture, shot beside the finished picture, same finish as the finished picture, finished file against the shots, px of a second merge laid into the finished picture, two changes in one file, is the finished picture true, which is nearer the
        shot after the finish, a mended place in the finished picture, my change in the finished picture without a whole render, the TIFF and the JPGs of the mended picture
    Arguments:
        finish (a finish's name): remake() lists them.
        on (a photograph): from stack(...): the merge that the finished picture is of. Another merge is taken where the finish fits it
            without a question. Without it you get the card of the finish, as remake gives it: which merge that is, and what each row reads.
        let ({place: reason}): as for remake, where it asked about this merge.
        take ({place: reason}): the same.
    Example:
        def beside_the_shot(S, w):                       # S = stack('.../master.tiff'), w = a kept window
            t = through('green-scarab-a2', on=S)
            shot = t.lay((w, finish(w, light=w.planes[w.numbers.index(140)])), freed=True)       # plane 140 of w, over its whole place, by the same way as a merge
            a = fold(w, inside=(4137, 4517, 40))
            mended = t.lay((w, finish(w, light=a), a.near))                              # finish first: then only the mend differs
            s = sharpest(w, at=a, into=a.before)                                         # the sharpest shot of every mended place, one run of the finish for all
            sharp = t.lay((w, finish(w, light=s), s), freed=True)                        # freed: else the finish holds its own px in the shot too
            print(nearer(t, mended, a, shots=w, sharp=sharp), fallen(t, mended, shots=w, merges=a))
            return [v.at(4137, 4517, 90) for v in (t, shot, mended, sharp)]              # the same square of each, 16 bits
        # judge('deck', {'finished': t, 'mended': mended}, shots=w)                      # read blind beside the shots
        through('green-scarab-a2')                       # the card: which merge that is, and what each row reads
    Gives: the finished picture, .codes [y, x, 3] with .corner, the address of its first pixel, and .same: whether these are the pixels that were chosen.
        .at(x, y, size) cuts a square. .lay((w, light, inside), ...) gives the same with other light in it: light is what finish(w, light=...) gave, of a
        merge or of one plane, w.planes[k]; inside is the answer of fold, by the mask that it used, or (x, y, r), a list of those, or a mask. With the window's own merge,
        finish(w, light=w.whole), not one pixel differs from the finished picture at three places that were tried, where the window was filled by the recipe of
        that picture. One rule holds for a merge and for a shot: one that did not go through finish is refused. For a window without a finish.json there is
        lay(..., bare=True), which takes a merge, or the number of a plane: it lacks the glint
        layer and the restoration, .marks and the print say so, and over 3,000 px of a place of 40 then differ though nothing was mended. So lay w.whole the same way beside it.
        .lay((other, inside), ...) takes px of another whole merge, where no window is kept: other = stack(that master), and inside a list of places or a mask of the
        whole upright photograph. No finish runs over the other, and nothing is asked about it: so look at what you take. As many as you like go into one .lay, from several merges and windows, the later over the earlier; the wide level of this picture is held for all.
        .lay(..., freed=True) holds nothing: also px that the finish had filled, covered or toned take the laid light. That is the shot to look at beside a mend, and .marks says that it is no picture to give away.
        .files(folder) writes the finish's own files with that light in them, its TIFF and its JPGs, and laid.json, which says what was laid in, into a folder that holds none of them yet.
        .marks, and NAME.png.json beside what .save wrote, say what was laid in and that a merge of a few planes is for this photograph only.
        How near a plane it can tell: of eight shots each, laid in for the sharp one, a plane 8 away read farther from the shot than the finished picture
        at 8 of 8, 4 away at 6 of 8, 2 away at 1 of 8. So it tells a wrong plane from 4 away on, and says nothing of one 2 away.
        judge takes the pictures: two of them, with shots= windows, and then the single shots of the cards go through this finish too, bare.
    Costs: the first time all rows of the finish, as remake: some minutes, 2.5 GB of memory for each and never more. Then its last row for each
        .lay, however many places are in it; so lay all in one go. .files runs that row once more. The green scarab keeps 2 GB on the disk and 0.4 GB for each .lay. No card.
    Cannot: change what the finish measured over the whole picture, its outline or its wide level of light: those stay as the finished picture has them. So a shot whose light
        is much wider or darker than the merge's looks a little other than a whole picture of such shots would. A place that the finish had filled or covered keeps the
        finish's light, px by px and with no soft edge, and so does one that it toned: .drawn says how many px, .drawn_at in which mends and by which row. Not held is what it only cut at black, and the tone of a row that says of itself tone_of = "the merge": such a tone answers what the merge showed there, and a mend shows something else. Nobody checks that word: it is given in finish.toml by whoever wrote the row, who alone knows why the rule tones there. A row that a hand had a part in may say it too; a row that draws is refused. The rest of the patch keeps its tone, and the two meet in the mend's own soft edge, 2 px wide as fold and (x, y, r) give it; a wider one is a mask of your own. So a mend smaller than its patch leaves a stump: .stumps names those. An old smear may stay there with a hard edge, and a shot that you lay keeps the same px: lay the shot with freed=True to see it. A plane comes in the camera's colours and is led to the master's by one matrix: the glint layer and the
        restoration are not on it. A shot has its own grain, and the look may lift it. Only finishes in `finishes/`, whose last row
        reads one full-size light. Know where a plain array is from: what the calls gave is refused over another place, turn or photograph, and an array of
        another place of the same size is laid without a word.
    Not yet:
        a shot of a picture that Develop finished: judge(..., like=develop(S, settings)) does that.
    Near: judge, remake, fold, finish, sheet, sharpest
    """
    f = finish if isinstance(finish, made.Finish) else made.Finish(finish)
    if on is None and not let and not take:
        return made.remake(f.name)
    S = on
    if not isinstance(S, ph.Stack):
        raise ValueError('on= is a photograph, as stack(...) gives it: the merge that the finished picture is of')
    sha = made._sha(S.master)
    words = json.dumps([sorted((let or {}).items()), sorted((take or {}).items())]) if let or take else ''
    folder = ph.home() / 'through' / f'{f.name}-{sha[:12]}-{f.text[:8]}{hashlib.sha256(words.encode()).hexdigest()[:6] if words else ""}'
    told = folder / 'told.json'
    if not told.is_file() or json.loads(told.read_text('utf-8')).get('tones of the merge', []) != _of_the_merge(f):           # what each row laid is known only while the rows run
        folder.mkdir(parents=True, exist_ok=True)

        def keep(run, shas):
            _keep(run, shas, f, S, folder)
        try:
            made._make(f, S, None, made._Words(let, take), [], look=keep)
        except made.Asks as why:
            raise made.Asks(f'{why}\nAnswer them here, through(..., let=, take=), as for remake.', why.asks, why.sheets) from None
    if not (folder / HELD).is_file():                   # kept by an earlier form of this call, which also held what was only cut at black: asked again of the two lights that are here
        _held(S, folder, json.loads((folder / 'told.json').read_text('utf-8'))['light'])
    return Through(f, S, folder)


def _of_the_merge(f):
    """The rows whose tone is of what the merge showed at a px, and not of the place."""
    return [r['name'] for r in f.rows if made.BELONGS in r]


def _laid_there(a, b):
    """Of two lights, before and after a row: where it laid light, and not where it only cut at black."""
    a, b = np.asarray(a, np.float32), np.asarray(b, np.float32)
    return ((np.abs(a - b) > SAME * np.abs(a) + 1e-7) & ~((a < 0) & (b == 0))).any(-1)


def _by(S, work, f, folder):
    """What each row laid, for every row's light is still in the work folder. held-by.npy: the row that was the last to fill, cover or tone each px for the place's own sake. toned.npy: where a row
    whose tone is of what the merge showed there moved the light by STUMP or more. Gives the names of the rows, and all px that a row of the first sort laid.
    Of a row that changes the light and gives no full-size light, or several, nobody can read here what it laid. The next row's change is its own if it reads the light from before that one, and
    nothing that came of it; for finish.toml says what each reads. Else nobody can tell the two apart: what they laid is held, though the next one says that its tone is of the merge, and both are
    named. Right after a row that gives several lights it is always held."""
    was, last, names, dark = np.rot90(ph.opened(S.master), S.turn), None, [''], []      # dark: of each such row its name, [(row, file) that came of it], masks alone, several lights just now
    by, toned = np.zeros(was.shape[:2], np.uint8), np.zeros(was.shape[:2], bool)
    shape = lambda n: np.load(work / n, mmap_mode='r').shape if n.endswith('.npy') and (work / n).is_file() else ()
    lights = lambda some: [n for n in some if shape(n) == was.shape]
    of = lambda r, came: any(n == file and row in ('', q) for n, _, row in (read.partition(' of ') for read in r['reads']) for q, file in came)

    def told(now, some, of_the_merge):
        names.append(' or '.join(some))
        for y in range(0, len(by), 256):
            on = np.s_[y:y + 256]
            laid = _laid_there(was[on], now[on])
            if of_the_merge:
                far = np.abs(points.root(np.asarray(was[on], np.float32) * WHITE) - points.root(np.asarray(now[on], np.float32) * WHITE)).max(-1)
                toned[on] |= laid & (far >= STUMP)
            else:
                by[on][laid] = len(names) - 1

    said = lambda q: f'{q[0]}, which gives no one light to read,'
    for r in f.rows[:-1]:                               # of a row that was left out, being for another merge, only the light that went past it is there
        full, gave, rule = lights(r['gives']) if r['changes'] == 'light' else [], [(r['name'], n) for n in r['gives']], made.BELONGS in r
        if len(full) != 1:
            for q in dark:                              # what a row made of the files of such a one came of it too
                q[1] += gave if of(r, q[1]) else []
            if r['changes'] == 'light':
                dark.append([r['name'], gave, not full and all(n.endswith('.json') or shape(n) == was.shape[:2] for n in r['gives']), bool(full)])
            continue
        mixed = [q for q in dark if q[3] or of(r, q[1]) or last not in (None, *map(made._file, r['reads']))]
        now, last = np.load(work / full[0], mmap_mode='r'), full[0]
        told(now, [said(q) for q in mixed if rule or not q[2]] + [f'{r["name"]}, {r["mark"]},' if r.get('mark') else r['name']], rule and not mixed)      # a fill inside an outline is the fill's
        was = now
        for q in dark:
            q[3] = False
    end = lights(made._file(q) for q in f.rows[-1]['reads'])[0]
    if dark and end != last:                            # the last row reads the light of such a one
        told(np.load(work / end, mmap_mode='r'), [said(q) for q in dark if not q[2]] or [said(q) for q in dark], False)
    np.save(folder / BY, by)
    np.save(folder / TONED, toned)
    return names, by > 0


def _held(S, folder, light, places=None):
    """Which px a row of the finish filled, covered or toned: there its light stays, whatever is laid. A colour below black that a row only cut at black is none of these:
    nothing was laid there, and it hides nothing. So a px whose only change is that cut is not held. `places`: only these, where a row says that its tone is of the merge."""
    up, now = np.rot90(ph.opened(S.master), S.turn), np.load(folder / light, mmap_mode='r')
    own = np.zeros(up.shape[:2], bool)
    for y in range(0, len(own), 256):
        own[y:y + 256] = _laid_there(up[y:y + 256], now[y:y + 256])
    own &= True if places is None else places
    (folder / HELD).unlink(missing_ok=True)
    with closed.new(folder / HELD) as part, open(part, 'wb') as f:
        np.save(f, own)
    return own


def _keep(run, shas, f, S, folder):
    """What the last row read, its picture, and where a row before it had changed the light of the merge."""
    work, last = run.work, f.rows[-1]
    reads = [made._file(q) for q in last['reads']]
    w, h = S.size
    shape = lambda n: np.load(work / n, mmap_mode='r').shape if n.endswith('.npy') else ()
    light = [n for n in reads if shape(n) == (h, w, 3)]
    if not last.get('program') or len(light) != 1:
        raise Refused(f'the last row of {f.name} reads {len(light)} full-size lights, and one is needed to lay another in its place')
    box = [0, 0]
    if 'margin' in f.card:
        box = [v - f.card['margin'] for v in made._job(work, 'the count', check='counted', file=f.card['animal'])[0]['animal'][1]]
    codes, corner = _picture(work / f.card['pictures'][0], box, S.size)
    np.save(folder / 'picture.npy', codes)
    names, places = _by(S, work, f, folder)
    for n in reads:
        closed.patiently(lambda: os.replace(work / n, folder / n))
    own = _held(S, folder, light[0], places if _of_the_merge(f) else None)
    ph.write(folder / 'told.json', {'reads': reads, 'light': light[0], 'rows': names, 'tones of the merge': _of_the_merge(f), 'frame': box, 'corner': corner, 'same': f.kept.get('pixels') == shas, 'px of its own': int(own.sum())})
