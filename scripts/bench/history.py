"""A photograph's history: who did what and why, an undo for each hand, versions, holds and limits.

The history is one file, `<photo>.strehl-history.jsonl` beside the photograph's settings, and one model reads and
writes it: `strehl_edit::history`, in Rust. This file asks that model through the small program `strehl-history`
(BENCH_HISTORY names it, or it lies beside BENCH_PROGRAM). So the desktop and the bench cannot disagree. With the
setting on that model keeps a second copy, `<photo>.strehl-history.spare.jsonl`, for lines that the first file loses.

For whoever builds a call that makes a step: `record(S, settings)` for Develop's own settings, `record(S,
kind='rule', what={...}, marks=['drawn'], reaches=mask, files=[...])` for everything else but a layer, which has its
own call, `layer(...)`, `tried(...)` for what
was only looked at. All three work on any `S` with `.settings_file`, `.folder`, `.author`, `.size` and `.turn`.
Nothing here signs as a person: a person's hand is the desktop, or `strehl-history --person`.
"""
import contextlib
import copy
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import time
import warnings

import numpy as np

try:
    from .help import call
except ImportError:                                 # the help lies on another branch until it is merged
    def call(f):
        return f

GRID = 512                                          # a place's cells along each side, as in the model
SLIDERS = ('exposure', 'contrast', 'highlights', 'shadows', 'whites', 'blacks', 'vibrance', 'saturation', 'temperature',
           'tint')
_NOTHING = type('Nothing', (), {'__repr__': lambda _: 'no change'})()      # for hold=, where None means let go
_group = []                                         # the `with step(...)` that is open: [name, why, {photograph: number}]


class Refused(RuntimeError):
    """What the history would not do, and why. Nothing changed; what was refused is a line in `S.history()`."""


# ---- the calls ----

@call
def undo(S, *, step=None, author=None, since=None, why=''):
    """Takes back a step: your last, a named one, or all that one author did.

    When: That was wrong. I want it as it was before, and the rest left alone.
    Changes: a step: an undo is a line of its own, and undo(S, step=its number) brings back what it took. It never
        reaches a step of the person's, and it never asks.
    Group: Keep
    Asked as: take back, revert, reverse, go back, restore, wrong step, mistake, drop a try, redo, agent did
        yesterday, nothing of mine
    Arguments:
        S (a photograph): whose step.
        step (a number or a name): that one, and the rest stays. S.history() lists both. The number of a try
            drops the try; the number of an undo takes that undo back.
        author (a name, or 'agent' for all agents): every step of theirs that is on.
        since (a kept name, or a number): only what came after it.
        why (a sentence): what was wrong. The next one reads it in S.history().
    Example:
        from bench.history import record, undo
        S = stack('made with settings')
        record(S, {'exposure': -0.4}, name='deeper')
        record(S, {'contrast': 12}, name='harder')
        undo(S, step='deeper', why='the eyes went black')
    Gives: what went, .took; what stayed, .still: a value that a later step sets; and what it could not keep,
        .waits: steps that are on and have nothing left to act on. .settings are the settings as they stand now.
    Costs: nothing.
    Cannot: take back what a person did, or move what a person holds. Ask them; they can, with one key.
    Near: keep
    """
    ask = {'why': why, 'author': author, 'since': None if since is None else str(since)}
    if isinstance(step, str):
        ask['step_name'] = step
    elif step is not None:
        ask['number'] = int(step)
    return Done(_ask(S, 'undo', **ask), S)


@call
def keep(S, name=None, *, hold=_NOTHING, only=None, inside=None, why=''):
    """Gives a version a name, holds a place against later steps, or sets a limit.

    When: This is good. I want to be able to come back to exactly this.
    Changes: a line in the history, and no pixel. A version stays for good. undo(S, step=the line's number) lets
        go of a hold of your own; only a person lifts a limit, or what a person holds. It never asks.
    Group: Keep
    Asked as: save, name, version, snapshot, bookmark, protect, hold, lock, leave alone, do not touch, forbid, limit
    Arguments:
        S (a photograph): what to keep.
        name (a word): the version's. A name is used once.
        hold (a mask, a rectangle x, y, width, height, or a step's number): no agent's step touches it from now
            on. None lets go of what you hold.
        only (a mark, as 'toned'): what an agent offers and exports has its steps beyond this mark off. With
            'toned' the ground stays black: what was cleared from it stays cleared.
        inside (a mask or a rectangle): the limit holds in this place only.
        why (a sentence): for whoever comes next.
    Example:
        from bench.history import keep, record
        S = stack('made with settings')
        record(S, {'exposure': -0.4}, name='deeper')
        keep(S, 'deep', why='the shell is black as lacquer')
        keep(S, hold=(300, 300, 200, 200), why='the pits are right')
        S.history()
    Gives: the line that was added.
    Costs: nothing. A version keeps its steps, not their pixels.
    Cannot: hold a place against the person, or export under a limit by itself: offered(S) in bench.history says
        which settings are within it.
    Not yet:
        fault: a book of faults. Write the place and the sentence into why= until then.
        file, by: studies. Keep the program that makes the study beside the photograph until then.
    Near: undo
    """
    chosen = [name is not None, hold is not _NOTHING, only is not None]
    if sum(chosen) != 1:
        raise TypeError('keep takes one of: a name for a version, hold= for a place or a step, only= for a limit')
    if inside is not None and only is None:
        raise TypeError('inside= says where a limit holds: it goes with only=')
    if name is not None:
        return Done(_ask(S, 'keep', name=str(name), why=why), S)
    if only is not None:
        return Done(_ask(S, 'limit', only=only, place=None if inside is None else _place(S, inside), why=why), S)
    if hold is None:
        return Done(_ask(S, 'let go', why=why), S)
    if isinstance(hold, (int, np.integer)):
        return Done(_ask(S, 'hold', steps=[int(hold)], why=why), S)
    return Done(_ask(S, 'hold', place=_place(S, hold), why=why), S)


@contextlib.contextmanager
def step(name, why=''):
    """Makes one step with one name of all that is done inside it: `with step('legs'):`. One undo takes all."""
    if _group:
        raise RuntimeError(f'the step {_group[-1][0]!r} is open already; one goes after the other, not inside it')
    _group.append([name, why, {}])
    try:
        yield
    finally:
        _group.pop()


class Kept:
    """What a photograph knows of its own past. A class with .settings_file, .folder, .author, .size and .turn
    that inherits this has `S.history()` and `S.steps()`."""

    def history(self, everything=False):
        """Who did what and why, what was tried and why it was dropped, what is held, and what stands now. The last
        40 lines, or all."""
        got = _ask(self, 'report')
        if 'last' in got:
            self._seen, self._stands, self._from = _end(got), None, None
        self._noticed = _noticed(got)               # this prints it
        return History(got, everything, self)

    def steps(self):
        """The steps that are on, in order. Each has .n, .name, .by, .says and .why. Of a history that is damaged or was
        changed by hand it warns: a step may be missing."""
        got = _ask(self, 'report')
        said = _noticed(got) + ([_plain(got['read_only'])] if got.get('read_only') else [])
        if said:
            warnings.warn(f'the steps are listed as far as the history can be trusted: {"; ".join(said)}', stacklevel=2)
        return [row for row in History(got, S=self) if row.act == 'step' and row.state in ('on', 'waits')]


