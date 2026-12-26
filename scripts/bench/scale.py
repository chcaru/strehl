"""How large a thing is: micrometres a pixel of the master, and how anybody knows. No call lives here.

Strehl keeps one scale for each subject (`ScaleCalibration` in crates/strehl-ui/src/catalog-subjects.rs), as

    {"um_per_px": 4.1, "source": {"kind": "measured", "slide": "stage micrometre"}}
    {"um_per_px": 1.88, "source": {"kind": "entered", "magnification": 2.0, "pitch_um": 3.76}}

The bench speaks the same form and the same two words. `scale` in stacks.json is a copy of that, for a photograph
whose subject has one; `S.scale = ...` keeps one here. Where both are there and differ, both are told.
"""
import math

import numpy as np

SUBJECT = 'the subject in Strehl'
APART = 0.01                                        # two scales further apart than this disagree


class Scale:
    """A scale: `um`, micrometres a pixel of the upright master; `source`, in Strehl's own form; `by`, who set it; `error`,
    a share of it, or None where nobody worked it out; `found`, what a measurement here was made on, or None where somebody typed the
    number; `also`, another scale of the same photograph that differs, or None."""

    _called = 'scale'

    def __init__(self, um, source, error=None, found=None, by=None, whose=None):
        self.um, self.source, self.by, self.error, self.found, self.whose = float(um), source, by, error, found, whose
        self.also = None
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
    def of(cls, what, by=None, whose=None, kept=False):
        """A scale from what somebody typed: a number, dict(magnification=, pitch_um=), or Strehl's own form. `kept` is one that this bench
        wrote down itself."""
        if isinstance(what, cls):
            return what
        if isinstance(what, (int, float)) and not isinstance(what, bool):
            return cls(what, {'kind': 'measured', 'slide': ''}, by=by, whose=whose)
        what = dict(what)
        if 'line' in what or 'between' in what:
            return cls(*_from_slide(**what), whose=whose, by=by)
        if set(what) == {'magnification', 'pitch_um'}:
            return cls(what['pitch_um'] / what['magnification'], {'kind': 'entered', **what}, by=by, whose=whose)
        wrong = set(what) - {'um_per_px', 'slide', 'source', 'by', 'error', *(['found'] if kept else [])}
        if 'um_per_px' in what and not wrong:
            source = what.get('source') or {'kind': 'measured', 'slide': what.get('slide', '')}
            return cls(what['um_per_px'], source, what.get('error'), what.get('found'), what.get('by') or by, whose)
        raise TypeError((f'a scale has no {sorted(wrong)[0]!r}. ' if 'um_per_px' in what else '') +
                        'S.scale takes micrometres a pixel, as 4.1; or dict(um_per_px=4.1, slide="stage micrometre"); or '
                        'dict(magnification=2, pitch_um=3.76); or a slide: dict(slide="stage micrometre", of=its photograph, line=((x, y), (x, y)), '
                        'every=100), or dict(slide=..., between=((x, y), (x, y)), um=1000)')

    def note(self):
        return {'um_per_px': self.um, 'source': self.source, 'by': self.by, 'error': self.error, 'found': self.found}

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

def _from_slide(slide, of=None, line=None, every=None, between=None, um=None):
    """(micrometres a pixel, Strehl's form of where that comes from, its error as a share, what was measured) from a photograph of a slide with
    rulings. With `line` it finds every ruling that the line crosses, `every` micrometres apart, and fits them all. With `between`
    somebody read two places, `um` apart, each to a pixel. The error holds 95 times in 100, and knows nothing of an error of the
    slide itself."""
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
        return um / long, source, 2 / long, f'between two places {um:g} µm apart'
    if of is None or every is None or not every > 0:
        raise TypeError('line= crosses the rulings of a slide: it goes with of=, the photograph of the slide or an array of it, and every=, '
                        'micrometres from one ruling to the next')
    a = of
    if not isinstance(of, np.ndarray):
        from .field import field
        a = field(of, 'master')
    far, tilt = _rulings(a, *np.asarray(line, float))
    n = np.arange(len(far))
    each, first = np.polyfit(n, far, 1)
    rest = far - (first + each * n)
    error = 2 * float(np.sqrt((rest ** 2).sum() / (len(n) - 2) / ((n - n.mean()) ** 2).sum()) / each)
    if np.abs(rest).max() > .05 * each:
        i = int(np.abs(rest).argmax())
        raise ValueError(f'the rulings do not stand at even distances: number {i + 1} of {len(n)} is off by {abs(rest[i]) / each * 100:.0f} in 100 of '
                         'one. Is one missing, or does the line cross a number? Take a part where they are even, or read two: between=')
    return every / (each * math.cos(tilt)), source, max(error, .0002), f'over {len(n)} rulings {every:g} µm apart'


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


def _dips(v, sign):
    """The middles of the rulings in a line of light, in pixels along it."""
    from scipy.ndimage import median_filter
    smooth = _smooth(v)
    d = sign * (median_filter(smooth, size=max(3, len(v) // 5), mode='nearest') - smooth)
    d = np.where(d > .35 * np.percentile(d, 99.5), d, 0)
    edges = np.flatnonzero(np.diff(np.concatenate([[0], d > 0, [0]]).astype(int)))
    return np.array([float(np.average(np.arange(i, j), weights=d[i:j])) * .25 for i, j in zip(edges[::2], edges[1::2])
                     if i > 0 and j < len(d)])      # one that the end of the line cuts has no middle


def of(S):
    """The scale of a photograph, or None. One that was kept here goes before the subject's own, and says where they differ."""
    mine, subject = S.state.get('scale'), S.entry.get('scale')
    mine = mine and Scale.of(mine, whose='the bench', kept=True)
    subject = subject and Scale.of(subject, whose=SUBJECT)
    if mine and subject and abs(mine.um / subject.um - 1) > APART:
        mine.also = subject
    return mine or subject


def label(um):
    """A length in words, as Strehl's own bar has it."""
    trim = lambda v, n: f'{v:.{n}f}'.rstrip('0').rstrip('.') if n else f'{v:.0f}'
    return f'{trim(um / 1000, 3)} mm' if um >= 1000 else f'{trim(um, 1)} µm'


def round_length(target):
    """The length of 1, 2 or 5 and noughts that is nearest to `target`, by Strehl's rule."""
    ten = 10 ** math.floor(math.log10(target))
    return min((m * ten for m in (1, 2, 5, 10)), key=lambda v: abs(v - target))
