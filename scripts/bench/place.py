"""An agent's own code, run at one place exactly as on the whole picture.

A function gets one thing, `p`, and gives an array of the same shape back:

    def skin(p):
        usual = p.once('usual', numpy.median)
        return p.light * numpy.clip(p.light / usual, 0.25, 1) ** 0.5
"""
import contextlib
import functools
import inspect
import itertools
import types

import numpy as np

from . import closed
from . import photograph as ph

MARGIN = 128                                        # pixels round a place that the code sees and does not give back
STEP = 8                                            # the small copy: one of its pixels for 8 x 8


class Place:
    """What a function of yours gets.

    `p.light`: the light there with its margin, linear, [y, x, red green blue], 1.0 the sensor's white.
    `p.picture`: in its place after the curve, the finished picture there, 0 to 1 as the file codes it.
    `p.at`: the master's x, y of its first pixel. `p.whole`: a small copy of the whole light, one pixel for
    8 x 8. `p.mask`: the mask of `inside=`, or 1. `p.depth`, `p.<name>`: a field or a mask of that name, there.
    `p.once(name, f)`: `f` of the light of the whole subject, reckoned once and written down."""

    def __init__(self, code, rect, values):
        self._code, self._rect = code, rect
        setattr(self, 'picture' if code.after else 'light', values)
        self.at = rect[:2]

    def __getattr__(self, name):
        if name in ('light', 'picture'):
            raise AttributeError(f'this code runs {"after" if name == "light" else "before"} the curve: it has '
                                 f'p.{"picture" if name == "light" else "light"}, and no p.{name}')
        if name.startswith('_'):
            raise AttributeError(name)
        from .field import cut
        if name == 'mask':
            return cut(self._code.inside, self._rect) if self._code.inside is not None else np.float32(1)
        if name == 'whole':
            return small(self._code.S)
        try:
            from .field import field
            return cut(field(self._code.S, name), self._rect)
        except LookupError as why:
            raise AttributeError(str(why)) from None

    def once(self, name, f):
        """`f` of the light of the whole subject, [n, red green blue], reckoned once and written down."""
        return self._code.once(name, f)