def steps(S, *, show='did', merges=()):
    """The steps of a photograph that are on, in order, each with the picture before it and after it; and as sheets
    that a page lays one over the other.

    When: I took a photograph over, and want to see what was done to it, one thing at a time.
    Changes: no picture. Asking may write one line into the history: what another program changed in the settings
        since.
    Arguments:
        S (a photograph): from stack(...). S.steps() is the same call.
        show ('did', 'after' or 'mask'): what a sheet shows once its page is pulled apart. 'did': what the step made
            brighter in amber, darker in blue, in full colour at one stop. 'after': the picture after it, where it
            changed. 'mask': white wherever it changed anything. On a flat page the sheets are always the pictures.
        merges (a list of names from renders(S)): these renders lie under the steps as sheets of their own, and the
            master in use on top of them, so that the page shows what a switch of the merge did. All of one size.
    Example:
        from bench.history import layer, record
        S = stack('made with settings')
        record(S, {'exposure': -0.3}, name='deeper')
        layer(S, S.light[600:680, 280:360] * 0.6, at=(280, 600), marks=['toned'], name='calm skin')
        s = S.steps()
        print(s)                                         # who did what, and why
        s[1].mask.sum()                                  # how many pixels the second one changed
        c = compose(S, 'how it was made', S.steps())     # one sheet a step, and flat it is the photograph
        c.pane('deeper', None)                           # as it would be without it. The photograph stays as it is
        c.apart, c.turn = 1, 52                          # pulled apart, seen from the side
    Gives: a list of the steps, as S.history() has them: .n, .name, .by, .says, .why, .state, and .before, .after
        (codes of 16 bits, [y, x, 3], the whole photograph upright) and .mask, where those two differ. s.sheets are
        what a page lays of them; s.left says what has no sheet and why: a step that waits, a rule, a step beyond a
        limit of its person.
    Which picture this is: the photograph with every step that S.history() lists as on, within what its person allows.
        develop(S) shows another one as long as Strehl's desktop has not been opened on it: it reads the settings
        file, and a slider that was moved through the history gets into that file only there. To write the picture
        that you see here into a file: from bench.history import offered, save offered(S)[0] as JSON, and develop(S,
        'that.json', out='x.tiff').
    Costs: to ask, about half a second for ten steps, and no develop. Each picture is a full develop when it is
        first looked at, and 0.4 GB on disk for 60 million pixels. A page of ten steps needs eleven when it is
        drawn, not before, and says so first.
    Cannot: show a step whose kept pixels are gone, or steps of a history that is damaged: it refuses and says
        which. Take back what a person did: such a step has its sheet, and no agent switches it off. Where a person
        took back a step of their own, the steps between that one and its undo lie together in one sheet.
    Near: undo, compose, marks_of
    """
    from .steps import of
    return of(S, show, merges)


# ---- for the calls that make steps ----

def record(S, settings=None, *, name='', why='', kind=None, what=None, marks=(), reaches=None, files=(), took=None):
    """One step. `settings`: sliders by name, or other keys of Develop's settings, laid over what stands; the
    history works out what changed. Any other step has a kind of its own, and `what` says in that kind's own
    words what it is; `files` are kept as copies. `took` is the number of the try it came from."""
    ask = _named(S, name, why) | {'took': took}
    if kind is None:
        whole = json.loads(json.dumps(_stands(S)))
        for key, value in dict(settings).items():
            if key in SLIDERS:
                whole['global'][key] = value
            elif value is None:
                whole.pop(key, None)
            else:
                whole[key] = value
        got = _ask(S, 'step', settings=whole, **ask)
    else:
        got = _ask(S, 'record', **ask, **_other(S, kind, what, marks, reaches, files))
    if _group and got['done']['lines']:
        _group[-1][2].setdefault(_edits(S), got['done']['lines'][0])
    return Done(got, S)


def merged_again(S, *, name='', why=''):
    """This photograph was merged again in its own place: the new master is a step, and every earlier step stands. The
    step names the picture and its recipe by the .made.toml and .recipe.toml that a render leaves beside its picture:
    any render by a recipe, and one by hand through render.fold(..., keep_picture=True). Copy that record along with
    the picture. Without it only the person says that it is the same photograph, in the desktop.

    Before the new files go in, keep the old ones in the same folder under another name, and the old record with them:
    the-first.tiff, the-first-linear.tiff and the-first.tiff.made.toml. The step keeps that record's marks and debts,
    so the desktop still refuses to lose them when somebody goes back to that picture.

    undo(S, step=its number) goes back to the master before, if it is still in the folder under another name; the
    answer says so, or that it is gone. Beside a master.tiff it is the old master.tiff that has to be there, for the
    desktop develops that one. A file is known again by its length and by seventeen pieces of it, not by every byte."""
    return Done(_ask(S, 'merged again', **_named(S, name, why)), S)


class Said(list):
    """What `marks_of` answers: the words, each once. `layers`: (name, its marks, what it owes) for each layer that
    is on; `owed`: what still has to be checked, in sentences; `not_in_hdr`: names of layers that an HDR picture has not
    got; `unknown`: what nobody says. An empty list with an empty `unknown` means that there is nothing to say."""

    def __init__(self, words=(), layers=(), owed=(), not_in_hdr=(), unknown=()):
        super().__init__(dict.fromkeys(words))
        self.layers, self.owed = list(layers), list(dict.fromkeys(owed))
        self.not_in_hdr, self.unknown = list(not_in_hdr), list(unknown)

    def __repr__(self):
        lines = [f'{", ".join(self) or "no mark"}']
        lines += [f'  the layer {name}: {", ".join(marks)}' + (f'; owes {len(owed)}' if owed else '') for name, marks, owed in self.layers]
        lines += [f'  owed: {w}' for w in self.owed]
        if self.not_in_hdr:
            lines.append(f'  not in an HDR picture: {", ".join(self.not_in_hdr)}')
        return '\n'.join(lines + [f'  nobody says: {w}' for w in self.unknown])


