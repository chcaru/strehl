"""A photograph's history: who did what and why, an undo for each hand, versions, holds and limits.

The history is one file, `<photo>.strehl-history.jsonl` beside the photograph's settings, and one model reads and
writes it: `strehl_edit::history`, in Rust. This file asks that model through the small program `strehl-history`
(BENCH_HISTORY names it, or it lies beside BENCH_PROGRAM). So the desktop and the bench cannot disagree.

For whoever builds a call that makes a step: `record(S, settings)` for Develop's own settings, `record(S,
kind='layer', what={...}, marks=['drawn'], reaches=mask, files=[...])` for everything else, `tried(...)` for what
was only looked at. All three work on any `S` with `.settings_file`, `.folder`, `.author`, `.size` and `.turn`.
Nothing here signs as a person: a person's hand is the desktop, or `strehl-history --person`.
"""
import contextlib
import json
import os
import pathlib
import subprocess
import time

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
        from bench.history import record
        S = stack('made')
        record(S, {'exposure': -0.4}, name='deeper')
        record(S, {'contrast': 12}, name='harder')
        undo(S, step='deeper', why='the eyes went black')
    Gives: what went, .took, and what it could not keep, .waits: steps that are on and have nothing left to act on.
        .settings are the settings as they stand now.
    Costs: nothing.
    Cannot: take back what a person did, or move what a person holds. Ask them; they can, with one key.
    Near: keep
    """
    ask = {'why': why, 'author': author, 'since': None if since is None else str(since)}
    if isinstance(step, str):
        ask['step_name'] = step
    elif step is not None:
        ask['number'] = int(step)
    return Done(_ask(S, 'undo', **ask))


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
        only (a mark, as 'toned'): what an agent offers and exports has its steps beyond this mark off.
        inside (a mask or a rectangle): the limit holds in this place only.
        why (a sentence): for whoever comes next.
    Example:
        from bench.history import record
        S = stack('made')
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
        return Done(_ask(S, 'keep', name=str(name), why=why))
    if only is not None:
        return Done(_ask(S, 'limit', only=only, place=None if inside is None else _place(S, inside), why=why))
    if hold is None:
        return Done(_ask(S, 'let go', why=why))
    if isinstance(hold, (int, np.integer)):
        return Done(_ask(S, 'hold', steps=[int(hold)], why=why))
    return Done(_ask(S, 'hold', place=_place(S, hold), why=why))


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
        """Who did what and why, what was tried and why it was dropped, what is held. The last 40 lines, or all."""
        return History(_ask(self, 'report'), everything)

    def steps(self):
        """The steps that are on, in order. Each has .n, .name, .by, .says and .why."""
        return [row for row in self.history() if row.act == 'step' and row.state in ('on', 'waits')]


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
    return Done(got)


def tried(S, what, *, name='', why='', kind='try', marks=(), reaches=None, files=()):
    """Something that was made and looked at, and changes nothing. `undo(S, step=its number, why=...)` says why it
    was dropped; `record(..., took=its number)` that it was taken."""
    return Done(_ask(S, 'try', name=name, why=why, **_other(S, kind, what, marks, reaches, files)))


def offered(S):
    """The settings within the person's limits, and the numbers of the steps that lie beyond them."""
    got = _ask(S, 'begin')
    return got['offered'], got['beyond']


def begin_from(S, version):
    """Go on from a kept version: later steps of this S stand on it, and the photograph stays as it stands."""
    done = Done(_ask(S, 'branch', name=version))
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
    """One question to the model. `S` remembers what it has seen, and which name the history gave it."""
    author = getattr(S, 'author', None) or ''
    ask = {'call': what, 'edits': _edits(S), 'on': getattr(S, '_on', 0), 'seen': getattr(S, '_seen', None),
           'by': {'kind': 'agent', 'name': '' if author == 'agent' else author}} | ask
    ask = {k: v for k, v in ask.items() if v is not None}
    run = subprocess.run([str(_program())], input=json.dumps(ask), capture_output=True, text=True, encoding='utf-8')
    try:
        got = json.loads(run.stdout)
    except ValueError:
        raise RuntimeError(f'strehl-history ended with {run.returncode}: {run.stderr or run.stdout}') from None
    if 'refused' in got:
        raise Refused(_plain(got['refused']))
    if 'settings' in got and what != 'version':
        S._seen, S._stands = got['last'], got['settings']
    if what == 'report' and 'last' in got:
        S._reported = got['last']
    if (got.get('done') or {}).get('author'):
        S.author = got['done']['author']
    return got