class Code:
    """A function with what it was given: where it acts, its margin, its handles."""

    def __init__(self, S, f, *, after=None, inside=None, margin=None, handles=None, strength=1.0):
        if after not in (None, 'curve'):
            raise ValueError("after= takes 'curve'; without it the code runs before the curve, on linear light")
        self.S, self.f, self.after, self.inside = S, f, after, inside
        # a tool of the shelf says how far it must see; the largest that any step here asks for is given
        self.margin = max([MARGIN if margin is None else int(margin), *_asked([f, handles])])
        self.bare = _wants_the_array(f)
        self.handles, self.strength = dict(handles or {}), float(strength)
        self.name = getattr(f, '__name__', type(f).__name__)
        self.key = ph.digest(identity(f), after, self.margin, identity(self.handles), self.strength,
                             identity(np.asarray(inside)) if inside is not None else None)
        marks = getattr(f, 'marks', None)           # what a finished place says of the merge it was made of
        self.marks = list(marks) if isinstance(marks, (list, tuple)) else []
        # A function that calls such a place says so before it runs: where its pixels are kept it does not run again.
        self.marks += [m for m in dict.fromkeys(_marks_under([f, self.handles])) if m not in self.marks]
        self._source = None                         # the finished picture under it, when it runs after the curve
        self.beneath = None                         # before it: the master with the layers of the history under it
        self.measured = {}                          # what `once` gave to this function, by name

    @property
    def numbers(self):
        """What the function ran with, in words: its handles and what it takes by default, and how strongly it was laid in."""
        try:
            its = [p for p in inspect.signature(self.f).parameters.values()][1:]
        except (TypeError, ValueError):
            its = []
        given = {p.name: p.default for p in its if p.default is not p.empty} | self.handles
        words = [f'{k} {v:g}' if isinstance(v, (int, float, np.number)) and not isinstance(v, bool) else
                 f'{k} {v!r}' if v is None or isinstance(v, (bool, str)) and len(repr(v)) < 40 else
                 f'{k} {type(v).__name__}{list(np.shape(v)) if np.ndim(v) else ""}' for k, v in given.items()]
        return ', '.join(words + [f'strength {self.strength:g}'] * (self.strength != 1) + ['inside a mask'] * (self.inside is not None))

    def _values(self, rect):
        x, y, w, h = rect
        if self.after:
            return self._source(rect).astype(np.float32) / 65535
        if self.beneath is not None:
            return self.beneath(rect)
        return np.array(self.S.light[y:y + h, x:x + w], np.float32)

    def made(self, rect, margin=None):
        """What the code makes of an upright rectangle that lies within the picture, and what was there before."""
        m = self.margin if margin is None else margin
        x, y, w, h = rect
        W, H = self.S.size
        x0, y0, x1, y1 = max(0, x - m), max(0, y - m), min(W, x + w + m), min(H, y + h + m)
        grown = (x0, y0, x1 - x0, y1 - y0)
        before = self._values(grown)
        given = before.copy() if self.bare else Place(self, grown, before.copy())
        out = np.asarray(self.f(given, **self.handles))
        if np.iscomplexobj(out):
            raise ValueError(f'{self.name} gave complex numbers, and light has none. Take .real, or np.abs, of what you mean')
        out = out.astype(np.float32, copy=False)
        if out.shape != before.shape:
            raise ValueError(f'{self.name} got {before.shape} and gave {out.shape} back. It must give the shape '
                             'that it got, the margin too; the margin is cut off for you.')
        if not np.isfinite(out).all():
            j, i = np.argwhere(~np.isfinite(out).all(2))[0]
            raise ValueError(f'{self.name} gave no number at x {x0 + i}, y {y0 + j}. Is something divided by a light '
                             'of 0, or a root taken of a light below 0?')
        cut = np.s_[y - y0:y - y0 + h, x - x0:x - x0 + w]
        return out[cut], before[cut]

    def run(self, rect, margin=None):
        """The same as the picture gets it: inside its mask, at its strength."""
        out, before = self.made(rect, margin)
        if self.inside is not None or self.strength != 1:
            from .field import cut as there
            share = np.float32(self.strength)
            if self.inside is not None:
                share = share * there(self.inside, rect)
                share = share[..., None]
            out = before + (out - before) * share
        return out

    def reaches_further(self, rect):
        """Does the code need more of its surroundings than its margin gives? Then a crop is not the whole."""
        a, b = self.run(rect), self.run(rect, 2 * self.margin + 16)
        return float(np.abs(a - b).max()) > 2e-6 * max(1e-3, float(np.abs(a).max()))

    def once(self, name, f):
        from .field import subject
        mask, _ = subject(self.S)
        key = ph.digest(ph.fingerprint(self.S.master), identity(f), name, STEP,
                        np.asarray(mask).tobytes(), self.after and self._source.key, *([self.beneath.key] if self.beneath else []),
                        identity(np.asarray(self.inside)) if self.inside is not None else None)
        file = self.S.folder / 'once' / f'{key}.npy'
        if file.is_file():
            value = np.load(file)
        else:
            if self.after:
                self._source.picture.whole()
            light, words = self._subject()
            value = np.asarray(f(light))
            if value.dtype == object:
                raise TypeError(f'p.once({name!r}, ...): the function must give a number or an array')
            file.parent.mkdir(exist_ok=True)
            closed.keep(file, lambda f: np.save(f, value))
            shown = np.array2string(value, precision=5, threshold=6)
            print(f'  once: {name} = {shown}, over {len(light) / 1e6:.1f} million pixels, {words}')
        self.measured[name] = value.tolist() if value.size <= 64 else f'an array of {value.shape}'
        return value[()]

    def _subject(self):
        from .field import cut, subject
        mask, words = subject(self.S)
        if self.inside is not None:
            words += ', inside the mask'
        W, H = self.S.size
        out = []
        for y in range(0, H, 512):
            rect = (0, y, W, min(512, H - y))
            keep = cut(mask, rect) > .5
            if self.inside is not None:
                keep &= cut(self.inside, rect) > .5
            if keep.any():
                out.append(self._values(rect)[keep])
        if not out:
            raise ValueError('there is no pixel to measure: the subject and the mask have nothing in common')
        return np.concatenate(out), words