def marks_of(what):
    """What was done to the light of a photograph, a picture or a file: its marks, and what it still owes. One answer, for
    whoever shows it to somebody.

    When: You put a photograph on a page, or send a picture on, and it must say that its light was drawn, mixed or added.
    Changes: nothing, and it never asks.
    Arguments:
        what (a photograph, a picture of develop, or a file): a photograph is asked for its layers, its other steps that
            are on, and its master. A picture for the layers that are in it, for code that made it, and for its master. A
            file for the record that an export leaves beside it, <file>.made.toml, if that record is of these very pixels.
    Example:
        from bench.history import layer, marks_of
        S = stack('made with settings')
        layer(S, S.light[600:680, 280:360] * 0.6, at=(280, 600), marks=['toned'], name='deeper skin')
        said = marks_of(S)
        print(said)                                      # toned, and which layer it was
        words = ', '.join(said) or 'no mark'             # for a page
    Gives: a list of words, each once: marks as 'drawn' or 'mixed', and the debts of a render, as NOT TIMED. .layers has
        (name, marks, what it owes) for each layer, .owed what still has to be checked, in sentences, .not_in_hdr the
        layers that an HDR picture has not got, and .unknown what nobody says: a file without a record is not a file
        without marks.
    Costs: nothing for a picture. For a photograph one question to its history, and once the check sum of its master.
    Cannot: see a mark in the pixels. What was done to the light in another program, and not said, is not here.
    Near: layer, undo
    """
    from .develop import Finished, Picture, as_it_is, run_marks
    from .develop import Kept as KeptPicture
    from .develop import handed_in
    from .renders import Row as Render
    code = getattr(what, 'code', None) or isinstance(what, KeptPicture)
    if as_it_is(what):
        what = what.path
    if isinstance(what, (str, pathlib.Path)):
        return _marks_beside(pathlib.Path(what))
    S = what.S if isinstance(what, (Picture, Finished)) else what
    words, unknown = [], []
    if S is not what:
        settings = what.settings
        words += ['not declared'] if code else []
        words += handed_in(what)
    else:
        file = pathlib.Path(_edits(S))
        settings = json.loads(file.read_text('utf-8')) if file.is_file() else {}
        if file.with_name(file.name.removesuffix('.strehl-edits.json') + '.strehl-history.jsonl').is_file():
            try:
                words += [m for row in Kept.steps(S) for m in row.all.get('marks') or [] if row.all.get('kind') != 'layer']
            except FileNotFoundError as why:
                unknown.append(f'what its other steps did to the light: {why}')
    layers = settings.get('layers', [])
    words = [m for q in layers for m in q['marks']] + words
    owed = [w for q in layers for w in q.get('owed', [])]
    marks = run_marks(owed)
    render = Render(S.master, S)
    marks += [m for m in render.marks if m not in marks]
    owed += render.owed
    if render.why:
        unknown.append(f'with what the master was made: {render.why}')
    name = lambda q: q.get('name') or f'of step {q["id"]}'
    return Said(words + marks, [(name(q), q['marks'], q.get('owed', [])) for q in layers], [w for w in owed if w not in marks],
                [name(q) for q in layers if q['curve'] == 'after'], unknown)


def _marks_beside(file):
    """The same of a finished file. What a retouch laid is no mark of the picture that it began with; it is said among what nobody says, so that no answer hushes it up."""
    from . import photograph as ph
    said, note = _record_beside(file), file.with_name(file.stem + '.retouch.json')
    its = ph.read(note, {}) if note.is_file() else {}
    if its.get('px') and its.get('sha256') == ph.fingerprint(file):
        said.unknown.append(f'whether what was retouched counts as a mark: {", ".join(f"{n} px {word}" for word, n in its["px"].items())}, named in {note.name}')
    return said


def _record_beside(file):
    import hashlib
    import tomllib
    from .develop import run_marks
    if not file.is_file():
        raise FileNotFoundError(f'{file}: no such picture')
    note = file.with_name(file.name + '.made.toml')
    if not note.is_file():
        return Said(unknown=['what was done to its light: no record lies beside it'])
    try:
        said = tomllib.loads(note.read_text('utf-8-sig'))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as why:
        return Said(['NOT CLEARED'], unknown=[f'what was done to its light: its record does not read ({why})'])
    if str(said.get('picture_sha256', '')).lower() != hashlib.sha256(file.read_bytes()).hexdigest():
        return Said(['NOT CLEARED'], unknown=['what was done to its light: the record beside it is of other pixels'])
    marks = [m for q in [said, *said.get('switch', [])] for m in q.get('marks', []) if m == m.upper()]
    owed = said.get('owed', [])
    return Said(said.get('layers', []) + said.get('handed', []) + (marks or run_marks(owed)) + said.get('lent', []), owed=owed + said.get('lent_owed', []),
                not_in_hdr=said.get('layers_left_out', []) + said.get('layers_only_in_sdr', []), unknown=said.get('unknown', []))


TILE = 256


