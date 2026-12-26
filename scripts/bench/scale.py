"""How large a thing is: micrometres a pixel of the master, and how anybody knows. No call lives here.

Strehl keeps one scale for each subject (`ScaleCalibration` in crates/strehl-ui/src/catalog-subjects.rs), as

    {"um_per_px": 4.1, "source": {"kind": "measured", "slide": "stage micrometre"}}
    {"um_per_px": 1.88, "source": {"kind": "entered", "magnification": 2.0, "pitch_um": 3.76}}

The bench speaks the same form and the same two words. `scale` in stacks.json is a copy of that, for a photograph
whose subject has one; `S.scale = ...` keeps one here. Where both are there and differ, both are told.

**A scale is a claim about one master, for the pixels of another one may be larger.** The one kept here holds the master's SHA-256;
the one in stacks.json says "master": a name that `renders(S)` prints. No other master gets a length from it.
"""
import math

import numpy as np

from . import photograph as ph

SUBJECT = 'the subject in Strehl'
APART = 0.01                                        # two scales further apart than this disagree


class Scale:
    """A scale: `um`, micrometres a pixel of the upright master; `source`, in Strehl's own form; `by`, who set it; `error`,
    a share of it, or None where nobody worked it out; `found`, what a measurement here was made on, or None where somebody typed the
    number; `master`, the SHA-256 of the master that it was said of, and `size`, that one's width and height as it lies; `also`,
    another scale of the same master that differs, or None."""

    _called = 'scale'

    def __init__(self, um, source, error=None, found=None, by=None, whose=None, master=None, size=None):
        self.um, self.source, self.by, self.error, self.found, self.whose = float(um), source, by, error, found, whose
        self.also, self.master, self.size = None, master, size and tuple(size)
        if not (math.isfinite(self.um) and 0 < self.um <= 1e6):
            raise ValueError('a scale is a positive number of micrometres a pixel')
        if source.get('kind') == 'entered':
            if not (0 < source['magnification'] <= 1000 and 0 < source['pitch_um'] <= 100):
                raise ValueError('a magnification lies between 0 and 1000, a pixel pitch between 0 and 100 micrometres')
            if abs(self.um - source['pitch_um'] / source['magnification']) > 1e-9 * self.um:
                raise ValueError('an entered scale is the pixel pitch divided by the magnification')
        elif source.get('kind') != 'measured':
            raise ValueError("a scale is 'measured' or 'entered', as in Strehl")

    @classmethod
    def of(cls, what, by=None, whose=None, S=None):
        """A scale from what somebody typed: a number, dict(magnification=, pitch_um=), or Strehl's own form. `S` is the photograph whose
        master it is said of."""
        out = cls._typed(what, by, whose, S)
        if S is not None:
            out.master, out.size = ph.fingerprint(S.master), S.lying
        return out

    @classmethod
    def _typed(cls, what, by, whose, S):
        if isinstance(what, cls):
            if S is not None and what.master != ph.fingerprint(S.master):           # it was said of another, and is given to this one
                if what.size and sorted(what.size) != sorted(S.lying):
                    raise ValueError(f'that scale was said of a master of {what.size[0]} x {what.size[1]} pixels, and this one has {S.lying[0]} x '
                                     f'{S.lying[1]}: a pixel of the two is not the same')
                return cls(what.um, what.source, what.error, None, by, None)
            return cls(what.um, what.source, what.error, what.found, what.by, None)
        if isinstance(what, (int, float)) and not isinstance(what, bool):
            return cls(what, {'kind': 'measured', 'slide': ''}, by=by, whose=whose)
        what = dict(what)
        if 'line' in what or 'between' in what:
            return cls(*_from_slide(S, **what), whose=whose, by=by)
        if set(what) == {'magnification', 'pitch_um'}:
            return cls(what['pitch_um'] / what['magnification'], {'kind': 'entered', **what}, by=by, whose=whose)
        wrong = set(what) - {'um_per_px', 'slide', 'source', 'by', 'error'}
        if 'um_per_px' in what and not wrong:
            source = what.get('source') or {'kind': 'measured', 'slide': what.get('slide', '')}
            return cls(what['um_per_px'], source, what.get('error'), None, what.get('by') or by, whose)
        raise TypeError((f'a scale has no {sorted(wrong)[0]!r}. ' if 'um_per_px' in what else '') +
                        'S.scale takes micrometres a pixel, as 4.1; or dict(um_per_px=4.1, slide="stage micrometre"); or '
                        'dict(magnification=2, pitch_um=3.76); or a slide: dict(slide="stage micrometre", of=its photograph, line=((x, y), (x, y)), '
                        'every=100), or dict(slide=..., between=((x, y), (x, y)), um=1000)')

    @classmethod
    def kept(cls, note):
        """One that this bench wrote down itself."""
        return cls(note['um_per_px'], note['source'], note.get('error'), note.get('found'), note.get('by'), 'the bench', note.get('master'),
                   note.get('size'))

    def note(self):
        return {'um_per_px': self.um, 'source': self.source, 'by': self.by, 'error': self.error, 'found': self.found,
                'master': self.master, 'size': self.size and list(self.size)}

    @property
    def how(self):
        """How it is known, in a few words for a page."""
        s = self.source
        if s['kind'] == 'entered':
            return f'entered, not measured: {s["magnification"]:g} times, pixels of {s["pitch_um"]:g} µm'
        slide, good = s.get('slide'), f', good to {self.error * 100:.2g} in 100' if self.error else ''
        if self.found:
            return f'measured on {slide}, {self.found}{good}'
        if self.whose == SUBJECT and slide:         # Strehl writes a slide's name only where somebody measured one there
            return f'measured on {slide}, as Strehl keeps it{good}'
        return f'given by {self.by or "somebody"}, ' + (f'who names {slide}' if slide else 'and nobody said how it is known') + good

    @property
    def said(self):
        """All that is known of it."""
        also = self.also
        return f'1 px is {self.um:.4g} µm, {self.how}' + (
            f". {also.whose[0].upper() + also.whose[1:]} says {also.um:.4g} µm, {also.how}: they differ by "
            f'{abs(also.um / self.um - 1) * 100:.2g} in 100, and only one can be right' if also else '')

    __repr__ = lambda self: self.said


