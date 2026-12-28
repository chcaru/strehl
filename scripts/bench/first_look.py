"""first_look: one whole render, held against what was written down of it, before anybody works on it.

A render takes minutes and a lane then rests on it for days. Three agents wrote these questions by hand on one day. The record is
`experiments/agent-toolbox-build/masters`."""
import json
import pathlib
import re
import types

import numpy as np

from . import closed, photograph as ph
from .help import call

ROWS = 512                                          # rows of a file that are in memory at once
KERNELS = re.compile(r'target Gaussian sigma ([\d.]+) px|^\s+([RGB]): cutoff ([\d.]+) cycles/px', re.M)
BLEND = re.compile(r'^\s+([RGB]): .*?blend transfer at [\d./]+ ([\d./]+)', re.M)
FOLD = re.compile(r'^gpu fold\s*: (\w+)', re.M)


def file_of(what):
    """The file of a master, from a photograph, a path, or a folder that holds a master.tiff."""
    path = pathlib.Path(getattr(what, 'master', what))
    path = path / 'master.tiff' if path.is_dir() else path
    if not path.is_file():
        raise FileNotFoundError('there is no master there: give its file, its folder, or a photograph')
    if not ph.is_master(path):
        raise ValueError('that file is no linear master of Strehl: its description does not begin as one')
    return path


def turn_of(what):
    """Quarter turns to the left that stand it upright: a photograph says it, a file that lies on its side is taken for one of the rig."""
    if hasattr(what, 'turn'):
        return what.turn
    return ph.Stack(*ph._named(str(file_of(what)))).turn


def not_numbers(file):
    """(how many px hold a value that is no number, the row and column of the first), in strips."""
    p, n, first = ph.opened(file), 0, None
    for a in range(0, len(p), ROWS):
        bad = ~np.isfinite(np.asarray(p[a:a + ROWS])).all(2)
        if bad.any():
            n += int(bad.sum())
            first = first or tuple(int(v) + a * (k == 0) for k, v in enumerate(np.argwhere(bad)[0]))
    return n, first


def upright(i, j, turn, lying):
    """x, y of the upright picture for a row and a column of the file; `lying`, the file's width and height."""
    w, h = lying
    return [(j, i), (i, w - 1 - j), (w - 1 - j, h - 1 - i), (h - 1 - i, j)][turn % 4]


def beyond(switches):
    """The switches that change the picture and are not what every render of the bench sets, without the paths."""
    from .render import DESKTOP, MACHINE
    known, out = closed._register(), {}
    for k, v in switches.items():
        about, v = known.get(k) or {}, str(v)
        if k in MACHINE or about.get('rung') == 'machine' or about.get('form') == 'path' or '\\' in v or '/' in v:
            continue
        if v != DESKTOP.get(k) and not (k not in DESKTOP and v == str(about.get('default'))):
            out[k] = v
    return out


def _json(file):
    try:
        note = json.loads(file.read_text('utf-8'))
        return note if isinstance(note, dict) else None
    except (OSError, ValueError):
        return None