def layer(S, light=None, *, name='', before=None, after=None, inside=None, at=(0, 0), strength=1.0, marks=(), why='',
          margin=None, handles=None, detail='mask', covers=True, again=None):
    """Puts your own light into Develop as one step that can be switched off: an array, what a function makes, or a picture of
    another capture of the subject. It appears in the person's open window by itself, and the photograph's file is not touched.

    Arguments:
        light (an array, a function or a picture): what is to lie there.
            An array [y, x, 3] is the picture there, upright. For a part give at=, its corner.
            A function gets p, as in look(function), and gives light of the same shape: p.light before the curve, p.picture
            after it, with the layers beneath laid in; p.mask, p.whole, p.at, p.once(name, f), any field by its name.
            A picture is develop(S.passes[1]), the other capture of S = stack(['harsh', 'crossed'], name='two lights').
        before='curve' (the default): on linear light, 1.0 the sensor's white, below the exposure, the colour and the
            curve. Work on a copy of S.light. Of another capture it takes the master, without that one's settings.
        after='curve': on the finished picture, sRGB as shown, 0 to 1. Work on develop(S).whole() / 65535, or
            develop(S).crop((x, y, w, h)) / 65535 for a part; S.light is linear and wrong there. It is not in an HDR
            file, for that has no such values: an export says so.
        inside (a mask, 0 to 1): how much of it shows. None: all of it, all over. With an array it is as large as that.
            With a function or a picture it is a mask of the whole photograph, or x, y, width, height. Outside it nothing
            is laid.
        at (x, y): the corner of an array.
        strength (0 to 1): over the mask.
        marks (words): what you did to the light: chosen, toned, cut to black, mixed, moved, parted, added, drawn. Without
            one it is 'not declared'. An export says them in the file and in a .made.toml beside it, and a limit of the
            person's goes by them.
        name, why: for the list, and for whoever comes next.
        margin (pixels), handles ({name: number}): for a function, as in look. The handles come into it as arguments.
        detail ('mask', 'finer' or 'below'): for a picture. 'mask': all of it goes where the mask lets it. 'finer': the
            mask decides the broad light, and what is finer than 12 px comes from whichever of the two shows more of it,
            but from the other capture at least as much as its broad light does: under a full mask no glitter of this one
            lies on it, and no pit that only this one shows. To bring its hairs where the broad light stays as it is, let
            inside= be a little above 0 there, but not on the ground, as the example does. 'below': the fine detail stays
            that of the picture beneath.
        covers (True or False): what was closed in the photograph, by a heal or by a drawn or added layer, stays closed
            though the other capture shows what is under it. False lays it over them.
        again (a step's number): runs the function or the mix of that step over what stands now, in its place, and after
            it those that lie over it. handles= gives new numbers to those that it names. The other capture comes with the
            settings that it has by now; a picture by a kept name, or one without its layers, stays that one. In another
            session hand its function over once more: layer(S, f, again=8). Where the library has no word for a layer
            any more it is refused before the old one is taken off.
    What a function may do: it is your own program and runs in yours, with all that yours may read and write. The bench
        hands it copies, and takes the array that it returns, nothing else. If it ends with an error, gives another shape,
        or needs more round it than its margin, nothing is laid. A tool of the shelf runs once somebody has read its text,
        and not before. Opening a photograph runs none of it: the pixels are kept, with the function's text in the
        history. So when a step beneath it changes, the layer still shows what was; the call that changed it says so, the
        window too, and again= mends it.
    What it says of itself: 'mixed' for light of another capture, with both named. A mix, or a function that took a
        picture or another capture from around it, straight or held by an object of yours, carries the marks of what it
        read too, and what the render of that capture still owes, as NOT TIMED. So does what it opened inside itself with
        stack(), and what your own classes and modules hold, six objects deep. Nobody knows of an array where it came from,
        nor what lies deeper, or in a container of a library: then neither 'mixed' nor NOT TIMED is said. Say it yourself:
        marks=['mixed'], and in why= what marks_of(that capture).owed says. A place that finish(w, light=...) made of a
        merge of yours owes what that merge owes: NOT TIMED, NOT CLEARED, and by which rule it was merged.
    A map drawn from both captures: they do not lie on one another as they come. Lay the other one whole, read
        develop(S).whole(), which has it on the grid of S, take it off again with undo, and draw the mask from the two.
    Beside itself: after the curve a layer changes no pixel there. Before the curve it changes none either, unless Relief is
        on. Relief reads the light of the whole subject, and such a layer is part of that light, as if it were in the
        photograph. So the whole subject changes a little, mostly close to the layer: on a made picture 3168 pixels wide up
        to 10 of 255 beside one over the animal's edge, and under 1 of 255 from about 100 pixels on. Pure black ground
        stays black. After the curve it leaves all beside it as it is, with Relief too.
    The black ground: a layer lights it in both places where it lies, and nowhere else. Before the curve the
        ground key does not take it off again: a light of 0.02 on pure black came out at 86 of 255 before the curve and at
        5 after it. So the call develops the place with and without the layer and says how many pixels of pure black it
        lights. It says too when it could not measure that. No word of it means that nothing in the layer's place was pure
        black before, so there was nothing to compare: a ground at 1 of 255 can be lit and nobody says so. Keep the ground
        out of inside=.
    Example:
        import numpy as np
        from bench.history import layer, undo
        S = stack(['made with settings', 'made crossed'], name='two lights')
        W, H = S.size
        y, x = np.mgrid[:H, :W]
        mirror = np.hypot((x - 380) / 64, (y - 420) / 134) < 1

        def calm(p, ceiling):                            # a function: no light over a ceiling
            return np.minimum(p.light, ceiling)
        layer(S, calm, handles={'ceiling': 0.05}, inside=(290, 240, 20, 20), marks=['toned'], name='calm glint')
        crossed = develop(S.passes[1])                   # the other capture, in its own settings
        lit = develop(S).whole().max(2) > 0              # all but the ground, which is pure black and stays so
        share = np.maximum(mirror, 0.004 * lit)          # its light in the mirror, and its hairs everywhere
        done = layer(S, crossed, after='curve', inside=share, detail='finer', name='crossed light', why='the glare')
        undo(S, step=done.lines[0])
        skin = S.light[600:680, 280:360] * 0.6           # an array: a copy of the light, darker
        layer(S, skin, at=(280, 600), marks=['toned'], name='deeper skin')
        develop(S)
    Gives: the step's line. undo(S, step=its number) takes it off. The settings file names the layer at once, so
        develop(S) shows it, and a desktop that is not open knows of it later.
    Costs: its pixels are kept beside the photograph, some 6 bytes a pixel in tiles of 256 where the mask is: 0.36 GB for
        a whole picture of 60 million. Two developments of its place for the ground; over 8 million pixels they are of the
        whole picture and are kept. After the curve, or with detail=, the finished picture is made first. A second
        capture is measured once against the first.
    Cannot: run by itself when an earlier step changes, or when the other capture's settings do, and of these nobody
        tells you: again= takes them in. Be made of a merge: two captures are mixed here in their pictures and not in
        their planes.
    Needs a photograph with its settings file beside it, as every one that Develop has saved, and STREHL_EDIT_HISTORY=on,
        here and in the desktop. The settings get number 2 with it, or 3 if the layer owes something. An older Strehl,
        as one that is installed, does not know such settings: it would write over the layer or export without it, and
        say nothing. No program can find out whether one opens this library, so your person says it once: in the window,
        Develop, Versions, Allow layers. Until then the call refuses, and you ask them. Only what the bench drew itself, in
        BENCH_STORE, needs no word."""
    asked = dict(light=light, name=name, before=before, after=after, inside=inside, at=at, strength=strength, marks=tuple(marks),
                 why=why, margin=margin, handles=handles, detail=detail, covers=covers)
    if again is not None:
        return _again(S, int(again), {k: v for k, v in asked.items() if isinstance(v, np.ndarray) or v != _PLAIN[k]})
    return _lay(S, asked, _reckoned(S, asked))


_PLAIN = dict(light=None, name='', before=None, after=None, inside=None, at=(0, 0), strength=1.0, marks=(), why='', margin=None,
              handles=None, detail='mask', covers=True)


def _again(S, n, given):
    """The function or picture of step `n` once more, over what stands now, in place of that step; and after it those that lie over
    it there, for they saw it. All of it stands at the end, or none of it."""
    rows = {r.n: r for r in Kept.history(S) if r.act == 'step' and r.all.get('kind') == 'layer' and r.state == 'on'}
    if n not in rows:
        raise Refused(f'step {n} is no layer that is on. S.history() lists them')
    known = getattr(S, '_laid', {})
    side = lambda r: r.all['changes'][0]['now']['curve']
    reads = lambda r: (r.all.get('what') or {}).get('reads')

    def over(low, high):                            # does the later one lie where the earlier one does?
        m = (high.all.get('what') or {}).get('margin', 0) / min(S.size) + 1 / 512
        a, b = low.all['box'], high.all['box']
        return all(a[i] < b[i + 2] + m and b[i] - m < a[i + 2] for i in (0, 1))
    redo = [n]
    for later in sorted(m for m in rows if m > n and side(rows[m]) == side(rows[n])):
        if any(over(rows[m], rows[later]) for m in redo):
            if later not in known or reads(rows[later]) is None and isinstance(known[later]['light'], np.ndarray):
                raise Refused(f'step {later} lies over step {n} and cannot be run again here: '
                              + ('it is an array' if later in known else 'this session did not lay it') +
                              f'. Take it off first with undo(S, step={later}), then layer(S, again={n}), and lay it again after that')
            redo.append(later)
    asks = {m: dict(known[m]) if m in known else _as_written(S, rows[m], given) for m in redo}
    if asks[n]['handles'] and given.get('handles'):
        given = given | {'handles': asks[n]['handles'] | given['handles']}
    asks[n] |= given
    now = lambda ask, without=(): ask | {'light': _anew(ask['light'], S, without)}
    since, new = _ask(S, 'begin')['last'], []
    S._quiet = True
    try:
        first = _reckoned(S, now(asks[n], redo), without=redo)      # it may fail: nothing was touched yet
        others = [(q.name, str(q.master)) for q in getattr(S, 'passes', [S])[1:]] if len(redo) > 1 else []      # what the later ones may owe since
        _ask(S, 'may lay', owed=first[3].get('owed', []), passes=[*first[3].get('passes', []), *others])
        for m in redo:
            undo(S, step=m, why='run again over what stands now')
        for m in redo:                              # by now those that are still to come are off, in the settings too
            new.append(_lay(S, asks[m], first if m == n else _reckoned(S, now(asks[m]))))
    except BaseException as why:
        if left := _back(S, redo, since):
            raise Refused(f'{type(why).__name__}: {why}. And not all is as it was: {" ".join(left)}') from why
        raise
    finally:
        S._quiet = False
    print('; '.join(f'  step {d.lines[0]} stands in place of step {m}' for m, d in zip(redo, new)).replace(';   ', '; '))
    _tell(S, _ask(S, 'begin'))
    return new[0]