# ---- a slide ----

def _from_slide(S, slide, of=None, line=None, every=None, between=None, um=None):
    """(micrometres a pixel, Strehl's form of where that comes from, its error as a share, what was measured) from a photograph of a slide with
    rulings. With `line` it finds every ruling that the line crosses, `every` micrometres apart, and fits them all. Measured it is only on the
    master of that photograph, as large as the master of S: of any other array nobody knows how many pixels of a master lie under one of its
    own. With `between` somebody read two places, `um` apart, each to a pixel, and nobody can tell in what. The error holds 95 times
    in 100, and knows nothing of an error of the slide itself."""
    if not str(slide).strip():
        raise ValueError("slide= names it: 'stage micrometre', or what is written on it")
    source = {'kind': 'measured', 'slide': str(slide).strip()}
    if between is not None:
        if um is None or not um > 0 or line is not None:
            raise TypeError('between= is two places on the slide, and goes with um=, how far they are apart')
        long = float(np.hypot(*np.subtract(*np.asarray(between, float))))
        if long < 50:
            raise ValueError(f'the two places are {long:.0f} pixels apart: read to a pixel each, that is no measurement. Take rulings that are '
                             'further apart')
        return um / long, source, 2 / long
    if of is None or every is None or not every > 0:
        raise TypeError('line= crosses the rulings of a slide: it goes with of=, the photograph of the slide or an array of it, and every=, '
                        'micrometres from one ruling to the next')
    T, a = (getattr(of, 'S', None), of) if isinstance(of, np.ndarray) else (of, None)
    sure = T is not None and (a is None or is_master(a, T))
    if sure and S is not None and sorted(T.lying) != sorted(S.lying):
        raise ValueError(f'the master of the slide has {T.lying[0]} x {T.lying[1]} pixels, and this one {S.lying[0]} x {S.lying[1]}: a pixel of the '
                         'two is not the same. Take a master of the slide that was merged as this one was')
    step = float(getattr(a, 'step', None) or 1) if a is not None else 1.0
    if a is None:
        a = T.light
    far, tilt = _rulings(a, *np.asarray(line, float))
    n = np.arange(len(far))
    each, first = np.polyfit(n, far, 1)
    rest = far - (first + each * n)
    error = 2 * float(np.sqrt((rest ** 2).sum() / (len(n) - 2) / ((n - n.mean()) ** 2).sum()) / each)
    if np.abs(rest).max() > .05 * each:
        i = int(np.abs(rest).argmax())
        raise ValueError(f'the rulings do not stand at even distances: number {i + 1} of {len(n)} is off by {abs(rest[i]) / each * 100:.0f} in 100 of '
                         'one. Is one missing, or does the line cross a number? Take a part where they are even, or read two: between=')
    return every / (each * math.cos(tilt)) / step, source, max(error, .0002), f'over {len(n)} rulings {every:g} µm apart' if sure else None