def small(S):
    """The light of the whole, one pixel for 8 x 8, upright."""
    file = S.folder / 'small' / f'{ph.fingerprint(S.master)[:20]}.npy'
    if not file.is_file():
        a = ph.opened(S.master)
        h, w = (n // STEP * STEP for n in a.shape[:2])
        out = np.concatenate([a[y:y + 64 * STEP][:h - y, :w].reshape(-1, STEP, w // STEP, STEP, 3).mean((1, 3))
                              for y in range(0, h, 64 * STEP)]).astype(np.float32)
        file.parent.mkdir(exist_ok=True)
        closed.keep(file, lambda f: np.save(f, out))
    from .field import Field
    a = np.rot90(np.load(file), S.turn)
    return Field.of(a, S, STEP, 'a small copy of the light')


def _wants_the_array(f):
    """A tool of the shelf whose first argument is not called p takes light itself."""
    if not _printed(f):
        return False
    try:
        return next(iter(inspect.signature(f).parameters), 'p') != 'p'
    except (TypeError, ValueError):
        return False


def _marks_under(what):
    """The marks of every finished place and of every merge by a rule that a function takes from around it."""
    from . import Folded
    from .finish import Finish
    from .overlay import _held
    from .rule import marks_of_light
    for w in _held(what):                           # by their kind: an object of somebody's own may answer to any name
        if isinstance(w, Finish):
            yield from w.marks
        elif isinstance(w, Folded) and getattr(w, 'rule', None):
            yield from marks_of_light(w, True)


def _printed(what):
    """The fingerprint that a tool carries, if it does."""
    h = getattr(what, 'hash', None) if callable(what) and not isinstance(what, type) else None
    return h if isinstance(h, str) else None


def _asked(what):
    """Every margin that a function, or anything it leans on, asks for."""
    margins = (getattr(w, 'margin', None) for w in leans_on(what) if callable(w))
    return [int(np.ceil(m)) for m in margins if isinstance(m, (int, float)) and not isinstance(m, bool)]


def leans_on(what, _seen=None):
    """A function and all that it takes from around it: what it calls, what its closures hold, lists and dicts of those."""
    seen = _seen if _seen is not None else {}
    if id(what) in seen or isinstance(what, (types.ModuleType, type, np.ndarray, str, bytes, int, float, type(None))):
        return
    seen[id(what)] = what
    yield what
    inner = []
    if isinstance(what, types.FunctionType):
        inner = [what.__globals__.get(n) for n in _names(what.__code__)]
        for c in what.__closure__ or ():
            with contextlib.suppress(ValueError):   # a cell that is not filled yet
                inner.append(c.cell_contents)
        inner += [what.__defaults__, what.__kwdefaults__]
    elif isinstance(what, types.MethodType):
        inner = [what.__func__, what.__self__]
    elif isinstance(what, functools.partial):
        inner = [what.func, what.args, what.keywords]
    elif isinstance(what, dict):
        inner = list(what.values())
    elif isinstance(what, (list, tuple, set, frozenset)):
        inner = list(what)
    for w in inner:
        yield from leans_on(w, seen)


def identity(what, _deep=0):
    """What makes a function what it is: its code, and the values that it takes from around it. A value that
    cannot be told apart from others makes the function a new one in each process, and never an old one."""
    if what is None or isinstance(what, (bool, int, float, str, bytes, complex)):
        return repr(what)
    if isinstance(what, np.generic):
        return repr(what)
    if _printed(what):                              # a tool of the shelf: its text, whoever loaded it and when
        return ph.digest('tool', getattr(what, 'name', ''), _printed(what))
    if isinstance(what, functools.partial):
        return ph.digest('partial', [identity(w, _deep + 1) for w in (what.func, what.args, what.keywords)])
    if isinstance(what, np.ndarray):
        return ph.digest(str(what.dtype), what.shape, np.ascontiguousarray(what).tobytes())
    if isinstance(what, (list, tuple, set, frozenset)):
        items = [identity(w, _deep + 1) for w in what]
        return ph.digest(type(what).__name__, sorted(items) if isinstance(what, (set, frozenset)) else items)
    if isinstance(what, dict):
        return ph.digest('dict', [[identity(k), identity(v, _deep + 1)] for k, v in what.items()])
    if isinstance(what, types.ModuleType):
        return f'module {what.__name__} {getattr(what, "__version__", "")}'
    if isinstance(what, types.MethodType) and _deep < 9:
        return ph.digest(identity(what.__func__, _deep + 1), identity(vars(what.__self__), _deep + 1)
                         if hasattr(what.__self__, '__dict__') else repr(what.__self__))
    if isinstance(what, types.FunctionType) and _deep < 9:
        around = {n: what.__globals__[n] for n in _names(what.__code__) if n in what.__globals__
                  and what.__globals__[n] is not what}
        cells = [c.cell_contents for c in what.__closure__ or () if c.cell_contents is not what]
        return ph.digest(_text(what.__code__), identity(around, _deep + 1), identity(cells, _deep + 1),
                         identity(what.__defaults__, _deep + 1), identity(what.__kwdefaults__, _deep + 1))
    if inspect.isbuiltin(what) or isinstance(what, (np.ufunc, type)) or type(what).__module__ == 'numpy':
        return f'{getattr(what, "__module__", "")}.{getattr(what, "__qualname__", repr(what))}'
    return f'{type(what)} {next(_unknown)} {_process}'


_process, _unknown = np.random.SeedSequence().entropy, itertools.count()


def _names(code):
    names = set(code.co_names)
    for c in code.co_consts:
        if isinstance(c, types.CodeType):
            names.update(_names(c))
    return sorted(names)


def _text(code):
    return ph.digest(code.co_code, list(code.co_names), list(code.co_varnames),
                     [_text(c) if isinstance(c, types.CodeType) else repr(c) for c in code.co_consts])