def _stands(S):
    """The settings as this S last saw them: a step is a change of those."""
    if getattr(S, '_stands', None) is None or getattr(S, '_reported', 0) > (getattr(S, '_seen', None) or 0):
        _ask(S, 'begin')
    return S._stands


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
    """What came of it: .lines the numbers that were added, .took what an undo took back, .waits the steps that
    have nothing left to act on, .unseen what others did meanwhile, .aside why the step is switched off, .settings
    as they stand."""

    def __init__(self, got):
        self.__dict__.update(got['done'], settings=got['settings'], found=got['found'])
        self.aside = got['done'].get('aside')

    def __repr__(self):
        numbers = ', '.join(map(str, self.lines))
        said = [f'Line {numbers}, by {self.author}.' if self.lines else 'Nothing changed, so nothing was written.']
        if self.took:
            said.append(f'It took back {_list(self.took)}. undo(S, step={self.lines[0]}) brings that back.')
        if self.aside:
            said.append(f'It is switched off: {self.aside}.')
        if self.waits:
            said.append(f'On, with nothing left to act on: {_list(self.waits)}.')
        if self.unseen:
            said.append(f'Others did something meanwhile: {_list(self.unseen)}. S.history() says what.')
        if self.found:
            said.append(f'Another Strehl changed the settings; that is step {self.found} now.')
        return ' '.join(said)


class Row:
    """One line: .n, .by, .at (seconds since 1970), .act (step, try, undo, keep, hold, limit, branch), .name, .says
    what it did, .why, .state (on, off, waits, open, dropped, refused, taken, lifted), .because who changed that
    and why, .all everything that is written."""

    def __init__(self, line):
        self.all, self.n, self.at, self.act, self.says = line, line['n'], line['at'], line['do'], _plain(line['says'])
        self.by = {'person': 'the person', 'program': 'Strehl'}.get(line['by']['kind'], line['by']['name'])
        self.name, self.why, self.state = line.get('name', ''), line.get('why', ''), line['is']['state']
        why = _plain(line['is'].get('why', ''))
        by = line['is'].get('by')
        who = {'person': 'the person', 'program': 'Strehl'}.get(by['kind'], by['name']) if by else ''
        at = f'at line {line["is"]["by_line"]}' if 'by_line' in line['is'] else ''
        self.because = (f'by {who} {at}: {why or "no reason given"}' if who else f'{at}{": " if at and why else ""}{why}')

    def __repr__(self):
        colon = ':' if self.state in ('refused', 'waits') else ''
        state = '' if self.state == 'on' else f' [{self.state}{colon} {self.because}]' if self.because else f' [{self.state}]'
        tried = 'tried ' if self.act == 'try' else ''
        beyond = ' [beyond the limit]' if self.all.get('beyond_the_limit') else ''
        return (f'{self.n:>4}  {_age(self.at):<12} {self.by:<14} {tried}{self.says}'
                + (f'. Why: {self.why}' if self.why and self.act != 'undo' else '')
                + (f': {self.why}' if self.why and self.act == 'undo' else '') + state + beyond)


class History(list):
    """The lines of a photograph's history, the oldest first. `.tries` are what was tried and not taken, the newest
    last; `.versions` the kept ones."""

    def __init__(self, got, everything=False):
        super().__init__(Row(line) for line in got.get('lines', []))
        self.everything, self.read_only, self.torn = everything, got.get('read_only'), got.get('torn', 0)

    @property
    def tries(self):
        return [r for r in self if r.act == 'try' and r.state != 'taken' and r.all.get('kind') != 'undo']

    @property
    def versions(self):
        return [r.name for r in self if r.act == 'keep']

    def __repr__(self):
        if not self:
            return 'No history yet: nobody has made a step here.'
        shown = list(self) if self.everything else self[-40:]
        lines = [f'{len(self) - len(shown)} earlier lines: S.history(everything=True)'] if len(shown) < len(self) else []
        lines += map(repr, shown)
        if self.torn:
            lines.append('A line that was cut short, as by a power cut, was left out.')
        if self.read_only:
            lines.append(self.read_only)
        return '\n'.join(lines)


def _plain(text):
    """Without the curly quotes, which a Windows console may not show."""
    return text.replace('\u201c', '"').replace('\u201d', '"')


def _list(numbers):
    return ('step ' if len(numbers) == 1 else 'steps ') + ', '.join(map(str, numbers))


def _age(when):
    s = max(0, time.time() - when)
    for n, word in ((86400, 'day'), (3600, 'hour'), (60, 'minute')):
        if s >= n:
            k = int(s // n)
            return f'{k} {word}{"s" if k != 1 else ""} ago'
    return 'just now'