def _rulings(a, p, q):
    """The rulings that a line from p to q crosses: how far along it each lies, in pixels, and by how much the line is not square to
    them, as an angle. That comes from two strips, one on each side of the line, each as wide as one ruling is from the next: wider
    ones could take a ruling for its neighbour."""
    long = float(np.hypot(*(q - p)))
    if long < 50:
        raise ValueError(f'the line is {long:.0f} pixels long: draw it over as many rulings as the slide shows')
    strip = _strip(a, p, q, long, 6)
    sign = _dark_or_light(strip.mean(0))
    whole = _dips(strip.mean(0), sign)
    if len(whole) >= 5:
        apart = float(np.median(np.diff(whole)))
        _alike(strip.mean(0), sign, apart, whole)
        half = int(np.clip(apart, 6, 200))
        strip = _strip(a, p, q, long, half)
        upper, lower = _dips(strip[:half].mean(0), sign), _dips(strip[half:].mean(0), sign)
        pairs = [(o - v) / half for v in upper for o in lower if abs(o - v) < .5 * apart]
        tilt = math.atan(float(np.median(pairs))) if pairs else math.pi
        if abs(tilt) > math.radians(15):
            raise ValueError('the line is not square to the rulings: draw it across them, within 15 degrees')
        again = _dips(strip.mean(0), sign)
        return (again if len(again) == len(whole) else whole), tilt
    raise ValueError(f'{len(whole)} rulings were found on the line, and five are the least. Read two yourself: between=')


def _strip(a, p, q, long, half):
    """The light beside the line, `half` pixels to each side, read every quarter of a pixel along it."""
    import cv2
    u, along, across = (q - p) / long, np.arange(0, long, .25), np.arange(-half, half) + .5
    x = p[0] + u[0] * along[None] - u[1] * across[:, None]
    y = p[1] + u[1] * along[None] + u[0] * across[:, None]
    if x.min() < 0 or y.min() < 0 or x.max() > a.shape[1] - 1 or y.max() > a.shape[0] - 1:
        raise ValueError('the line, or the strip beside it, leaves the picture of the slide')
    x0, y0 = int(x.min()), int(y.min())
    part = np.asarray(a[y0:int(y.max()) + 2, x0:int(x.max()) + 2], np.float32)
    part = part if part.ndim == 2 else part @ np.float32([.2126, .7152, .0722])
    return cv2.remap(np.ascontiguousarray(part), (x - x0).astype(np.float32), (y - y0).astype(np.float32), cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_REPLICATE)


def _smooth(v):
    return np.convolve(np.pad(v, 2, 'edge'), np.ones(5) / 5, 'valid')


def _dark_or_light(v):
    """1 for dark rulings on a light slide, -1 for the other way."""
    low, level, high = np.percentile(_smooth(v), (1, 50, 99))
    return 1 if level - low > high - level else -1


