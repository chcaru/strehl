"""An opened place, merged again and carried to the finished picture by the engine's own code.

The work is `strehl window --finish`: the glint layer, the restoration and the colour, over the window's planes, with
the few numbers that belong to the whole picture handed over from the render that filled the window. The record is
`experiments/agent-toolbox-build/s1/window-finish.md`."""
import json
import pathlib
import shutil
import tempfile

import numpy as np

from . import _aloud, _environment, _filled_with, _other, _picture, _program, _run, _same_place, _upright, _warned, _which, _whose
from . import arrays as _arrays
from .help import call
from .rule import marks_of_light


class Finish:
    """A place carried to the finished picture. `light`: linear, 1.0 the sensor's white, [i, j, red green blue]. It
    is what a whole render's master holds there if that render's own merge and own numbers went in. `merge`: the
    merge it was made from, in sensor steps, None where you gave it. It is a function too: look and develop take it
    as they take one of yours, and then the photograph's own light stands round the place. `measured` says where the
    whole picture's numbers came from. `edge` says from how many pixels off a cut edge on it is true: 256 where you
    gave the render's own merge, 896 where the merge was folded anew. The nearest 256 are left out. `where` as for a
    window. `about` has the engine's notes, `said` its lines, `warnings` what it warned of. `marks` says what a merge that you
    gave is: by which rule, or only that it was handed in; [] for the engine's own. develop writes them beside the file."""

    merge = _lying = _numbers_from = None
    _made_from = 'light that nobody named'                # in words, for the foot of a sheet
    marks = ()

    def __init__(self, w, about, said, lying):
        self._w, self.about, self.said, self.warnings = w, about, said, _warned(said)
        self._place_of = _whose(w)
        self.edge, out = about['true_from_border'], about['left_out']
        self.measured = about['measured']
        x, y, wide, high = w._rect
        # Beside a cut edge the engine lacked what lies beyond it. The picture's own edge is no cut.
        left, top = (out if at else 0 for at in (x, y))
        right, bottom = (n - (out if at + n < all_ else 0)
                         for at, n, all_ in ((x, wide, w._size[0]), (y, high, w._size[1])))
        px, py, pw, ph = w._place
        if px < x + left or py < y + top or px + pw > x + right or py + ph > y + bottom:
            raise ValueError(f'this place lies within {out} pixels of a cut edge of what was kept, and is not true there. '
                             'w.inner is all of the window that lies far enough in; or open it again with a smaller size, or with its middle further in')
        beyond = ((px + pw, x + wide, w._size[0]), (py + ph, y + high, w._size[1]))
        off = min([at - side for at, side in ((px, x), (py, y)) if side]
                  + [end - at for at, end, all_ in beyond if end < all_], default=self.edge)
        if off < self.edge:
            _aloud(f'this place lies {off} pixels from a cut edge of what was kept, and a merge folded anew is the '
                   f'whole render\'s only from {self.edge} on. Nearer, the light from beyond the cut is missing: '
                   'beside bright glints that was up to some thousands of 65535. Look for differences between two '
                   'recipes, or give light=w.whole')
        self._at = _upright((x + left, y + top, right - left, bottom - top), w._size, w.turn)
        self._all = np.rot90(lying[top:bottom, left:right], w.turn)
        self.light = w._stand(lying)

    def where(self, i, j):
        """The address (x, y) of row i, column j in the full-size upright picture."""
        return self._w.where(i, j)

    def __call__(self, p):
        """The photograph's light at p, with this place laid into it."""
        if self.marks:                              # a function of yours may have called this one
            p._code.marks += [m for m in self.marks if m not in p._code.marks]
        size = tuple(p._code.S.size)
        mine = tuple(self._w._size[::-1] if self._w.turn % 2 else self._w._size)
        if size != mine:
            raise ValueError(f'the window is of a picture of {mine[0]} x {mine[1]} pixels, and this photograph has '
                             f'{size[0]} x {size[1]}')
        out = p.light.copy()
        (px, py), (x, y, w, h) = p.at, self._at
        x0, y0, x1, y1 = max(px, x), max(py, y), min(px + out.shape[1], x + w), min(py + out.shape[0], y + h)
        if x0 < x1 and y0 < y1:
            its, beneath = self._all[y0 - y:y1 - y, x0 - x:x1 - x], getattr(p._code, 'beneath', None)
            # The layers before the curve lie over the master, and so over what stands here in its place.
            out[y0 - py:y1 - py, x0 - px:x1 - px] = its if beneath is None else beneath.over_it(its.copy(), (int(x0), int(y0), int(x1 - x0), int(y1 - y0)))
        return out

    def __repr__(self):
        h, w = self.light.shape[:2]
        # A file says itself how its numbers were found, such as by a fit: no whole render's bits then.
        says = f', which says: {self.about["measured_from"]}' if self.measured == 'a file handed in' else ''
        return (f'{w} x {h} pixels at {self.where(0, 0)}, finished; the whole picture\'s numbers come from '
                f'{self.measured}{says}. {self.marks and "Of " + ", ".join(self.marks) + ". " or ""}{"".join(f"{t}. " for t in _arrays.smoothed(getattr(self._w, "about", {})))}'
                'look([S, this], at=...) shows it as the photograph would')