class FirstLook:
    """What a whole render is, by its own record. `sha`, its hash; `size`, upright, in px; `wrong`, what speaks against using it, one sentence
    each, [] for nothing; `unknown`, what nobody wrote down; `switches`, {name: value} beyond what every render of the bench sets, None where
    nobody says; `no_number`, how many px hold a value that is no number; `card`, True where the graphics card merged it, False where the processor did,
    None where no log says so; `kernels`, what its log says of the restoration; `program`, `shots` and `placing`, hashes, None where nobody
    says; `marks` and `owed`, as its record has them; `of`, for a mix, {name: hash} of the masters in it; `parts`, with against=, where the
    two part, one sentence each, else None. `sound` is True where `wrong` is empty."""

    parts = None

    def __init__(self, what, asked):
        from .renders import Row
        self._file = file_of(what)
        self._row = row = Row(self._file, types.SimpleNamespace(renders=[self._file]))
        self.sha, self.marks, self.owed = row.sha, row.marks, row.owed
        self.wrong, self.unknown, self.of = [], [], {}
        p = ph.opened(self._file)
        lying, turn = (p.shape[1], p.shape[0]), turn_of(what)
        self.size = lying[::-1] if turn % 2 else lying
        del p
        self.no_number, first = not_numbers(self._file)
        if self.no_number:
            self.wrong.append(f'{self.no_number} px hold a value that is no number, the first at {", ".join(map(str, upright(*first, turn, lying)))}')
        run, note = _json(self._file.with_name('run.json')), self._note()
        self._run(run, note)
        self._made(note, run)
        self._log()
        if asked is not None:
            self._as_asked(beyond(asked), asked)

    def _note(self):
        import tomllib
        file = self._file.with_name(self._file.name + '.made.toml')
        if not file.is_file():
            return None
        try:
            return tomllib.loads(file.read_text('utf-8-sig'))
        except (tomllib.TOMLDecodeError, UnicodeDecodeError):
            self.wrong.append('the note beside it cannot be read')
            return {}

    def _run(self, run, note):
        """run.json: how the run ended, and all its switches."""
        self.switches = self.program = self.shots = self.placing = None
        if run is None:
            if self._file.with_name('run.json').is_file():
                self.wrong.append('its run.json cannot be read')
            elif note is None:
                self.wrong.append('no record lies beside it: nobody says how it was made')
            else:
                self.unknown.append('how its run ended')
            return
        of = run.get('master_sha256') or run.get('master')
        if str(of).lower() != self.sha:
            self.wrong.append('its run.json is of another file' if of else 'its run.json does not say of which file it is')
            return
        if run.get('exit') is None:
            self.unknown.append('how its run ended')
        elif run['exit'] != 0:
            self.wrong.append(f'its run ended with {run.get("exit")}, and a good one ends with 0')
        if run.get('stopped'):
            self.wrong.append('its run was stopped')
        if run.get('capture_unchanged') is False:
            self.wrong.append('its shots changed while it ran')
        key = run.get('key') if isinstance(run.get('key'), dict) else {}
        set_ = run.get('switches', run.get('set'))
        self.switches = beyond(set_) if isinstance(set_, dict) else None
        self.program = key.get('program') or run.get('exe_sha256')
        self.shots, self.placing = key.get('stack'), key.get('map')

    def _made(self, note, run):
        """.made.toml: the marks, and whether it says the same as run.json."""
        if not note:
            if note is None and run is not None and self.switches is not None:
                self._owes()
            return
        of = note.get('picture_sha256')
        if str(of).lower() != self.sha:
            self.wrong.append('the note beside it is of another file' if of else 'the note beside it does not say of which file it is')
            return
        self.of = {str(k): str(v) for k, v in (note.get('of') or {}).items()} if isinstance(note.get('of'), dict) else {}
        self.program, self.shots = self.program or note.get('program_sha256'), self.shots or note.get('files')
        says = {k: v for k, v in (self._row.made_with or {}).items() if k.startswith('STREHL_')}
        if self.switches is None:
            self.switches = None if self.of else says
            return
        for name in sorted({*says, *self._marked()}):
            a, b = says.get(name), self.switches.get(name)
            if a != b and not (b is None and a is not None and not beyond({name: a})):
                self.wrong.append(f'its two records part: {name} is {a or "not named"} in the note and {b or "not set"} in run.json')

    def _marked(self):
        from .render import marks
        try:
            return {name: (value, said, debts) for name, value, said, debts in marks(self.switches)}
        except Exception as why:                    # a switch that this checkout does not know
            self.unknown.append(f'what its switches owe ({why})')
            return {}

    def _owes(self):
        """An older record names the switches alone: the list of switches says today what they owe."""
        found = self._marked()
        self.marks = sorted({*self.marks, *(m for _, said, _ in found.values() for m in said)})
        self.owed = [f'{name} = {value}: {", ".join(said)}: {"; ".join(debts)}' for name, (value, said, debts) in found.items()]

    def _log(self):
        log = self._file.with_name('render.log')
        self.card, self.kernels = None, {}
        if not log.is_file():
            self.unknown.append('which fold it was, and its restoration: there is no render.log')
            return
        text = log.read_text('utf-8', errors='replace')
        on = {v == 'ON' for v in FOLD.findall(text)}
        self.card = on.pop() if len(on) == 1 else None
        if self.card is None:
            self.unknown.append('which fold it was: its log says ' + ('both' if on else 'nothing of it'))
        for sigma, colour, cut in KERNELS.findall(text):
            self.kernels['sigma' if sigma else colour] = sigma or cut
        for colour, blend in BLEND.findall(text):
            self.kernels[colour] = f'{self.kernels.get(colour, "?")}, blend {blend}'

    def _as_asked(self, want, asked):
        if self.switches is None:
            self.wrong.append('nobody says under which switches it was made, so it cannot be held against what was asked')
            return
        for name in sorted({*want, *self.switches}):
            if want.get(name) != self.switches.get(name):
                self.wrong.append(f'{name} was asked as {want.get(name, asked.get(name, "nothing"))}, and it is {self.switches.get(name, "not set")}')

    @property
    def sound(self):
        """Nothing speaks against using it."""
        return not self.wrong

    def _against(self, o):
        """Where the two part."""
        out = [] if self.size == o.size else [f'the size: {self.size} and {o.size}']
        if self.sha == o.sha:
            return ['they are one file: the same hash']
        for name, what in (('program', 'the program'), ('shots', 'the shots'), ('placing', 'the placement map')):
            a, b = getattr(self, name), getattr(o, name)
            if a and b and a != b:
                out.append(f'{what}: {a[:12]} and {b[:12]}')
            elif not (a and b):
                out.append(f'{what}: nobody says it of {"either" if not a and not b else "the first" if not a else "the second"}')
        if self.switches is None or o.switches is None:
            out.append('the switches: nobody says them of ' + ('either' if self.switches is o.switches else 'the first' if self.switches is None else 'the second'))
        else:
            out += [f'{n}: {self.switches.get(n, "not set")} and {o.switches.get(n, "not set")}' for n in sorted({*self.switches, *o.switches})
                    if self.switches.get(n) != o.switches.get(n)]
        out += [f'the restoration, {n}: {self.kernels.get(n, "not said")} and {o.kernels.get(n, "not said")}'
                for n in sorted({*self.kernels, *o.kernels}) if self.kernels.get(n) != o.kernels.get(n)]
        return out

    def __repr__(self):
        w, h = self.size
        out = [f'A {"mix of " + str(len(self.of)) + " masters" if self.of else "whole render"} of {w} x {h} px, {self.sha[:12]}. ' + (
            'NOTHING IN ITS RECORDS SPEAKS AGAINST IT, and its light was not asked: lies_on does.' if self.sound else f'{len(self.wrong)} THINGS SPEAK AGAINST IT:' if len(self.wrong) > 1 else 'ONE THING SPEAKS AGAINST IT:')]
        out += [f'  {w}.' for w in self.wrong]
        if self.of:
            out.append('  Mixed of ' + ', '.join(f'{k} {v[:12]}' for k, v in self.of.items()) + '.')
        elif self.switches is not None:
            out.append('  Switches: ' + (', '.join(f'{k}={v}' for k, v in sorted(self.switches.items())) or 'none beyond what every render sets') + '.')
        if self.program:
            out.append(f'  Program {self.program[:12]}' + ('' if self.card is None else ', merged by the card' if self.card else ', merged by the processor') + '.')
        if self.kernels:
            out.append('  Restoration: ' + '; '.join(f'{k} {v}' for k, v in self.kernels.items()) + '.')
        if self.marks:
            out.append(f'  Marks: {", ".join(self.marks)}. Lines of what it owes: {len(self.owed)}.')
        out += [f'  Nobody says {w}.' for w in self.unknown]
        if self.parts is not None:
            out += ['  Against the other:'] + [f'    {w}.' for w in self.parts or ['nothing that their records tell parts them']]
        return '\n'.join(out)