def _alike(v, sign, apart, whole):
    """Refuses a line that crosses rulings of two kinds: where fainter ones stand between those that somebody counted, `every` is not the
    distance of all. The ground here is the light with every dip narrower than `apart` filled."""
    from scipy.ndimage import grey_closing
    smooth = sign * _smooth(v)
    ground = grey_closing(smooth, size=int(apart * 4 * 1.2), mode='nearest')
    d = (ground - smooth) / (np.maximum(ground, .1 * ground.max()) if sign > 0 else 1)
    d = np.where(d > .12 * np.percentile(d, 99.5), d, 0)
    edges = np.flatnonzero(np.diff(np.concatenate([[0], d > 0, [0]]).astype(int)))
    first, last = 4 * whole[0], 4 * whole[-1]
    weight = np.array([d[i:j].sum() for i, j in zip(edges[::2], edges[1::2]) if j > first and i < last and j - i > 2])
    if len(weight) > max(1.1 * len(whole), len(whole) + 1) or np.percentile(weight, 90) > 1.7 * np.percentile(weight, 10):
        raise ValueError('some rulings on this line are much fainter or thinner than others. every= is the distance of all that the line '
                         'crosses: draw it where only rulings of one kind reach')


def _dips(v, sign):
    """The middles of the rulings in a line of light, in pixels along it."""
    from scipy.ndimage import median_filter
    smooth = _smooth(v)
    d = sign * (median_filter(smooth, size=max(3, len(v) // 5), mode='nearest') - smooth)
    d = np.where(d > .35 * np.percentile(d, 99.5), d, 0)
    edges = np.flatnonzero(np.diff(np.concatenate([[0], d > 0, [0]]).astype(int)))
    return np.array([float(np.average(np.arange(i, j), weights=d[i:j])) * .25 for i, j in zip(edges[::2], edges[1::2])
                     if i > 0 and j < len(d)])      # one that the end of the line cuts has no middle


def is_master(a, S):
    """Whether an array is the master of S itself, dot for dot: a grid of its pixels is compared, for a label would say it of a part too."""
    light = S.light
    if a.shape != light.shape or a.dtype.kind != 'f':
        return False
    j, i = (np.linspace(0, n - 1, min(n, 61)).astype(int) for n in a.shape[:2])
    mine, its = np.stack([np.asarray(a[y])[i] for y in j]), np.stack([np.asarray(light[y])[i] for y in j])
    return bool(np.ptp(its) > 0 and np.array_equal(mine, its))


def of(S, master=None):
    """The scale of a master of S, by its SHA-256, or of the one that S has now; None where none was said of it. One that was kept here goes
    before the subject's own, and says where they differ."""
    master = master or ph.fingerprint(S.master)
    mine, subject = S.state.get('scale'), S.entry.get('scale')
    mine = Scale.kept(mine) if mine and mine.get('master') == master else None
    if subject and _named(S, subject) == master:
        subject = Scale.of({k: v for k, v in subject.items() if k != 'master'}, whose=SUBJECT)
        subject.master, subject.size = master, S.lying
    else:
        subject = None
    if mine and subject and abs(mine.um / subject.um - 1) > APART:
        mine.also = subject
    return mine or subject


def _named(S, subject):
    """The SHA-256 of the master that a scale in stacks.json names, or None."""
    try:
        return ph.fingerprint(S._find(subject['master']))
    except (KeyError, LookupError, OSError):
        return None


def why(S, master=None):
    """Why no scale holds for a master of S, in words."""
    master = master or ph.fingerprint(S.master)
    mine, subject = S.state.get('scale'), S.entry.get('scale')
    if mine and mine.get('master') != master:
        size = mine.get('size')
        return (f'the scale kept here, {mine["um_per_px"]:.4g} µm, was said of another master' + (f' of {size[0]} x {size[1]} pixels' if size else '')
                + '. If it holds for this one too, say it again: S.scale =')
    if subject and _named(S, subject) != master:
        return ('the scale in stacks.json ' + ('is of another master' if _named(S, subject) else
                'does not say of which master it is: "master": "a name that renders(S) prints"'))
    return 'nobody knows how large one is. S.scale = micrometres a pixel'


def label(um):
    """A length in words, as Strehl's own bar has it."""
    trim = lambda v, n: f'{v:.{n}f}'.rstrip('0').rstrip('.') if n else f'{v:.0f}'
    return f'{trim(um / 1000, 3)} mm' if um >= 1000 else f'{trim(um, 1)} µm'


def round_length(target):
    """The length of 1, 2 or 5 and noughts that is nearest to `target`, by Strehl's rule."""
    ten = 10 ** math.floor(math.log10(target))
    return min((m * ten for m in (1, 2, 5, 10)), key=lambda v: abs(v - target))