def _back(S, redo, since):
    """After a run again that did not end: what it laid goes off, and what it took off comes back. The file is asked for both, for a
    stop by hand may fall between a line and the answer that names it. Gives what is not as it was, in words."""
    left = []
    try:
        rows = [r for r in Kept.history(S, everything=True) if r.n > since and r.state == 'on']
    except Exception as no:                         # noqa: BLE001 - the first error is the one that is raised
        return [f'{_list(redo)} may be off, and nobody can say it now ({no}). S.history() shows what is off']
    for r in reversed(rows):
        took = [m for m in redo if m in r.all.get('of', [])] if r.act == 'undo' else []
        if not took and not (r.act == 'step' and r.all.get('kind') == 'layer' and r.by == S.author):
            continue
        try:
            undo(S, step=r.n, why='it could not be run again: all is as it was')
        except Exception as no:                     # noqa: BLE001 - the others go back all the same
            no = str(no).replace(' Nothing was changed.', '').replace('. Nothing was changed', '')      # that one was refused, and this is not all
            left.append((f'{_list(took)} is off now, in every picture and export: undo(S, step={r.n}) brings it back' if took else
                         f'step {r.n} lies there, and does not belong: undo(S, step={r.n}) takes it off') + f'. ({no})')
    return left


def _anew(light, S, without=()):
    """A picture of develop as it would be made now: its photograph's settings may have changed since. Of this photograph it is made
    without the layers of the steps `without`, which are run again: their own light would be in it twice. One whose settings were
    given whole, as those of a kept name, is that one for good."""
    from .develop import Picture, _mixed, numbered
    if not isinstance(light, Picture) or light.whole_settings:
        return light
    code = light.code and copy.copy(light.code)
    if code:
        code.beneath, code.measured, code.marks = None, {}, list(code.marks)
    own = without and not (isinstance(light.asked, str) or 'layers' in (light.asked or {})) and _edits(light.S) == _edits(S)
    if not own:
        return Picture(light.S, light.asked, code)
    its = _mixed(light.S, light.asked)
    picture = Picture(light.S, numbered(its | {'layers': [q for q in its.get('layers', []) if int(q['id']) not in without]}), code, full=True)
    picture.asked = light.asked
    return picture


def _as_written(S, row, given):
    """What a step was asked for, from the history alone: another session laid it."""
    what = row.all.get('what') or {}
    if what.get('light') != 'a function' or not callable(given.get('light')):
        how = (f'its function, {what.get("function")}: its text stands in the line' if what.get('light') == 'a function' else
               'the whole call that laid it, with again=')
        raise Refused(f'this session did not lay step {row.n}. Hand over {how}: layer(S, ..., again={row.n})')
    short = [k for k in what.get('not_kept', []) if k not in (given.get('handles') or {})]
    if short:
        raise Refused(f'hand over handles= too: {" and ".join(short)} was too long to keep in the history of step {row.n}')
    from .develop import _layers
    from .field import Field
    from .overlay import Pixels
    layer_ = row.all['changes'][0]['now']
    mask = Pixels(_layers(S) / layer_['sha256'], S).at((0, 0, *S.size))[1]
    return _PLAIN | {'name': row.name, layer_['curve']: 'curve', 'strength': layer_['strength'], 'marks': tuple(what.get('marks', ())),
                     'margin': what.get('margin'), 'handles': what.get('handles'), 'inside': Field.of(mask, S, 1), 'why': row.why}


def _lay(S, asked, parts):
    """Hands the pixels to the model as one step, and measures what they do to the black ground."""
    light, mask, (x, y), more = parts
    curve = 'after' if asked['after'] else 'before'
    high, wide = mask.shape
    folder = pathlib.Path(tempfile.mkdtemp(prefix='layer-'))
    try:
        file = folder / 'layer'
        _write_layer(file, light, mask, (x, y), S.size, int(getattr(S, 'turn', 0)) % 4, curve)
        what = more['what'] | {'at': [x, y, wide, high]}
        got = _ask(S, 'layer', file=str(file), strength=float(asked['strength']), **more | {'what': what},
                   **_named(S, asked['name'], asked['why']))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    if _group and got['done']['lines']:
        _group[-1][2].setdefault(_edits(S), got['done']['lines'][0])
    done = Done(got, S)
    if done.lines:
        S.__dict__.setdefault('_laid', {})[done.lines[0]] = asked
    ys, xs = np.nonzero(mask.any(1))[0], np.nonzero(mask.any(0))[0]
    if done.lines and not got['done'].get('aside'):
        _lit_ground(S, got['settings'], done.lines[0], (x + int(xs[0]), y + int(ys[0]), int(np.ptp(xs)) + 1, int(np.ptp(ys)) + 1))
    return done


def _an_array(S, asked):
    """An array lies as it is handed over."""
    if any(asked[k] != _PLAIN[k] for k in ('margin', 'handles', 'detail', 'covers')):
        raise TypeError('margin= and handles= go with a function, detail= and covers= with a picture. An array lies as it is')
    if np.iscomplexobj(asked['light']):
        raise ValueError('these are complex numbers, and light has none. Take .real, or np.abs, of what you mean')
    light = np.asarray(asked['light'], np.float32)
    if light.ndim != 3 or light.shape[2] != 3:
        raise TypeError(f'light is [y, x, red green blue], not {light.shape}')
    high, wide = light.shape[:2]
    mask = np.ones((high, wide), np.float32) if asked['inside'] is None else np.asarray(asked['inside'], np.float32)
    if mask.shape != (high, wide):
        raise ValueError(f'inside= is {" x ".join(map(str, mask.shape[::-1]))}, and light is {wide} x {high}. Both are of one size')
    if not (np.isfinite(mask).all() and mask.min() >= 0 and mask.max() <= 1):
        raise ValueError('inside= goes from 0 to 1')
    if not np.isfinite(light[mask > 0]).all():
        raise ValueError('this light has a hole (nan or inf) inside its mask. Fill it, or take it out of inside=')
    W, H = S.size
    x, y = (int(v) for v in asked['at'])
    if x < 0 or y < 0 or x + wide > W or y + high > H:
        raise ValueError(f'light of {wide} x {high} at {x}, {y} is not inside the picture, {W} x {H}: at= is its corner, x, y')
    return light, mask, (x, y), {'marks': list(asked['marks']), 'what': {'light': 'an array'}}


def _reckoned(S, asked, without=()):
    """The light that is to be laid, with its mask, its corner, and what the model is to be told of it. Without the layers of
    those steps, for the light of one that is run again."""
    light, inside, after = asked['light'], asked['inside'], asked['after']
    if (asked['before'], after) not in ((None, None), ('curve', None), (None, 'curve')):
        raise TypeError("a layer lies before='curve' or after='curve'")
    if light is None:
        raise TypeError('layer lays something: an array, a function, or a picture of develop(...)')
    if not 0 <= asked['strength'] <= 1:
        raise ValueError(f'strength= goes from 0 to 1, not {asked["strength"]}')
    if isinstance(light, (np.ndarray, list, tuple)):
        return _an_array(S, asked)
    from . import overlay
    from .develop import Finished, Picture, numbered
    from .photograph import Stack
    if tuple(asked['at']) != (0, 0):
        raise TypeError('at= is the corner of an array. A function or a picture lies where it belongs: say where with inside=')
    settings = _stands(S)
    settings = numbered(settings | {'layers': [q for q in settings.get('layers', []) if int(q['id']) not in without]})
    if isinstance(light, (Picture, Finished, Stack)):
        if asked['margin'] is not None or asked['handles']:
            raise TypeError('margin= and handles= go with a function')
        light, mask, at, what, (own, passes), owed = overlay.of_picture(
            S, light, settings, after=after, inside=inside, detail=asked['detail'], covers=asked['covers'])
        reads = 'nothing' if asked['detail'] == 'mask' else 'picture' if after else 'beneath'
    elif callable(light):
        if asked['detail'] != 'mask' or asked['covers'] is not True:
            raise TypeError('detail= and covers= go with a picture. A function decides both itself')
        light, mask, at, what, (own, passes), owed = overlay.of_function(
            S, light, settings, after=after, inside=inside, margin=asked['margin'], handles=asked['handles'])
        reads = 'picture' if after else 'beneath'
        own = [*own, *([] if asked['marks'] else ['not declared'])]
    else:
        raise TypeError(f'layer takes an array, a function or a picture of develop(...), not {type(light).__name__}')
    what['marks'] = list(asked['marks'])
    marks = list(dict.fromkeys([*asked['marks'], *own]))
    return light, mask, at, {'marks': marks, 'what': what, 'reads': reads, 'owed': owed,
                             'passes': [[name, str(file)] for name, file in passes]}