@call
def first_look(master, against=None, *, asked=None):
    """Holds a new whole render against its record: its end, its switches, px that are no number.

    When: A render has just come out. Is it the one that I asked for, is it whole, and what is it made of, before I spend a day on it?
    Changes: nothing of the render. BENCH_STORE keeps the hash of its file, in the folder known, and for a path the folder of notes that stack makes. It never asks.
    Group: Beside the calls
    Asked as: first look, check a render, check a master, is this render sound, did the render go well, new whole render, a new render came back, can I trust a render, does the record belong
        to the file, which switches does this master have, are the switches as asked, px that are no number, nan in a master, which fold was it, what parts two
        renders, difference between two records, compare the switches of two masters,
        is the render finished or did it break off, stopped halfway, a broken file, broken pixels, the big file, a tiff without notes, no notes on this tiff
    Arguments:
        master (a photograph, a master's file or its folder): the render.
        against (the same): another render. Then .parts says where the records of the two part: program, shots, placement map, each switch,
            and what each log says of the restoration.
        asked ({switch: value}): what you asked render.fold for. Every switch that is missing, that has another value or that nobody asked
            for is named in .wrong. What every render of the bench sets, what only says how to work, and a value that is the default do not count.
    Example:
        S = stack('made')                                # a small shell that a program drew
        a = first_look(S, asked={'STREHL_GLINT_LAYER_RING': 'layer'})
        print(a)
        a.sound
    Gives: .wrong, what speaks against using it, one sentence each, and .sound, True where there is none; .unknown, what nobody wrote down;
        .switches, .program, .card, .kernels, .marks, .owed. help(a) says what each is. A render by render.fold has two
        records, run.json and a .made.toml. Both are read, each is held against the hash of the file, and where they part it is said. An older
        run.json that has only a 'set' is read too: what its switches owe is then taken from the list of switches of this copy.
        It prints no name of a file or a folder.
    Costs: reads the whole file once for its hash, where that is not kept, and once for its numbers, in strips; with against= the other too.
    Cannot: see whether the light is that of its switches: a record can be true to the file and wrong about the light. lies_on(master, w)
        asks the light, at a kept place. Say what is better: judge has two read blind.
    Near: lies_on, renders, mix
    """
    a = FirstLook(master, asked)
    if against is not None:
        a.parts = a._against(FirstLook(against, None))
    return a
