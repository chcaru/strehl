"""A rule for one merge: what `fold(rule=..., fields=..., placebo=..., minutes=...)` hands to the engine, and the mark that comes back.

The engine reads and checks the text (`crates/strehl-gpu/src/rule.rs`); here arrays are laid where they belong, and what
the engine says is told in the caller's own words. help('fold') is the page.
"""
import pathlib
import re
import sys

import numpy as np


def command(w, rule, fields, placebo, minutes, out):
    """The words of the engine's command line for `rule`; its text and its arrays are written into the folder `out`."""
    if rule is None:
        named = [name for name, given in (('fields', fields), ('placebo', placebo), ('minutes', minutes)) if given is not None]
        if named:
            raise ValueError(f'{" and ".join(named)}: only a rule reads that. Give rule= too')
        return []
    text = rule
    if isinstance(rule, pathlib.PurePath) or (isinstance(rule, str) and '{' not in rule):
        if not pathlib.Path(rule).is_file():
            raise FileNotFoundError(f'rule: {str(rule)[:200]!r} is neither a file nor lines of WGSL with a function')
        text = pathlib.Path(rule).read_text('utf-8')
    if not isinstance(text, str):
        raise TypeError(f'rule: lines of WGSL, or the file that holds them, not {type(rule).__name__}')
    out.mkdir(exist_ok=True)
    (out / 'rule.wgsl').write_text(text, 'utf-8', newline='\n')
    cmd = ['--rule', out / 'rule.wgsl', '--turn', w.turn]
    if placebo is not None:
        if isinstance(placebo, bool) or placebo != int(placebo) or placebo < 1:
            raise ValueError(f'placebo: how many planes on, a whole number from 1; it is {placebo!r}')
        cmd += ['--placebo', int(placebo)]
    if minutes is not None:
        cmd += ['--rule-minutes', float(minutes)]
    wide, small = w.wide.shape, False
    for name, given in (fields or {}).items():
        a = np.asarray(given)
        if a.shape not in (w.shape, wide) or a.dtype.kind not in 'biuf':
            turned = ' It is turned: .T turns it back.' if a.ndim == 2 and a.shape[::-1] in (w.shape, wide) else ''
            raise ValueError(f'fields: {name} is a number for each pixel of the place, {w.shape}, or of w.wide, {wide}; '
                             f'it is {a.shape} of {a.dtype}.{turned}')
        small |= a.shape != wide
        np.ascontiguousarray(a, '<f4').tofile(out / f'{len(cmd)}.f32')
        cmd += ['--field', f'{name}={out / f"{len(cmd)}.f32"}']
    if small:
        from . import _upright
        cmd += ['--field-place', ','.join(map(str, _upright(w._place, w._size, w.turn)))]
    return cmd


def refusal(said):
    """What the engine said against the rule, without the names of our own files; None where it said nothing of it."""
    found = re.search(r'^Error: (--(?:rule|rule-minutes|field|field-place|placebo)\b.*)', said, re.M | re.S)
    if not found:
        return None
    said = found[1].strip()
    for ours, theirs in ((r'^--rule \S.*?rule\.wgsl: ', 'rule: '), (r'^--rule: ', 'rule: '), (r'^--rule is', 'a rule is'),
                         (r'^--field-place ', 'fields: '), (r'^--field (\w+)', r'fields: \1'), (r'^--placebo ', 'placebo '),
                         (r'^--rule-minutes ', 'minutes: '), (r'--rule-minutes', 'minutes=')):
        said = re.sub(ours, theirs, said)
    return said


def long(log):
    """How long a rule will take, said while it runs: what the program found by its trial, from ten seconds on. None once
    there is no more to ask; until then itself, to be asked again."""
    found = re.search(r"^the rule's time : about (\d+) s by its trial.*$", pathlib.Path(log).read_text('utf-8', 'replace'), re.M)
    if not found:
        return long
    if int(found[1]) >= 10:
        print(f'bench: {found[0]}', file=sys.stderr, flush=True)
    return None


def marks_of_light(given, whole):
    """What a finished place, and a file made of it, must say of the merge that was handed in: a list of words. `given` is a
    merge, which knows its rule and the places that were laid into it, or an array, which knows nothing; `whole` is True where it is the whole render's own merge."""
    mark, near, says = getattr(given, 'rule', None), getattr(given, 'near', None), []
    if near:
        from .near import MARKS
        says = [f'a merge with {len(near)} place{"s" * (len(near) > 1)} of a few planes each', *MARKS]
    if mark:
        placebo = f', a placebo {mark["placebo"]} planes on' if mark['placebo'] is not None else ''
        return [f'a merge by a rule, {" and ".join(mark["functions"])} {mark["sha256"][:12]}{placebo}', *mark['marks'], *says]
    if says:
        return says
    return [] if whole else ['a merge handed in', 'not timed', 'not cleared']


def told(mark):
    """The mark of a rule in words, a list of lines; empty without one."""
    if not mark:
        return []
    did = mark['did']
    lines = [f'BY A RULE, {" and ".join(mark["functions"])}, {mark["sha256"][:12]}: {", ".join(mark["marks"])}. '
             'For this photograph only.']
    if mark['arrays']:
        lines.append('It reads ' + ', '.join(f'{a["name"]} ({a["sha256"][:12]})' for a in mark['arrays']) + '.')
    if mark['placebo'] is not None:
        lines.append(f'A PLACEBO: it was shown each plane under the number of the one {mark["placebo"]} on.')
    lines.append(f'It changed {did["changed"]:.2%} of the values. {did["kept_from_lowest"]:.1%} of what the planes '
                 f'hold could not set the lowest value, {did["kept_from_highest"]:.1%} not the highest. At '
                 f'{did["nobody_lowest"]:.2%} and {did["nobody_highest"]:.2%} of the values it let no plane set them: there '
                 'all planes did.')
    return lines
