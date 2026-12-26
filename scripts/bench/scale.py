"""How large a thing is: micrometres a pixel of the master, and how anybody knows. No call lives here.

Strehl keeps one scale for each subject (`ScaleCalibration` in crates/strehl-ui/src/catalog-subjects.rs), as

    {"um_per_px": 4.1, "source": {"kind": "measured", "slide": "stage micrometre"}}
    {"um_per_px": 1.88, "source": {"kind": "entered", "magnification": 2.0, "pitch_um": 3.76}}

The bench speaks the same form and the same two words. `scale` in stacks.json is a copy of that, for a photograph
whose subject has one; `S.scale = ...` keeps one here. Where both are there and differ, both are told.
"""
import math

APART = 0.01                                        # two scales further apart than this disagree


class Scale:
    """A scale: `um`, micrometres a pixel of the upright master; `source`, in Strehl's own form; `by`, who set it; `error`,
    a share of it, or None where nobody worked it out; `also`, another scale of the same photograph that differs, or None."""

    _called = 'scale'

    def __init__(self, um, source, by=None, error=None, whose=None):
        self.um, self.source, self.by, self.error, self.whose, self.also = float(um), source, by, error, whose, None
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
    def of(cls, what, by=None, whose=None):
        """A scale from what somebody typed: a number, dict(magnification=, pitch_um=), or Strehl's own form."""
        if isinstance(what, cls):
            return what
        if isinstance(what, (int, float)) and not isinstance(what, bool):
            return cls(what, {'kind': 'measured', 'slide': ''}, by, whose=whose)
        what = dict(what)
        if set(what) == {'magnification', 'pitch_um'}:
            return cls(what['pitch_um'] / what['magnification'], {'kind': 'entered', **what}, by, whose=whose)
        if 'um_per_px' in what:
            source = what.get('source') or {'kind': 'measured', 'slide': what.get('slide', '')}
            return cls(what['um_per_px'], source, what.get('by', by), what.get('error'), whose)
        raise TypeError('S.scale takes micrometres a pixel, as 4.1; or dict(um_per_px=4.1, slide="stage micrometre"); or '
                        'dict(magnification=2, pitch_um=3.76)')

    def note(self):
        return {'um_per_px': self.um, 'source': self.source, 'by': self.by, 'error': self.error}

    @property
    def how(self):
        """How it is known, in a few words for a page."""
        s = self.source
        if s['kind'] == 'entered':
            return f'entered, not measured: {s["magnification"]:g} times, pixels of {s["pitch_um"]:g} µm'
        by = '' if s.get('slide') else f', as {self.by} says; no slide is named' if self.by else '; no slide is named'
        return (f'measured on {s["slide"]}' if s.get('slide') else 'measured') + by + (
            f', good to {self.error * 100:.2g} in 100' if self.error else '')

    @property
    def said(self):
        """All that is known of it."""
        also = self.also
        return f'1 px is {self.um:.4g} µm, {self.how}' + (
            f". {also.whose[0].upper() + also.whose[1:]} says {also.um:.4g} µm, {also.how}: they differ by "
            f'{abs(also.um / self.um - 1) * 100:.2g} in 100, and only one can be right' if also else '')

    __repr__ = lambda self: self.said


def of(S):
    """The scale of a photograph, or None. One that was kept here goes before the subject's own, and says where they differ."""
    mine, subject = S.state.get('scale'), S.entry.get('scale')
    mine = mine and Scale.of(mine, whose='the bench')
    subject = subject and Scale.of(subject, whose='the subject in Strehl')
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