def _write_layer(file, light, mask, at, size, turn, curve):
    """The file that strehl_edit::layers reads: a line of text, one of JSON, then tiles of the picture as it lies."""
    # As it lies: rot90 stands the file upright, and this turns the piece and its corner back.
    x, y, w, h, W, H = *at, light.shape[1], light.shape[0], *size
    for _ in range(turn):
        x, y, w, h, W, H = H - y - h, x, h, w, H, W
    light, mask = np.rot90(light, -turn), np.rot90(mask, -turn)
    tiles, body = [], []
    code = lambda v: np.rint(np.clip(v, 0, 1) * 65535).astype('<u2')
    for ty in range(y // TILE, (y + h - 1) // TILE + 1):
        for tx in range(x // TILE, (x + w - 1) // TILE + 1):
            left, top_ = tx * TILE, ty * TILE
            box = (min(H - top_, TILE), min(W - left, TILE))
            x0, y0, x1, y1 = max(left, x), max(top_, y), min(left + TILE, x + w), min(top_ + TILE, y + h)
            here, there = np.s_[y0 - y:y1 - y, x0 - x:x1 - x], np.s_[y0 - top_:y1 - top_, x0 - left:x1 - left]
            m = np.zeros(box, np.float32)
            m[there] = mask[here]
            lit = code(m) > 0
            if not lit.any():
                continue
            v = np.zeros((*box, 3), np.float32)
            v[there] = light[here]
            low, high = (float(v[lit].min()), float(v[lit].max())) if curve == 'before' else (0.0, 1.0)
            v[~lit] = low
            v = (v - low) / (high - low) if high > low else np.zeros_like(v)
            masked = bool((code(m) < 65535).any())
            tiles.append([tx, ty, low, high, masked])
            body.append(code(np.sqrt(np.clip(v, 0, 1)) if curve == 'before' else v).tobytes())
            if masked:
                body.append(code(m).tobytes())
    head = json.dumps({'size': [W, H], 'curve': curve, 'tiles': tiles})
    with open(file, 'wb') as f:
        f.write(b'STREHL-LAYER 1\n' + head.encode() + b'\n')
        f.writelines(body)


def _lit_ground(S, settings, n, place):
    """How much pure black ground the layer of line `n` lights: its place is developed with it and without it."""
    x, y, w, h = place
    why = 'only a photograph that stack(name) opened can be developed here' if not hasattr(S, 'renders') else \
        ''
    if not why:
        from .develop import numbered
        without = [q for q in settings['layers'] if q['id'] != str(n)]
        without = numbered({k: v for k, v in settings.items() if k != 'layers'} | {'layers': without})
        W, H = S.size                               # what it does beside itself is seen too
        x0, y0 = max(0, x - 64), max(0, y - 64)
        place = (x0, y0, min(W, x + w + 64) - x0, min(H, y + h + 64) - y0)
        try:
            from .develop import Picture
            if place[2] * place[3] > 8e6:           # the whole of each, which is kept: the next look at it is ready
                for s in (without, settings):
                    Picture(S, s, full=True).whole()
            was, now = (Picture(S, s, full=True).crop(place).max(2) for s in (without, settings))
        except Exception as error:                  # noqa: BLE001 - the step is laid, whatever this is
            why = f'{type(error).__name__}: {error}'
    if why:
        print(f'  whether it lights the black ground was not measured: {why}. Look at it with its shadows lifted')
        return
    lit = (was == 0) & (now > 0.5 / 255 * 65535)
    if lit.any():
        print(f'  it lights {int(lit.sum())} pixels of ground that was pure black, up to {now[lit].max() / 257:.0f} of 255. '
              f'The ground must be pure black: undo(S, step={n}), and take them out of inside=')
    elif (was == 0).any():
        print(f'  measured: the {int((was == 0).sum())} pixels of pure black there stay black')


def tried(S, what, *, name='', why='', kind='try', marks=(), reaches=None, files=()):
    """Something that was made and looked at, and changes nothing. `undo(S, step=its number, why=...)` says why it
    was dropped; `record(..., took=its number)` that it was taken."""
    return Done(_ask(S, 'try', name=name, why=why, **_other(S, kind, what, marks, reaches, files)), S)


def offered(S):
    """The settings within the person's limits, and the numbers of the steps that lie beyond them. A history that
    cannot be read whole, or that is another photograph's, offers nothing: it is refused, and says why."""
    got = _ask(S, 'begin')
    return got['offered'], got['beyond']


def begin_from(S, version):
    """Go on from a kept version: later steps of this S stand on it, and the photograph stays as it stands."""
    done = Done(_ask(S, 'branch', name=version), S)
    S._on = done.lines[0]
    return done


def _other(S, kind, what, marks, reaches, files):
    return {'kind': kind, 'what': what, 'marks': list(marks), 'files': [str(pathlib.Path(f).resolve()) for f in files],
            'place': None if reaches is None else _place(S, reaches)}


def _named(S, name, why):
    if not _group:
        return {'name': name, 'why': why}
    group_name, group_why, first = _group[-1]
    return {'name': group_name, 'why': why or group_why, 'group': first.get(_edits(S))}


# ---- the program ----

def _program():
    named = os.environ.get('BENCH_HISTORY')
    beside = os.environ.get('BENCH_PROGRAM')
    path = pathlib.Path(named) if named else pathlib.Path(beside or 'none').with_name(
        'strehl-history' + ('.exe' if os.name == 'nt' else ''))
    if not path.is_file():
        raise FileNotFoundError(f'{path}: the program that keeps the history. Build it with cargo build --release -p '
                                'strehl-edit --bin strehl-history, and name it in BENCH_HISTORY')
    return path


def _edits(S):
    """The settings file that the history lies beside. A photograph without one has a history in its own folder."""
    file = getattr(S, 'settings_file', None)
    return str(pathlib.Path(file).resolve() if file else pathlib.Path(S.folder).resolve() / 'photograph.strehl-edits.json')


def _ask(S, what, /, **ask):
    """One question to the model. `S` remembers which name the history gave it, the settings that it was handed
    last (`_stands`, as they stood after line `_from`), and the last line that it was told of (`_seen`). A line is its
    number and its check: when lines are gone from the end, their numbers come again."""
    if what in ('step', 'record', 'layer') and getattr(S, '_seen', None) is None:
        _ask(S, 'begin')                            # a step says what its author had seen, always
    author = getattr(S, 'author', None) or ''
    seen, begun = getattr(S, '_seen', None) or (None, None), getattr(S, '_from', None) or (None, None)
    ask = {'call': what, 'edits': _edits(S), 'on': getattr(S, '_on', 0), 'seen': seen[0], 'seen_check': seen[1],
           'from': begun[0], 'from_check': begun[1], 'by': {'kind': 'agent', 'name': '' if author == 'agent' else author}} | ask
    ask = {k: v for k, v in ask.items() if v is not None}
    from . import _environment, closed
    if closed.captured(ask['edits']):
        raise closed.Closed(f'the settings of {S.name} lie in a capture, and the history would be written beside them. Captures are only '
                            'read: name a copy of the settings in stacks.json, elsewhere')
    on = {k: v for k, v in os.environ.items() if k == 'STREHL_EDIT_HISTORY'}        # the one switch that the history asks for
    run = subprocess.run([str(_program())], input=json.dumps(ask), capture_output=True, text=True, encoding='utf-8',
                         env=_environment(pathlib.Path(S.folder), on))
    try:
        got = json.loads(run.stdout)
    except ValueError:
        raise RuntimeError(f'strehl-history ended with {run.returncode}: {run.stderr or run.stdout}') from None
    if 'refused' in got:
        from .pace import too_old
        if got['refused'].startswith(('the question', 'no question')) and too_old(_program(), got['refused']):
            raise Refused(too_old(_program(), got['refused']))
        lies = f' It lies at {_box(S, got["box"])}.' if got.get('box') else ''
        again = '. S.history() shows it' if got.get('look_again') else ''
        if 'the same photograph, merged again' in got['refused'] and what != 'merged again':
            again = '. merged_again(S) says so, if the render left its .made.toml beside the picture'
        raise Refused(_way_out(_plain(got['refused'])) + ('.' if lies else '') + lies + again)
    if 'settings' in got and what not in ('version', 'settings'):
        S._from, S._stands = _end(got), got['settings']
        if getattr(S, '_seen', None) is None:
            S._seen = _end(got)                     # it begins with what stands
    noticed = _noticed(got)
    if noticed and what != 'report' and noticed != getattr(S, '_noticed', None):
        S._noticed = noticed
        warnings.warn(f'the history of this photograph is not as it was written: {"; ".join(noticed)}. '
                      'It is used as it stands', stacklevel=4)
    if (got.get('done') or {}).get('author'):
        S.author = got['done']['author']
    if what != 'report' and not getattr(S, '_quiet', False):
        _tell(S, got)
    return got


def _way_out(said):
    """Where a line of the history is damaged: only its person shuts it out, for a hold or a limit of theirs may have stood in it."""
    if 'cannot be read whole' not in said or 'damaged' not in said:
        return said
    return said + ('. Ask the person: Develop says this too, and has the button that shuts out the damaged line where that can be done. '
                   'The rest of the history goes on then, and the whole file is kept')


def _tell(S, got):
    """Say which layers show what is not so any more, once for each change."""
    late = {n: tuple(of) for n, of in got.get('out_of_date') or []}
    for n, of in late.items():
        if getattr(S, '_late', {}).get(n) != of:
            print(f'  {_late(n, of)}')
    S._late = late


def _late(n, of):
    return (f'the layer of step {n} still shows what was there before {_list(of)} changed: it is pixels, and nothing runs again '
            f'by itself. layer(S, again={n}) runs it over what stands now')


def _stands(S):
    """The settings as this S was last handed them: a step is a change of those."""
    if getattr(S, '_stands', None) is None or S._seen[0] > S._from[0]:
        _ask(S, 'begin')
    return S._stands


def _told(S, got):
    """What others did up to here was said, so the next step may go over it."""
    if S is not None and 'last' in got:
        S._seen = max(_end(got), getattr(S, '_seen', None) or (0, ''), key=lambda line: line[0])


def _end(got):
    """The last line of an answer: its number and its check. None, where no line could be read."""
    return (got['last'], got['check']) if got.get('check') else None


def _noticed(got):
    return [_plain(n) for n in got.get('noticed') or []]


# ---- places ----

def _place(S, where):
    """A mask or a rectangle of the upright picture, as the model keeps it: in the file as it lies."""
    turn = int(getattr(S, 'turn', 0)) % 4
    if isinstance(where, dict):
        return where
    if isinstance(where, np.ndarray) and where.ndim == 2:
        return {'cells': _cells(np.rot90(np.asarray(where) > 0, -turn))}
    x, y, w, h = (float(v) for v in where)
    wide, high = S.size
    box = np.clip([[x / wide, y / high], [(x + w) / wide, (y + h) / high]], 0, 1)
    # rot90 stands the file upright; this turns the corners back.
    for _ in range(turn):
        box = np.array([1 - box[:, 1], box[:, 0]]).T
    lo, hi = box.min(0), box.max(0)
    if (hi <= lo).any():
        raise ValueError(f'the rectangle {x:g}, {y:g}, {w:g}, {h:g} shows nothing of a picture of {wide} x {high}')
    return {'shape': {'kind': 'rectangle', 'min': lo.tolist(), 'max': hi.tolist()}}


def _box(S, box):
    """A box of the file as it lies, in pixels of the upright picture: x, y, width, height."""
    a, b, c, d = box
    for _ in range(int(getattr(S, 'turn', 0)) % 4):
        a, b, c, d = b, 1 - c, d, 1 - a
    wide, high = S.size
    x, y = round(a * wide), round(b * high)
    return f'({x}, {y}, {round(c * wide) - x}, {round(d * high) - y})'


def _cells(mask):
    """Every cell that any of the mask lies in, as rows [y, first, end)."""
    if not mask.any():
        raise ValueError('this mask covers nothing')
    for axis in (0, 1):
        n = mask.shape[axis]
        at = np.arange(GRID)
        lo, hi = at * n // GRID, -(-(at + 1) * n // GRID)
        count = np.concatenate([np.zeros_like(mask.take([0], axis), int), np.cumsum(mask, axis)], axis)
        mask = count.take(hi, axis) > count.take(lo, axis)
    rows = []
    for y in np.flatnonzero(mask.any(1)):
        edges = np.flatnonzero(np.diff(np.concatenate([[0], mask[y].astype(np.int8), [0]])))
        rows += [[int(y), int(a), int(b)] for a, b in edges.reshape(-1, 2)]
    return rows


# ---- what is handed back ----

class Done:
    """What came of it: .lines the numbers that were added, .took what an undo took back, .still what a later step
    sets all the same, .waits the steps that have nothing left to act on, .unseen what others did meanwhile, .aside
    why the step is switched off, .settings as they stand.

    What others did counts as seen once it was read here, or in S.history(). Until then a step of yours on the same
    thing as the person's is set aside."""

    def __init__(self, got, S=None):
        done = got['done']
        self._got, self._S = got, S
        self.author, self.lines, self.took, self.waits, self.same = (
            done[k] for k in ('author', 'lines', 'took', 'waits', 'same'))
        self.still, self.settings, self.found = done.get('still', []), got['settings'], got['found']

    @property
    def unseen(self):
        _told(self._S, self._got)
        return self._got['done']['unseen']

    @property
    def aside(self):
        said = self._got['done'].get('aside')
        if said:
            _told(self._S, self._got)
        return said

    def __repr__(self):
        numbers = ', '.join(map(str, self.lines))
        said = [f'Line {numbers}, by {self.author}.' if self.lines else 'Nothing changed, so nothing was written.']
        if self.took:
            said.append(f'It took back {_list(self.took)}. undo(S, step={self.lines[0]}) brings that back.')
        for s in self.still:
            value = s['value'] if isinstance(s['value'], (int, float, str)) else 'as it was'
            said.append(f'{s["at"].split("/")[-1]} stays {value}: step {s["step"]} by {s["by"]} sets it.')
        if self.aside:
            said.append(f'It is switched off: {_plain(self.aside)}.')
        if self.waits:
            said.append(f'On, with nothing left to act on: {_list(self.waits)}.')
        if self.unseen:
            more = len(self.unseen) - 6
            said.append(f'Meanwhile: {_plain("; ".join(self._got["unseen"][:6]))}'
                        + (f'; and {more} more, which S.history() lists.' if more > 0 else '.'))
        if self._got.get('picture'):
            said.append(f'{_plain(self._got["picture"][0].upper() + self._got["picture"][1:])}.')
        if self.found:
            said.append(f'Another Strehl changed the settings; that is step {self.found} now.')
        return ' '.join(said)


class Row:
    """One line: .n, .by, .at (seconds since 1970), .act (step, try, undo, keep, hold, limit, branch), .name, .says
    what it did, .why, .state (on, off, waits, open, dropped, refused, taken, lifted), .because who changed that
    and why, .all everything that is written."""

    def __init__(self, line, S=None):
        self.all, self.n, self.at, self.act, self.says = line, line['n'], line['at'], line['do'], _plain(line['says'])
        self.by = {'person': 'the person', 'program': 'Strehl'}.get(line['by']['kind'], line['by']['name'])
        self.name, self.why, self.state = line.get('name', ''), line.get('why', ''), line['is']['state']
        self.box = _box(S, line['box']) if S is not None and 'box' in line else None
        if self.act == 'hold' and self.box:
            self.says += f' at {self.box}'
        if self.act == 'keep' and line.get('holds'):
            off = line['off_now']
            self.says += f': {_list(line["holds"])}' + (
                f'; {_list(off)} {"is" if len(off) == 1 else "are"} off now' if off else '')
        why = _plain(line['is'].get('why', ''))
        if self.state == 'refused':
            why = f'before anything was drawn: {why}' + (f'. The place is {self.box}' if self.box else '')
        by = line['is'].get('by')
        who = {'person': 'the person', 'program': 'Strehl'}.get(by['kind'], by['name']) if by else ''
        at = f'at line {line["is"]["by_line"]}' if 'by_line' in line['is'] else ''
        self.because = (f'by {who} {at}: {why or "no reason given"}' if who else f'{at}{": " if at and why else ""}{why}')

    def __repr__(self):
        colon = ':' if self.state == 'waits' else ''
        # A try is dropped; a step was on, and was taken back.
        word = 'taken back' if (self.act, self.state) == ('step', 'off') else self.state
        state = '' if self.state == 'on' else f' [{word}{colon} {self.because}]' if self.because else f' [{word}]'
        tried = 'tried ' if self.act == 'try' else ''
        beyond = ' [beyond the limit]' if self.all.get('beyond_the_limit') else ''
        return (f'{self.n:>4}  {_when(self.at):<26} {self.by:<14} {tried}{self.says}'
                + (f'. Why: {self.why}' if self.why and self.act != 'undo' else '')
                + (f': {self.why}' if self.why and self.act == 'undo' else '') + state + beyond)


class History(list):
    """The lines of a photograph's history, the oldest first. `.tries` are what was tried and not taken, the newest
    last; `.versions` the kept ones; `.stands` what is set now, a phrase each; `.noticed` what somebody did to the
    file by hand."""

    def __init__(self, got, everything=False, S=None):
        super().__init__(Row(line, S) for line in got.get('lines', []))
        self.everything, self.read_only, self.torn = everything, got.get('read_only'), got.get('torn', 0)
        self.stands, self.on = [_plain(s) for s in got.get('stands', [])], got.get('steps_on', [])
        self.picture = got.get('picture')
        self.late = [_late(n, of) for n, of in got.get('out_of_date') or []]
        self.noticed, self.new_here = [_plain(n) for n in got.get('noticed', [])], got.get('new_here', [])

    @property
    def tries(self):
        return [r for r in self if r.act == 'try' and r.state != 'taken' and r.all.get('kind') != 'undo']

    @property
    def versions(self):
        return [r.name for r in self if r.act == 'keep']

    def __repr__(self):
        if not self and not self.read_only:
            if self.noticed:                        # both of its files went, and something of it lies there still
                return f'{"; ".join(self.noticed)}.'
            return 'No history yet: nobody has made a step here.'
        rows = [r for r in self if self.everything or r.act != 'saved']    # the book-keeping of the settings file
        shown = rows if self.everything else rows[-40:]
        lines = ['The oldest first, the newest last.']
        if len(shown) < len(rows):
            lines.append(f'{len(rows) - len(shown)} earlier lines: S.history(everything=True)')
        lines += map(repr, shown)
        numbers = ', '.join(map(str, self.on[-30:]))
        lines.append(f'Now on: {"step" if len(self.on) == 1 else "steps"} {"..., " if len(self.on) > 30 else ""}{numbers}.'
                     if self.on else 'No step is on.')
        lines.append(f'What stands{", as far as this can be read" if self.read_only else ""}: '
                     + ('; '.join(self.stands) or "Strehl's own first settings") + '.')
        if any('not cleared' in repr(r) for r in shown):
            lines.append('Not cleared: this switch has a check still open, such as what it costs in time on every stack. '
                         'It may serve this one photograph, marked, and is never a default.')
        if self.picture:
            lines.append(f'{_plain(self.picture[0].upper() + self.picture[1:])}.')
        lines += [f'{s[0].upper()}{s[1:]}.' for s in self.late]
        if self.new_here:
            lines.append(f'Newer than this history, and neutral in all of it: {", ".join(self.new_here)}.')
        if self.torn:
            lines.append('A line that was cut short, as by a power cut, was left out.')
        if self.noticed:
            lines.append(f'Not as it was written: {"; ".join(self.noticed)}. It is used as it stands.')
        if self.read_only:
            lines.append(_way_out(self.read_only))
        return '\n'.join(lines)


def _plain(text):
    """Without the curly quotes, which a Windows console may not show."""
    return text.replace('\u201c', '"').replace('\u201d', '"')


def _list(numbers):
    return ('step ' if len(numbers) == 1 else 'steps ') + ', '.join(map(str, numbers))


def _when(at):
    """The day, the time of day and the age: '14:05:09, 3 minutes ago'."""
    try:
        then, now = time.localtime(at), time.localtime()
    except (OverflowError, ValueError, OSError):
        return 'at no known time'
    day = '' if then[:3] == now[:3] else time.strftime('%Y-%m-%d ', then)
    return f'{day}{time.strftime("%H:%M:%S", then)}, {_age(at)}'


def _age(when):
    s = max(0, time.time() - when)
    for n, word in ((86400, 'day'), (3600, 'hour'), (60, 'minute')):
        if s >= n:
            k = int(s // n)
            return f'{k} {word}{"s" if k != 1 else ""} ago'
    return f'{int(s)} s ago'