def _lying(w, light):
    """Upright light of the place, or of all that was kept, as the engine takes it: site planes over the window. What
    lies round the place is the whole render's merge."""
    if isinstance(light, Finish):
        raise ValueError('light= is a merge, in sensor steps, and this place is finished already')
    if getattr(light, '_called', '') in ('picture', 'photograph'):
        raise ValueError(f'light= is a merge, in sensor steps, and this is a {light._called}, which is finished already')
    _same_place(w, light)
    light = np.asarray(getattr(light, 'light', light), np.float32)     # or what fold or replay gave
    sites, all_of_it = w.about['sites'], w._rect[2:][::-1 if w.turn % 2 == 0 else 1]
    if len(sites) != 12:
        raise ValueError('light= needs a stack of four shots a plane: this one is of single shots')
    if light.shape == (*w.shape, 3):
        whole = np.fromfile(w.folder / 'whole.f32', '<f4').reshape(len(sites), *w.about['rect'][3:1:-1])
        all_ = _picture(w, whole)
        x, y = (w._place[q] - w._rect[q] for q in (0, 1))
        all_[y:y + w._place[3], x:x + w._place[2]] = np.rot90(light, -w.turn)
    elif light.shape == (*all_of_it, 3):
        all_ = np.rot90(light, -w.turn)
    else:
        raise ValueError(f'light= is the merge of this place, {(*w.shape, 3)}, or of w.wide, {(*all_of_it, 3)}. '
                         f'It has {light.shape}')
    return np.array([all_[dy::2, dx::2, c] for dx, dy, c in sites], '<f4')


def _how_to_fill(w):
    """What gives a window its missing finish.json. Only when asked for: it is a whole render."""
    if _arrays.again(w):
        return _arrays.again(w) + '.'
    if not w._note:
        return 'This one was opened by its folder. window(the folder of the shots, at=...) fills one that has its numbers.'
    return ('The same call as window(..., again=True) renders the whole stack once more, keeps the planes that lie '
            'there, and writes the numbers beside them. help("window") says what that costs. Without again=True nothing '
            'is rendered.')


def _made_from(w, recipe, light, measured=None, alone=False, same_build=True):
    """What a finished place was made from, in words: its light, the switches, and what else makes it no whole render's."""
    source = getattr(light, '_merged', getattr(light, '_source', None))
    here = _filled_with(w)
    its = getattr(light, '_filled', here)                   # the same place may have been filled twice, and the merge be of the other
    return (("the window's own merge" if light is None else f'a {source}' if source else 'light that was handed in without a source')
            + _other(w, recipe, named=light is not None) + its
            + ('' if its == here else ', and finished in ' + (here[len(', in '):] or 'a window filled plainly'))
            + (', with the whole picture\'s numbers from a file that was handed in' if measured else '')
            + (", with the lens's blur measured on this place alone" if alone else '')
            + ('' if same_build else ', for a look only: another build filled the window'))


def _unrestored(w, measured, to):
    """The whole picture's numbers with no restoration among them, as a file for the program."""
    file = pathlib.Path(measured or w.folder / 'finish.json')
    if not file.is_file():
        raise RuntimeError(f'this window holds no finish.json, and without= changes one: give measured=. {_how_to_fill(w)}')
    to.write_text(json.dumps(json.loads(file.read_text('utf-8')) | {'restoration': 'Off', 'key': None}), 'utf-8')
    return to


@call
def finish(w, recipe=None, *, light=None, without=None, on='card', measured=None, alone=False, camera=None, filled_by=None):
    """Takes an opened place on to the finished picture: glint layer, restoration, colour.

    When: This merge is better. Will the finished picture show it, or does a later step undo it?
    Changes: nothing. It is a try: neither the window, the photograph nor any file is touched. It never asks.
    Group: Beside the calls
    Asked as: after the restoration, restoration off, without the restoration, unsharpened, finished place, as the photograph will show it, glint layer switch, does the
        restoration bring it back, sharpened, my own merge as a photograph, without a whole render
    Arguments:
        w (a window): what `window` gave.
        recipe (engine switches, {name: value}): as in `fold`, and also those of the glint layer and of the
            restoration's own filter. One of these two that is not named stands as the window was filled under.
            STREHL_RESTORE_FROM names a file that another render left (its master's name with .finish.json, or the
            finish.json of a window): its restoration is taken in place of this window's.
        light (a merge of your own): finished in place of the engine's: what fold or replay gave, or an array. In sensor
            steps, the shape of w's place, or of w.wide's. Round a place it is the whole render's merge. Then the
            recipe takes only switches that act after the merge. Give the merge itself, not its .light: it knows its place, so
            that of another one is refused, and .marks names its rule. Of an array .marks says that it was handed in, not timed,
            not cleared. develop writes that beside the file.
        without ('restoration'): leaves the restoration out. The glint layer has a switch for that, STREHL_GLINT_LAYER=off.
        on ('card' or 'processor'): where the merge and the restoration's filter are worked out.
        measured (a file): the whole picture's numbers, for a window that holds none of its own, or to try others.
        alone (True or False): measures the lens's blur anew, on this window alone. A switch of that measurement
            asks for it. The whole picture gives another measure, so this light is no whole render's.
        camera (a name and an ISO): of a window that an older build filled, as in 'ILCE-7CR:100'.
        filled_by (a build's name): for a window that another build filled, for a look only.
    Example:
        import numpy
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['pit'], size=200, store=m.store)
        a = finish(w)                                    # what the master holds there
        b = finish(w, w.recipe | {'STREHL_GLINT_LAYER_RADIUS': '8'})
        print(abs(b.light - a.light).max() * 65535)      # how much the switch did, of 65535
        numpy.hstack([a.light, b.light]) * 4000
    Gives: a finished place: .light is the linear light there, .merge what it was made from, None where you gave light=. It is a whole render's
        master to the bit on two conditions: the merge is that render's own (light=w.whole), and so are the numbers
        (.measured names the render that filled the window). Folded anew by the same recipe it was within 0.3 of
        65535 on stacks that a program drew, from .edge pixels off a cut edge on. With numbers recovered from a
        master by a fit, as for three windows that an older build filled, today's recipe came within 23, 213 and 11
        of 65535 at the places judged there. That is a preview made of kept shots, not that render's pixels.
        look([S, a], at=(x, y)) shows it beside the photograph S as Develop draws both, and develop(a, name=...)
        keeps it. Layers of S before the curve lie over it as over the photograph. S must be of the same size and placing. .measured says whose numbers were used, and .edge from
        how many pixels off a cut edge it is true: 256 with light=w.whole, 896 for a merge folded anew. Nearer, it
        warns. w.inner opens all of a kept window that it takes, up to 256 px from its cut edges.
        .warnings lists what the engine warned of on the way, in its own words, and they are printed too.
    Costs: a fold, and seconds more. It takes no lock, as `fold` does not: see its page. On the card it took 6.3 GB of
        commit at its peak, for windows of 151 planes, 4344 x 2478 pixels, and 182 planes, 2004 x 1800. A wider place
        takes more.
    Cannot: work without the numbers of the whole picture. Where a window has lost its finish.json, the refusal says so,
        and the same call of `window` with again=True renders the stack once more and writes it; or give measured=.
        Be the photograph. Develop's tone, the ground key and the edge of pure colour are measured on the whole
        picture, and look takes them from S. Repeat a render that did more between the merge and the
        master, such as a guide tone: it is refused.
        Know a setting that is no part of what a window is, such as the photograph's exposure: a second render into the
        same window writes finish.json anew, and then the numbers are the last render's.
    Not yet:
        shots: what acts before the merge is settled when a window is filled: window(switches=...).
    Near: fold, replay, look, develop
    """
    if without not in (None, 'restoration'):
        raise ValueError(f"without= is 'restoration' here, not {without!r}. A part of the merge is left out by fold(w, without=...), and "
                         'finish(w, light=...) carries that on')
    if without and alone:
        raise ValueError('alone=True measures the lens for the restoration, and without= leaves that out: take one of the two')
    if without and (recipe or {}).get('STREHL_RESTORE_FROM'):
        raise ValueError('STREHL_RESTORE_FROM gives a restoration, and without= leaves that out: take one of the two')
    _arrays.finished(w)
    out = pathlib.Path(tempfile.mkdtemp(prefix='finish-', dir=w.store))
    try:
        given = measured
        if without:
            measured = _unrestored(w, measured, out / 'numbers.json')
        cmd = [_program(w.program), 'window', w.folder, '--on', on, '--finish', '--out', out / 'fold']
        # With a merge of your own nothing folds, so only what acts after it is taken.
        cmd += ['--as-filled'] if recipe is None else []
        for name, value in (recipe or {}).items():
            cmd += ['--set', f'{name}={value}']
        marks = []
        if light is not None:
            lying = _lying(w, light)
            marks = marks_of_light(light, lying.tobytes() == (w.folder / 'whole.f32').read_bytes())
            lying.tofile(out / 'light.f32')
            cmd += ['--light', out / 'light.f32']
        marks = [*getattr(w, 'marks', ()), *marks]
        numbers = pathlib.Path(measured or w.folder / 'finish.json')
        numbers = json.loads(numbers.read_text('utf-8')) if numbers.is_file() else {}
        numbers = {k: numbers.get(k) for k in ('gains', 'matrix')}      # what leads its colours back to the camera's
        cmd += ['--measured', pathlib.Path(measured).resolve()] if measured else []
        cmd += ['--alone'] if alone else []
        cmd += ['--camera', camera] if camera else []
        cmd += ['--filled-by', filled_by] if filled_by else []
        try:
            said = _run(cmd, _environment(w.store, {}), out / 'log.txt')
        except RuntimeError as why:
            said = str(why)
            if 'Fill the window again' in said:                     # the engine found it damaged
                w._forget()
            if 'holds no finish.json' in said:                      # its planes are sound, so its note stays
                said += '\n' + _how_to_fill(w)
            raise RuntimeError(_which(said)) from None
        import tifffile
        told = json.loads((out / 'fold/fold.json').read_text())
        if not told['same_build']:
            _aloud(f'for a look only: another build filled this window, {w.build}')
        about = told['finished'] if light is not None else told[on]['finished']
        lying_light = tifffile.imread(out / 'fold' / about['file'])
        a = Finish(w, about, said, lying_light)
        a._made_from = _made_from(w, recipe, light, given, alone, told['same_build']) + (', without the restoration' if without else '')
        a.marks, a._lying, a._numbers_from = marks, lying_light, numbers
        if light is None:
            flat = np.fromfile(out / f'fold/light-{on}.f32', '<f4').reshape(-1, *w.about['rect'][3:1:-1])
            a.merge = w._stand(_picture(w, flat))
        return a
    finally:
        shutil.rmtree(out, ignore_errors=True)
