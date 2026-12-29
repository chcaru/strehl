"""A finish: all that was done between a merge and the picture that its person chose, as rows that can be made again.

    from bench import *
    remake()                                                    # which finishes there are
    remake('green-scarab-a2')                                   # the card of one: its rows, and what each reads
    remake('green-scarab-a2', on=S, out='again.tif')            # made again, from the merge to the file

A finish lies in `finishes/<name>`: `finish.toml`, the card with the rows; the programs that the rows start, as they were written
for that one animal; `chosen/`, what is kept of the picture that was chosen, so that another merge can be held against it. A history
is the wrong home for this: most rows make no pixel but a map that a later row reads (experiments/agent-toolbox-build/finish).
`rows.py` is the process of one row. `check()` holds a finish to its form."""
import contextlib
import hashlib
import importlib.metadata
import json
import os
import pathlib
import re
import secrets
import shutil
import subprocess
import sys
import time
import tomllib

from . import closed, loosen as _loose, pace, photograph as ph
from .help import call
from .shelf import Refused

ROOT = pathlib.Path(__file__).resolve().parents[2]
PLATES = ('outline.png', 'shown.png', 'round-the-fills.npz')       # what else lies in chosen/
CARD, KEPT, MOST, SPARE, DISK, LEFT = 'finish.toml', 'chosen/things.json', 2.5, 8., 6e9, 4e9      # GB of a row; GB that stay free; bytes on the disk, and left on it
LIBRARIES = ('opencv-python', 'numpy', 'scipy', 'tifffile', 'pillow')
MARKS = ('chosen', 'toned', 'cut to black', 'mixed', 'moved', 'parted', 'added', 'drawn', 'given back')
KINDS = ('rule', 'hand', 'drawn')
BELONGS, SHOWN = 'tone_of', 'the merge'    # a row whose tone answers what the merge showed at a px, and not the place: under a mend, which shows something else, it is not held
OTHER = 'another merge'                                 # only = this: a row that mends what a newer merge got wrong, and is left out on the chosen one
NEAR = 12                                               # px: a thing of another merge is the chosen one if it lies so near
FAR_OFF, REACH = 34, 8                                  # px from the corner of a kept piece to its fill, ROUND + FAR of rows.py; and REACH there
LIKE, SHIFT = .97, 1                                    # what lies under a fill: the least likeness, and px off at the most
LISTED = 12                                             # places that a question prints
WAIT = 1800                                             # seconds that a row waits for memory before it gives up


def _root():
    return ROOT / 'finishes'


class Finish:
    """What was done to one chosen picture. `name`, `folder`, `card`; `rows`, in their order; `kept`, what is known of the chosen
    picture; `text`, the fingerprint of its programs."""

    _called = 'finish'

    def __init__(self, name):
        if not _root().is_dir():
            raise Refused('this copy lacks the folder finishes/: git sparse-checkout add finishes')
        self.folder = _root() / str(name)
        if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', str(name)) or not (self.folder / CARD).is_file():
            raise Refused(f"no finish is called {str(name)!r}. There {'are' if len(names()) != 1 else 'is'}: {', '.join(names()) or 'none'}")
        self.name = str(name)
        self.card = tomllib.loads((self.folder / CARD).read_text('utf-8'))
        self.rows = self.card.get('row', [])
        some = self.card.get('fills', [])
        self.fills = {s['row']: FILLS | s for s in ([some] if isinstance(some, dict) else some)}
        self.maps = {m['file']: m for m in self.card.get('map', [])}        # what a row gives and the chosen picture keeps, to hold another merge to
        self.own = sorted({_file(q) for r in self.rows for q in r.get('reads', []) if q.endswith(' of the finish')})
        self.plates = [*PLATES, *self.maps]                                 # what lies in chosen/ beside the card of its things
        there = self.folder / KEPT
        self.kept = json.loads(there.read_text('utf-8')) if there.is_file() else {}
        wrong = wrong_rows(self)
        if wrong:
            raise Refused(f'{self.name} is not made: {"; ".join(wrong)}')

    @property
    def text(self):
        h = hashlib.sha256()
        for f in sorted(self.folder.glob('*.py')) + [self.folder / CARD]:
            body = f.read_text('utf-8').replace('\r\n', '\n')
            if f.name == CARD:                          # the notes on merges come and go, and change no pixel
                body = json.dumps([{k: v for k, v in r.items() if k != BELONGS} for r in self.card.get('row', [])], sort_keys=True)       # nor does what a mend may do to a row's tone
            h.update(f'{f.name}\n{len(body)}\n{body}'.encode())
        for name in self.own:
            h.update(f'{name}\n{_sha(self.folder / name)}'.encode())
        return h.hexdigest()[:32]

    def __repr__(self):
        c, out = self.card, []
        out.append(f"{self.name}: {c['answers']}")
        out.append(f"  of {c['of']}. {c['cannot']}")
        for k, r in enumerate(self.rows, 1):
            mark = f' MARK: {r["mark"]}.' if r.get('mark') else ''
            out.append(f"  {k}. {r['name']} ({', '.join(r['kind'])}): {r['what']} It reads {', '.join(r['reads'])}.{mark}")
        for what, some in self.kept.get('things', {}).items():
            out.append(f"  {what}: " + _short(f"{t['name']} at {t['x']},{t['y']}" for t in some))
        out.append(f"  made again: remake({self.name!r}, on=S, out='again.tif'). Its page: finishes/{self.name}/README.md")
        return '\n'.join(out)


class Asks(Refused):
    """The finish does not fit this merge by itself. `asks`: {name: what is asked}, each to be looked at, and answered in let= or take=, the
    one that changes the picture most first; `places`: [(x, y)], for look(at=); `sheets`: pictures of them, six on each, as `let` leaves a
    place and as `take` does."""

    def __init__(self, words, asks, sheets):
        super().__init__(words)
        self.asks, self.places, self.sheets = asks, [_name(k)[1:] for k in asks], sheets


class Remade:
    """A picture that was made again. `files`: the TIFF, the JPG and the small JPG; `same`: whether its pixels are those of the picture
    that was chosen, all of them; `record`: what lies beside it in .made.toml: each row, its mark, how much of the animal it touched,
    what the merge still owes; `peak`: the most memory that a row held, in GB, and `peaks`, that of each."""

    _called = 'finished picture'

    def __init__(self, files, same, record, peaks):
        self.files, self.same, self.record, self.peaks = files, same, record, peaks
        self.peak = max(peaks.values())

    def __repr__(self):
        r = self.record
        lines = [f"{self.files[0]}: {r['finish']}, "
                 + ('THE SAME PIXELS as the picture that was chosen, TIFF and JPG: 0 px differ.' if self.same else
                    'not the pixels of the picture that was chosen.')]
        lines += [f"  {q['row']}: {q['did']}" for q in r['row'] if q.get('did')]
        said = r.get('word', [])
        lines += [f"  said by hand: {w['word']} {w['place']}: {w['reason']}" for w in said if not w.get('for_all')]
        rest = [w for w in said if w.get('for_all')]
        lines += [f"  said by hand: take {len(rest)} pieces of the outline: {rest[0]['reason']}. The record names each"] if rest else []
        lines.append(f"  a place x, y of the merge lies at x {-r['frame'][0]:+d}, y {-r['frame'][1]:+d} of the file")
        lines.append(f"  marks: {', '.join(r['layers'] + r['marks'])}")
        lines += [f'  the merge owes: {w}' for w in r['owed']]
        return '\n'.join(lines)


def names():
    return sorted(d.name for d in _root().iterdir() if (d / CARD).is_file()) if _root().is_dir() else []


def _file(read):
    return read.partition(' of ')[0]


def _short(some):
    """A line of a few things, or the first of many and how many there are."""
    some = list(some)
    return ', '.join(some if len(some) < 15 else [*some[:12], f'and {len(some) - 12} more'])


def wrong_rows(f):
    """What is wrong with the rows of a finish, a line each: each reads only what a row before it gave, from the row that it names, and
    each that changes the light says how."""
    out, last, seen = [], {}, set()
    for r in f.rows:
        say = lambda what: out.append(f"row {r.get('name', '?')!r} {what}")
        for k in ('name', 'what', 'kind', 'reads', 'gives'):
            if not r.get(k):
                say(f'has no {k}')
        if not (r.get('program') or r.get('check')) or r.get('program') and not (f.folder / r['program']).is_file():
            say('starts no program that is there')
        if [k for k in r.get('kind', []) if k not in KINDS]:
            say(f'is of a kind that is none of {", ".join(KINDS)}')
        if r.get('changes') not in ('light', 'nothing'):
            say("does not say whether it changes the light: changes = 'light' or 'nothing'")
        if r.get('changes') == 'light' and r.get('mark') not in MARKS:
            say(f'CHANGES THE LIGHT AND HAS NO MARK. One of: {", ".join(MARKS)}')
        if BELONGS in r and (r[BELONGS] != SHOWN or r.get('mark') != 'toned' or 'rule' not in r.get('kind', []) or 'drawn' in r.get('kind', [])):
            say(f'says {BELONGS} = {r[BELONGS]!r}: only a rule that tones may say it, and only {SHOWN!r}; no row that draws. Say it where the rule answers what the merge showed at a px, and not where a hand chose the place: nobody can check that')
        if 'drawn' in r.get('kind', []) and r.get('mark') != 'drawn':
            say('draws and is not marked drawn')
        for read in r.get('reads', []):
            file, _, of = read.partition(' of ')
            if file in ('the merge', 'the depth'):
                continue
            if of == 'the finish':
                if not (f.folder / file).is_file():
                    say(f'reads {file}, and the folder of the finish has none')
                continue
            if file.startswith('chosen-'):
                if file[7:] not in f.maps:
                    say(f'reads {file}, and the card has no map {file[7:]}')
                continue
            if file not in last:
                say(f'reads {file}, and no row before it gives that')
            elif len({q['name'] for q in f.rows if file in q.get('gives', [])}) > 1 and not of:
                say(f'reads {file}, which more than one row gives: say of which')
            elif of and last[file] != of:
                say(f'reads {read}, and there it is of {last[file]} by then')
        if 'only' in r and (r['only'] != OTHER or not (r.get('was') and r.get('now') or r.get('name') in f.fills)):
            say(f'is not for {OTHER!r}, or names no light that goes past it: only, was and now')
        if r.get('changes') == 'nothing' and set(r.get('gives', [])) & set(last):
            say(f"says that it changes nothing, and gives {', '.join(sorted(set(r['gives']) & set(last)))} anew")
        last |= dict.fromkeys(r.get('gives', []), r.get('name'))
        if r.get('name') in seen:
            say('stands there twice')
        seen.add(r.get('name'))
    for what, some in (('fills', f.fills), ('map', {m.get('row'): m for m in f.maps.values()})):
        out += [f'[[{what}]] is of row {k!r}, and there is none' for k in some if k not in seen]
    out += [f"[[map]] {m['file']} is not given by row {m.get('row')!r}" for m in f.maps.values()
            if m['file'] not in next((r.get('gives', []) for r in f.rows if r.get('name') == m.get('row')), [m['file']])]
    return out


# ---- the merge, and what it owes ---------------------------------------------------------------------------------------------

_sha = closed.sha


def debts(f, S, sha):
    """What a merge still owes: (its marks, its debts, who says so). From the record that Strehl writes beside a master, or from the note
    in the finish that somebody wrote by hand from a run.json. Neither: refused, for the debts would be lost without a word."""
    beside = pathlib.Path(f'{S.master}.made.toml')
    if beside.is_file():
        note = tomllib.loads(beside.read_text('utf-8-sig'))
        if str(note.get('picture_sha256', '')).lower() == sha:
            switch = [str(m) for r in note.get('switch', []) for m in r.get('marks', [])]
            return (sorted({m for m in [*note.get('marks', []), *switch] if m == m.upper()}), [str(o) for o in note.get('owed', [])],
                    'its record')
    for note in f.card.get('merge', []):
        if note.get('sha256') == sha:
            return list(note['marks']), list(note['owed']), f"a note by hand, from {note['from']}"
    raise Refused(f'nobody says what this merge owes: {ph.label(S.master, S)} has no record beside it ({beside.name}) that belongs to it, '
                  f'and {f.name} has no note of it. The finished file would say less than is true, so nothing was made. Where a run.json '
                  f'lies beside it: python scripts/finishes.py --note {f.name} MASTER, and put what it prints into '
                  f'finishes/{f.name}/{CARD}')


def note_of(master):
    """The lines for a finish's card that say what a merge owes, written by hand out of the run.json beside it: switches and values only."""
    from . import render
    run = json.loads(pathlib.Path(master).with_name('run.json').read_text('utf-8'))
    sha = _sha(master)
    if str(run.get('master_sha256', '')).lower() != sha:
        raise Refused('the run.json beside it does not name this master by its fingerprint: nothing is noted')
    found = render.marks({k: str(v) for k, v in run['set'].items()})
    lines = ['[[merge]]', 'by_hand = true', f'from = {json.dumps("the run.json beside it, which names it by its fingerprint")}',
             f'sha256 = "{sha}"', f'marks = {json.dumps(sorted({m for q in found for m in q[2]}))}',
             'owed = [', *(f"  {json.dumps(f'{n} = {v}: {', '.join(m)}: ' + '; '.join(d))}," for n, v, m, d in found), ']',
             '[merge.switches]', *(f'{k} = {json.dumps(str(v))}' for k, v in sorted(run['set'].items()))]
    return '\n'.join(lines)


# ---- one row -----------------------------------------------------------------------------------------------------------------

def _room(say=print):
    """Waits until a row has its memory and the PC keeps its own. The guard is never lowered for it."""
    began = told = None
    while pace.available() < MOST + SPARE:
        began = began or time.time()
        if not told:
            told = True
            say(f'  {pace.available():.0f} GB of memory are free, and a row starts with {MOST + SPARE:g}: it waits', flush=True)
        if time.time() - began > WAIT:
            raise MemoryError(f'half an hour long less than {MOST + SPARE:g} GB of memory were free. Nothing was made; try it later')
        time.sleep(5)


def _job(work, what, **job):
    """Starts one row or one check in a process of its own, waits, and gives back what it answered and what it printed."""
    _room()
    n = len(list(work.parent.glob('job-*.json')))
    file, answer, log = (work.parent / f'{k}-{n:02}{e}' for k, e in (('job', '.json'), ('answer', '.json'), ('said', '.txt')))
    file.write_text(json.dumps({'guard': MOST, 'work': str(work), 'answer': str(answer)} | job), 'utf-8')
    scratch = work.parent / 'scratch'                   # a program of a finish gets no settings of a person, and no folder of theirs
    scratch.mkdir(exist_ok=True)
    env = {**os.environ, 'PYTHONIOENCODING': 'utf-8', 'PYTHONDONTWRITEBYTECODE': '1'} | dict.fromkeys(('LOCALAPPDATA', 'TEMP', 'TMP'), str(scratch))
    for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
        env[k] = '4'                                    # each thread of these keeps memory
    with open(log, 'w', encoding='utf-8') as out, pace.Started(
            [sys.executable, '-B', str(pathlib.Path(__file__).with_name('rows.py')), str(file)], what=what, env=env, stdout=out,
            stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=work, creationflags=pace.BELOW_NORMAL) as p:
        p.wait()
    said = log.read_text('utf-8', errors='replace')
    if p.returncode:
        told = next((line for line in said.splitlines()[::-1] if re.search('GUARD: |UNNAMED: ', line)), '')
        if 'GUARD: ' in told or re.search('MemoryError|Insufficient memory|bad allocation', said):
            raise MemoryError(f'{what} asked for more than the {job.get("guard", MOST):g} GB that one row may have, and was refused. Nothing was made. {told}')
        if told:
            raise Refused(f'{what}: {told.partition("UNNAMED: ")[2]}. A finish names all that it is made from. Nothing was made')
        raise RuntimeError(f'{what} ended with {p.returncode}. The end of what it said:\n' + '\n'.join(said.strip().splitlines()[-8:]))
    return json.loads(answer.read_text('utf-8')), said


def _near(things, x, y):
    return next((t for t in things if max(abs(t['x'] - x), abs(t['y'] - y)) <= NEAR), None)


SEEN = 8                                                # codes of 255: what a place changes in the finished file, over so much
# A row of fills, by the names of its files; a card says where they are others. `found`: the finder's map, with `step` px of the photograph under
# one of its own, or '' where a hand typed the places. `bits`: what `changed` lets pass. `called`: what the record calls them.
FILLS = {'things': 'crumbs', 'light': 'up.npy', 'gives': 'up-clean.npy', 'mask': 'drawn.npy', 'used': 'sources-used.json', 'found': 'dust-half.npy', 'step': 2,
         'bits': 0, 'called': 'crumbs'}
ALL = 'outline'                                         # in take=: each piece of it that nothing else names


class _Words:
    """What somebody said by hand: `let`, it may stand as this merge shows it; `take`, it is taken off. Each word answers one place, by the
    name that the call gave it, and only after the call has asked: `asked`, {name: {asks, goes}}, is what it asked about this merge before."""

    def __init__(self, let, take):
        self.let, self.take, self.used, self.asks, self.said, self.asked = dict(let or {}), dict(take or {}), set(), {}, {}, {}
        for k, v in [*self.let.items(), *self.take.items()]:
            if not isinstance(v, str) or not v.strip():
                raise Refused(f'{k!r} needs a reason in words: they stay in the record of the file')
            if k != ALL or k in self.let:
                _name(k)
        both = set(self.let) & set(self.take)
        if both:
            raise Refused(f'{", ".join(both)} stands in let= and in take=')

    def hold_to(self, asked):
        """Refuses each word about what was not asked, before anything runs."""
        self.asked = asked
        for k in self.take:
            if k in asked and not asked[k]['goes']:
                raise Refused(f"take= {k}: there is nothing here to take off: {asked[k]['asks']}. Say let= with a reason, or finish another merge")
        odd = [k for k in [*self.let, *self.take] if k not in asked and not (k == ALL and any(q.startswith(ALL + ' ') for q in asked))]
        if odd:
            raise Refused(f'nobody asked about {", ".join(sorted(odd))} on this merge. A word answers one place, by the name that the call gave it, '
                          f'after it has asked: call it without the word first. Nothing was written')

    def about(self, kind, x, y, asks, goes=True, **more):
        """'let', 'take', or '' and then it is asked. `goes`: there is something here that could be taken off."""
        name = f'{kind} {x},{y}'
        if name in self.asks or name in self.said:
            raise RuntimeError(f'two places are called {name}')
        word = 'let' if name in self.let else 'take' if name in self.take else ''
        rest = not word and kind == ALL and ALL in self.take and name in self.asked
        if not word and not rest:
            self.asks[name] = {'asks': asks, 'goes': goes, 'x': x, 'y': y, 'px': 0, 'box': [x - 20, y - 20, 40, 40]} | more
            return ''
        self.used.add(ALL if rest else name)
        self.said[name] = {'word': word or 'take', 'place': name, 'reason': self.take[ALL] if rest else (self.let | self.take)[name],
                           'asked': self.asked[name]['asks']} | ({'for_all': True} if rest else {})
        return word or 'take'


def _name(k):
    got = re.fullmatch(r'([a-z]+) (\d+),(\d+)', str(k))
    if not got:
        raise Refused(f"{k!r} is no place that was asked about. A word answers one place, as it was asked: 'outline 4472,6888'")
    return got[1], int(got[2]), int(got[3])


# ---- the call ----------------------------------------------------------------------------------------------------------------

@call
def remake(what=None, *, on=None, out=None, let=None, take=None, without=None):
    """Makes a chosen picture again, of a green scarab or a black beetle, and of no other.

    When: The finished picture was made step by step, some of it by hand. I want it again: of its merge, or of a better one.
    Changes: nothing of a photograph. It is no finish for an animal of yours: no call here finds the outline or the crumbs of
        every animal. It writes a TIFF, a JPG, a small JPG and their record, and never over a file. It never asks
        and waits: of another merge it ends with an error that asks about each place that does not fit, and writes nothing until each has been looked at.
    Group: Beside the calls
    Asked as: make again, make the finished picture again, repeat, redo the finish, finished file, retouched, dust off, clean up by
        hand, apply my edits to a better merge, carry over, same finish, recipe of a picture, how was it finished
    Arguments:
        what (a finish's name): remake() lists them; the name alone prints its card.
        on (a photograph): from stack(...). S.master is the merge that it is made of.
        out (a file that is not there yet, .tif): the JPGs and the record get its name.
        let ({place: reason}): what may stand as this merge shows it. Each word answers one place, by the name that the call
            gave it when it asked: 'outline 4472,6888'. A word before the question is refused.
        take ({place: reason}): the same, for what goes: light beyond the outline, one crumb more. For a source: the chosen one
            is copied as it is here. {'outline': reason} answers
            for each piece of the outline that was asked and that no other word names; the record names them all.
        without (a thing's name, or a list): leaves one crumb unfilled or one hair out, as 'crumb 4'. The card names them.
    Example:
        remake('green-scarab-a2')
    Gives: a card; or what was made: .files, .same, True where every pixel is the chosen picture's, .record. Where it asks,
        an error with .asks, {place: what is asked}, most changed first, .places, and .sheets, pictures of each both ways.
    Costs: a card, nothing. Made again, one process after another, 2.5 GB of memory each and never more, and 10 to 17 GB of disk
        free in BENCH_STORE; what it takes is free again at the end. No graphics card, no shot, no render.
    Cannot: finish an animal of yours: the programs hold the places of two. It cannot bring back the stain that it drops or a
        place that it cuts, it fills no place that was not filled then, but for a crumb that it finds and `take` names, and another animal's merge it refuses. It does not compare the inside of the animal. For your own: develop with your function, and `python scripts/bench retouch` for a crumb by hand.
    Near: stack, develop, renders, look, studies
    """
    if what is None:
        if on is not None or out is not None:
            raise Refused(f'which finish? remake({(names() or ["name"])[0]!r}, on=S, out=...)')
        some = [Finish(n) for n in names()]
        print(f'{len(some)} finish{"es" * (len(some) != 1)}. remake(name) prints the card of one.')
        for f in some:
            print(f"  {f.name:<20} {f.card['answers']}")
        return some
    f = Finish(what)
    if on is None:
        if out is not None or let or take or without:
            raise Refused(f"of which photograph? remake({f.name!r}, on=S, out='again.tif')")
        print(f)
        return f
    if out is None:
        raise Refused(f"where shall it go? remake({f.name!r}, on=S, out='again.tif')")
    got = _make(f, on, _new(on, out), _Words(let, take), [without] if isinstance(without, str) else list(without or []))
    print(got)
    return got


def _new(S, out):
    """The four new files, none of them there yet, none beside a master or among anybody's captures."""
    out = pathlib.Path(out).resolve()
    if out.suffix.lower() not in ('.tif', '.tiff'):
        raise Refused(f'a finish is a TIFF of 16 bits with its JPGs beside it: name out= with .tif, not {out.name!r}')
    files = [out, out.with_suffix('.jpg'), out.with_name(f'{out.stem}-2400.jpg'), out.with_name(f'{out.name}.made.toml')]
    for f in files:
        if f.exists():
            raise FileExistsError(f'{f} is there already. Take a new name: nothing is written over')
    closed.refuse(out)
    if any(out.parent == p.parent.resolve() for p in S.renders) or out.parent.is_dir() and any(
            p.suffix.lower() in ('.tif', '.tiff') and ph.is_master(p) for p in out.parent.iterdir()):
        raise ValueError(f'{out.parent} holds a master. Nothing is written beside a master; name a folder of your own.')
    return files


@contextlib.contextmanager
def _place(disk=DISK):
    """An empty folder in BENCH_STORE, gone at the end; and one remake at a time in this store."""
    top = closed.folder(ph.home()) / 'remakes'
    top.mkdir(exist_ok=True)
    if shutil.disk_usage(top).free < disk + LEFT:
        raise OSError(f'{top} has too little room: {(disk + LEFT) / 1e9:.0f} GB must be free for the time it runs')
    with closed.alone(top / 'one-at-a-time', seconds=WAIT):
        for old in top.glob('at-work-*'):               # the lock is ours: whoever left it was ended by force
            shutil.rmtree(old, ignore_errors=True)
        room = top / f'at-work-{secrets.token_hex(4)}'
        (room / 'work').mkdir(parents=True)
        try:
            yield room / 'work'
        finally:
            shutil.rmtree(room, ignore_errors=True)


def versions():
    out = {'python': '.'.join(map(str, sys.version_info[:3]))}
    for k in LIBRARIES:
        with contextlib.suppress(importlib.metadata.PackageNotFoundError):
            out[k] = importlib.metadata.version(k)
    return out


def _make(f, S, files, words, without, keep=None, look=None):
    """All rows, in their order. `keep`: a function that is given the work folder before it goes, to learn the chosen picture. `look`: the same, for
    `through`: then nothing is written here."""
    if [S.lying[0], S.lying[1]] != f.card['of_size'] or S.turn != f.card['turn']:
        raise Refused(f"{f.name} is of a merge of {f.card['of_size'][0]} x {f.card['of_size'][1]} px, turned {f.card['turn']} to the left, and this one "
                      f'is {S.lying[0]} x {S.lying[1]}, turned {S.turn}. Its programs hold the places of one animal, in one capture')
    if not f.kept and keep is None:
        raise Refused(f'{f.name} keeps nothing of its chosen picture: {KEPT} is missing')
    for p in f.plates if keep is None else ():
        there = f.folder / 'chosen' / p
        if not there.is_file():
            raise Refused(f'chosen/{p} is missing in finishes/{f.name}: without it another merge cannot be held against the chosen picture')
        if _sha(there) != f.kept.get('plates', {}).get(p):
            print(f'  chosen/{p} IS NOT WHAT WAS KEPT OF THE CHOSEN PICTURE: somebody changed it since.')
    known = {t['name'] for some in f.kept.get('things', {}).values() for t in some}
    fixed = ('stain', 'cut')                            # what a program drops or cuts by itself: nothing leaves one of those out
    if [w for w in without if w not in known or w.startswith(fixed)]:
        raise Refused(f"without= takes {', '.join(sorted((k for k in known if not k.startswith(fixed)), key=lambda k: (k.split()[0], int(k.split()[1]))))}"
                      ', not ' + ', '.join(repr(w) for w in without if w not in known or w.startswith(fixed)))
    sha = _sha(S.master)
    marks, owed, by = debts(f, S, sha)
    now, then = versions(), f.kept.get('made_with', {})
    news = [f'{k} {now.get(k, "missing")}, not {v}' for k, v in then.items() if now.get(k) != v]
    if news:
        print('  THE LIBRARIES ARE NOT THOSE OF THE CHOSEN PICTURE: ' + '; '.join(news) + '. A pixel may differ for that alone.')
    if f.kept and f.text != f.kept.get('text'):
        print('  THE PROGRAMS ARE NOT THOSE THAT MADE THE CHOSEN PICTURE: its rows or its code were changed since.')
    book = ph.home() / 'remakes' / f'asked-{f.name}-{sha[:8]}-{f.text[:8]}'
    before = book.with_suffix('.json')                  # what was asked about this merge, by these programs: only that is answered
    before = json.loads(before.read_text('utf-8')) if before.is_file() else {}
    words.hold_to(before)
    depth = pathlib.Path(S.master).with_name('result.depth.tif')
    if any('the depth' in r['reads'] for r in f.rows) and not depth.is_file():
        raise Refused(f'{f.name} reads the depth map of the merge, {depth.name} beside the master, and there is none')
    with _place(f.card.get('disk_gb', DISK / 1e9) * 1e9) as work:
        run = _Run(f, S, work, words, without, {'the merge': str(S.master), 'the depth': str(depth)})
        run.keeping = keep is not None
        run.lay(another=keep is None and sha != f.kept.get('master_sha256'))
        for r in f.rows:
            if r.get('last') and words.asks:
                break
            run.row(r)
        idle = set(words.let) | set(words.take)
        idle -= words.used
        if words.asks:
            asks, sheets = run.shown(book)
            ph.write(book.with_suffix('.json'), before | asks)
            raise Asks(_asked(f, asks, idle, sheets), {k: v['asks'] for k, v in asks.items()}, sheets)
        if idle:
            raise Refused(f'nobody asked about {", ".join(sorted(idle))}: on this merge that word does nothing, and it would mislead in the record. '
                          'Nothing was written')
        made = [work / p for p in f.card['pictures']]
        told = _job(work, 'the last look', check='pixels', files=f.card['pictures'])[0]['pictures']
        shas = [told[p][0] for p in f.card['pictures']]
        if keep:
            keep(run, shas, now)
        if look:
            return look(run, shas)
        same = Finish(f.name).kept.get('pixels') == shas
        lit, box = _job(work, 'the count', check='counted', file=f.card['animal'])[0]['animal']
        x, y = (v - f.card['margin'] for v in box) if 'margin' in f.card else (0, 0)
        _, w, h = told[f.card['pictures'][0]]
        record = {'finish': f.name, 'finish_text': f.text, 'master_sha256': sha, 'same_pixels_as_the_chosen': same,
                  'frame': [x, y, w, h],
                  'layers': list(dict.fromkeys(r['mark'] for r in f.rows if r.get('mark') and run.touched.get(r['name'], 1))),
                  'marks': marks, 'owed': owed, 'owed_by': by, 'by': S.author, 'without': without, 'made_with': now, 'word': list(words.said.values()),
                  'row': [run.told(r, lit) for r in f.rows]}
        files[0].parent.mkdir(parents=True, exist_ok=True)
        _write(files, made, record)
    ph.write(ph.home() / 'files' / (ph.fingerprint(files[0]) + '.json'), {
        'stack': S.name, 'frame': {'turn': 0., 'crop': [x, y, w, h], 'margin': 0}, 'size': [w, h], 'made_by': f'finish {f.name}', 'true': True,
        'light': ph.fingerprint(S.master), 'code': True, 'picture': f.name, 'key': f.text, 'author': S.author, 'when': time.strftime('%Y-%m-%d %H:%M')})
    return Remade(files[:3], same, record, run.peaks)


SAYS = {'cut': 'what lies where a hand cut the outline. let: it is cut all the same',
        'missing': 'a part of the chosen picture that is not here. let: the file is made without it',
        'source': 'what a fill copies. let: the fill looks for a place by itself, and may find the same: see what it gives; take: it copies the chosen place as it is here. '
                  'Or without= that crumb',
        'place': 'what lies under a fill. let: it is filled all the same. Or without= that crumb',
        'outline': 'light beyond the chosen outline. let: a part of the animal, it may show; take: light of the merge, it is cut off',
        'crumb': 'let: it is left as this merge shows it; take: it is filled',
        'hair': 'let: it stands as this merge gives it; take: it goes',
        'stain': 'let: as this merge gives it'}


def _asked(f, asks, idle, sheets):
    """All that is asked, in the order of what it changes; of a long list the first, for .asks holds every one."""
    out = [f'{f.name} does not fit this merge by itself: {len(asks)} place{"s" * (len(asks) != 1)} to look at. Nothing was written.']
    kinds = {k.split()[0] for k in asks}
    out += [f'  {kind}: {what}' for kind, what in (SAYS | {m['kind']: m['asks'] for m in f.maps.values() if 'kind' in m}).items() if kind in kinds]
    shown = max(LISTED, sum(not v['goes'] for v in asks.values()))
    out += ['First what cannot be taken off, then what changes the finished file most:' if any(not v['goes'] for v in asks.values())
            else 'What changes the finished file most comes first:']
    out += [f'  {n}. {k}: {v["asks"]}' for n, (k, v) in enumerate(asks.items(), 1) if n <= shown]
    out += [f'  and {len(asks) - shown} that change less: .asks of this error has them all'] * (len(asks) > shown)
    k = next(iter(asks))
    out.append('See each of them by its number, on the left as let leaves it, on the right as take does (or with that place unfilled), with the '
               'chosen outline as a line: ' + ', '.join(sheets))
    out.append(f"Then answer all in one call, each by its name and with its reason: let={{{k!r}: '...'}}, take={{...}}. take={{'outline': '...'}} "
               'answers for each piece of the outline here that no other word names.')
    if idle:
        out.append(f'Nobody asked about {", ".join(sorted(idle))}.')
    return '\n'.join(out)


def _write(files, made, record):
    """The three pictures and their record, all or none."""
    put = []
    try:
        for file, was in zip(files, made):
            with closed.new(file) as part:
                shutil.copyfile(was, part)
            put.append(file)
        with closed.new(files[3]) as part:
            part.write_text(_toml({'picture': files[0].name, 'picture_sha256': _sha(files[0])} | record), 'utf-8')
    except BaseException:
        for file in put:
            file.unlink(missing_ok=True)
        raise


def _toml(record):
    flat = {k: v for k, v in record.items() if not isinstance(v, dict) and k not in ('word', 'row')}
    out = ['# What this picture was made of: scripts/bench/remake.py wrote it.'] + [f'{k} = {json.dumps(v)}' for k, v in flat.items()]
    for k, v in record.items():
        if isinstance(v, dict):
            out += ['', f'[{k}]', *(f'{json.dumps(a)} = {json.dumps(b)}' for a, b in v.items())]
    for k, r in [(k, r) for k in ('word', 'row') for r in record[k]]:
        out += ['', f'[[{k}]]', *(f'{a} = {json.dumps(b)}' for a, b in r.items())]
    return '\n'.join(out) + '\n'


class _Run:
    """One run of the rows over one merge."""

    def __init__(self, f, S, work, words, without, outside):
        self.f, self.S, self.work, self.words, self.without, self.outside = f, S, work, words, without, outside
        self.peaks, self.did, self.touched, self.keeping, self.found = {}, {}, {}, False, {}
        self.kept, self.prints, self.free, self.leave, self.used, self.cut = f.kept.get('things', {}), {}, [], [], {}, []
        self.hairs = self.stains = None
        self.another = False                            # another merge than the one that the picture was chosen from?
        self.apart = {}                                 # of each map the pieces that somebody let stand as this merge has them

    def lay(self, another):
        """Into the work folder: the finish's own files, and on another merge the maps of the chosen picture. On its own merge the rules of
        the hand hold, as they did, and no map is there."""
        self.another = another
        for name in self.f.own:
            shutil.copyfile(self.f.folder / name, self.work / name)
        for name in self.f.maps if another else ():
            shutil.copyfile(self.plate(name), self.work / f'chosen-{name}')

    def job(self, what, **job):
        got, said = _job(self.work, what, **job)
        self.peaks[what] = max(self.peaks.get(what, 0), got['peak'])
        return got, said

    def row(self, r):
        print(f"  {r['name']} ...", flush=True)
        if self._idle(r):
            return self._past(r)
        if r['name'] in self.f.fills:
            self._pins(self.f.fills[r['name']])
        said = self.start(r) if r.get('program') else ''
        check = {'crumbs': self._crumbs, 'hairs': self._hairs, 'stains': self._stains, 'fills': self._fills, 'outline': self._outline,
                 'covers': self._covers, 'cuts': self._cuts, 'map': self._map}.get(r.get('then'))
        if check:
            check(r, said)
        for g in r['gives']:
            if not (self.work / g).is_file():
                raise RuntimeError(f"row {r['name']!r} gives no {g}")
        self._as_it_says(r)

    def _idle(self, r):
        return r.get('only') == OTHER and not self.another

    def _past(self, r):
        """The light goes past a row that is for another merge than this one: the same file under the name that the next row reads."""
        spec = self.f.fills.get(r['name'])
        was, now = (self.work / v for v in ((spec['light'], spec['gives']) if spec else (r['was'], r['now'])))
        now.unlink(missing_ok=True)
        os.link(was, now)
        self.prints[now.name], self.touched[r['name']] = _sha(now), 0
        self.did[r['name']] = 'left out: it is for another merge than the chosen one'

    def start(self, r):
        inside = [_file(q) for q in r['reads'] if not q.startswith('the ')] + ['sources.json', 'leave.json']
        return self.job(f"row {r['name']!r}", program=str(self.f.folder / r['program']), args=[self.outside.get(a, a) for a in r.get('args', [])],
                        reads=inside, outside=[self.outside[q] for q in r['reads'] if q in self.outside])[1]

    def _as_it_says(self, r):
        """What a row changed is measured and not believed: the files of the rows before it are the same but for those that it gives, and
        a row that stands the merge upright changes no light."""
        for g, was in self.prints.items():
            if g not in r['gives'] and (not (self.work / g).is_file() or _sha(self.work / g) != was):
                raise Refused(f"row {r['name']!r} changed {g}, and does not say that it gives it: light can change so with no mark. Nothing was made")
        if r['changes'] == 'nothing' and 'the merge' in r['reads']:
            px = self.job('the merge upright', check='turned', file='up.npy', merge=self.outside['the merge'], turn=self.f.card['turn'])[0]['px']
            if px:
                raise Refused(f"row {r['name']!r} says that it changes nothing, and {px} px of up.npy are not those of the merge. Nothing was made")
        self.prints |= {g: _sha(self.work / g) for g in r['gives']}

    def shown(self, book):
        """All that is asked, in the order of what it changes, and pictures of it. The last row makes the finish twice: with every place that
        is asked let, and with every one taken; a fill that is asked about is left out there."""
        asks = self.words.asks
        of = lambda *kinds: [[v['x'], v['y']] for k, v in asks.items() if k.split()[0] in kinds]
        names = [f'asked-{w}.npy' for w in ('let', 'take')]
        for name, let in zip(names, (True, False)):
            leave = self.leave + (of('crumb') if let else [[v['x'], v['y']] for k, v in asks.items() if k.split()[0] in ('source', 'place') and not v['goes']])
            fresh = set()                               # what is made again here: each row that reads of it runs again
            for r in self.f.rows:
                spec, m, then = self.f.fills.get(r['name']), self._map_of(r), r.get('then')
                again = bool(fresh & {_file(q) for q in r['reads']})
                if self._idle(r):
                    if not again:
                        continue
                    self._past(r)
                elif spec and (again or of('source', 'place', *['crumb'] * bool(spec['found']))):
                    if spec['found']:
                        shutil.copyfile(self.work / 'dust-all.npy', self.work / spec['found'])
                        self.job('the crumbs', check='found', leave=leave, file=spec['found'], step=spec['step'])
                    self._pins(spec, of('source') if let else [], leave)
                    self.start(r)
                elif then == 'outline':
                    if again:
                        shutil.copyfile(self.work / 'alpha.npy', self.work / 'alpha-free.npy')
                    self.job('the outline', check='held', file='alpha-free.npy', free=self.free + of('outline') * let, out='alpha.npy', chosen=self.plate('outline.png'))
                    if not let and of('hair'):
                        self.job('the hairs', check='back', file='alpha.npy', was='alpha-rim.npy', all=[[t['x'], t['y']] for t in self.hairs], off=of('hair'))
                elif m and of(m['kind']):
                    self.job(f"the map of {r['name']}", check='mapped', file=f"free-{m['file']}", chosen=self.plate(m['file']), step=m['step'], out=m['file'],
                             free=self.apart[m['file']] + of(m['kind']) * let)
                elif again or r.get('last'):
                    self.start(r)
                else:
                    continue
                fresh |= set(r['gives'])
            self.job('the sheet', check='pieces', file=self.f.card['pictures'][0], body=self.f.card['animal'], margin=self.f.card.get('margin'),
                     places=list(asks.values()), out=name)
        for old in book.parent.glob(book.name + '-*.png'):
            old.unlink()
        got = self.job('the sheet', check='sheet', files=names, places=[v | {'name': k} for k, v in asks.items()], chosen=self.plate('outline.png'),
                       out=str(book))[0]
        out = {}
        for q in got['order']:
            seen = f"; in the finished file up to {q['most']} of 255, {q['over']} px by more than {SEEN}" if q['goes'] else ''
            out[q['name']] = {'asks': q['asks'] + seen, 'goes': q['goes']}
        return out, got['files']

    def plate(self, name):
        return str(self.f.folder / 'chosen' / name)

    def told(self, r, animal):
        out = {'row': r['name'], 'what': r['what'], 'kind': r['kind']} | ({'mark': r['mark']} if r.get('mark') and not self._idle(r) else {})
        px = self.touched.get(r['name'])
        did = self.did.get(r['name'], '')
        if px is not None:
            out |= {'px': px, 'share_of_the_animal': round(px / max(animal, 1), 6)}
            did += f'{", " * bool(did)}{px} px, {100 * px / max(animal, 1):.2f} % of the animal'
        return out | ({'did': did} if did else {}) | ({'things': self.found[r['name']]} if self.found.get(r['name']) else {})

    # ---- what stands after a row: the same things found, the same source, the thing still there, the outline held -------------------

    def _same(self, kind, things, words_for_new, words_for_gone):
        """The things of this merge held against the chosen ones. Gives back [(thing, its name or None, 'let' or 'take' or '')]."""
        out, kept = [], self.kept.get(kind + 's', [])
        for t in things:
            was = _near(kept, t['x'], t['y'])
            out.append((t, was and was['name'], '' if was or self.keeping else self.words.about(kind, t['x'], t['y'], words_for_new(t))))
        for was in kept:
            if not _near(things, was['x'], was['y']) and not self.keeping:
                self.words.about(kind, was['x'], was['y'], words_for_gone(was), goes=False)
        return out

    def _crumbs(self, r, said):
        finder = {k: next(s for s in self.f.fills.values() if s['found'])[k] for k in ('found', 'step')}
        finder['file'] = finder.pop('found')
        shutil.copyfile(self.work / finder['file'], self.work / 'dust-all.npy')
        things = self.job('the crumbs', check='found', **finder)[0]['things']
        got = self._same('crumb', things,
                         lambda t: f'found here, {t["px"]} px, and the chosen picture has nothing filled there',
                         lambda t: f'{t["name"]} of the chosen picture is not found on this merge, so nothing would be filled')
        leave = [[t['x'], t['y']] for t, name, word in got if name in self.without or not name and word != 'take' and not self.keeping]
        self.leave = [[t['x'], t['y']] for t, name, word in got if name in self.without or word == 'let']
        if leave:
            self.job('the crumbs', check='found', leave=leave, **finder)
        self.crumbs = [t for t in things if [t['x'], t['y']] not in leave]
        self.did[r['name']] = f'{len(things)} found, {len(self.crumbs)} to fill'

    def _of(self, spec):
        """The things of the chosen picture that this row of fills fills."""
        return [t for t in self.kept.get(spec['things'], []) if t.get('row', spec['row']) == spec['row']]

    def _pins(self, spec, free=(), leave=None):
        """The source of each fill is the chosen one: a fill never looks for another by itself. Unless somebody let it. And the places that
        stay unfilled, for a row whose places a hand typed."""
        pins = {f"{t['x']},{t['y']}": t['source'] for t in self._of(spec)
                if not self.keeping and [t['x'], t['y']] not in free and f"source {t['x']},{t['y']}" not in self.words.let}
        if leave is None and not spec['found']:
            self.leave += [[t['x'], t['y']] for t in self._of(spec) if t['name'] in self.without]
        (self.work / 'sources.json').write_text(json.dumps(pins), 'utf-8')
        (self.work / 'leave.json').write_text(json.dumps(self.leave if leave is None else leave), 'utf-8')

    def _fills(self, r, said):
        spec = self.f.fills[r['name']]
        used = json.loads((self.work / spec['used']).read_text('utf-8'))
        used = [{'x': int(k.split(',')[0]), 'y': int(k.split(',')[1])} | (v if isinstance(v, dict) else {'source': v}) for k, v in used.items()]
        self.used[r['name']] = used
        self._covers(r | {'was': spec['light'], 'now': spec['gives'], 'mask': spec['mask'], 'bits': spec['bits']}, said)
        for q in self.job('what the fills laid', check='truly', was=spec['light'], now=spec['gives'], mask=spec['mask'],
                          things={f"{t['x']},{t['y']}": t for t in used})[0]['things'] if used else ():
            if max(map(abs, q['best'])) > 1:
                raise Refused(f"row {r['name']!r} says that it filled {q['name']} from {_off(next(t['source'] for t in used if [t['x'], t['y']] == [q['x'], q['y']]))} beside "
                              f"it, and what it laid is not like that place: likeness {q['like']:.2f}, and {q['there']:.2f} at {_off(q['best'])} from there. Nothing was made")
        self.did[r['name']] = (f"{len(used)} {spec['called']} filled with light from beside them" if used or not r.get('only') else
                               'nothing filled: the fault that it mends is not here')
        self.found[r['name']] = [f"{(_near(self._of(spec), t['x'], t['y']) or {'name': t.get('name', 'a new crumb')})['name']} at {t['x']},{t['y']}"
                                 for t in used]
        if self.keeping:
            return
        filled = [t for t in self._of(spec) if t['name'] not in self.without and (not spec['found'] or _near(self.crumbs, t['x'], t['y']))]
        copies = {}
        for t in filled:
            now, name = _near(used, t['x'], t['y']), f"source {t['x']},{t['y']}"
            if now is None and name in self.words.let:
                raise Refused(f"{name}: there is no clean place beside {t['name']}, so it would stay as it is, unsaid. without={t['name']!r} says so. "
                              'Nothing was written')
            if now is None or now['source'] != t['source']:
                self.words.about('source', t['x'], t['y'], f"{t['name']} was filled from {_off(t['source'])} beside it, and here "
                                 + (f"from {_off(now['source'])}" if now else 'that place is not clean, so it was not filled'), goes=False)
            else:
                copies[t['name']] = [c + FAR_OFF - REACH for c in t['corner']] + t['source']
            if now and name in self.words.said:
                self.words.said[name]['did'] = f"filled from {_off(now['source'])} beside it"
        what = {'file': spec['light'], 'chosen': self.plate('round-the-fills.npz')}
        for q in self.job('what the fills copy', check='copied', things=copies, mask=spec['mask'], **what)[0]['things'] if copies else ():
            t = next(t for t in filled if t['name'] == q['name'])
            if q['like'] < LIKE:
                self.words.about('source', t['x'], t['y'], f"what lies where {t['name']} is filled from, {_off(t['source'])} beside it, is not what lay there, and "
                                 f"the fill would copy it: likeness {q['like']:.3f}, and {LIKE} is the least", box=_near(used, t['x'], t['y']).get('box', [t['x'] - 20, t['y'] - 20, 40, 40]))
                if f"source {t['x']},{t['y']}" in self.words.let:
                    self.words.said[f"source {t['x']},{t['y']}"]['did'] = 'no other place was better: filled from the same one'
                elif f"source {t['x']},{t['y']}" in self.words.take:
                    self.words.said[f"source {t['x']},{t['y']}"]['did'] = f"filled from the chosen place, {_off(t['source'])} beside it, as it is here"
        self._under('place', filled, spec['light'])

    def _under(self, kind, things, light):
        """Does the thing still lie where it lay for the chosen picture?"""
        if not things:
            return
        at = {t['name']: t['corner'] for t in things}
        for q in self.job('the things under the fills', check='alike', things=at, file=light, chosen=self.plate('round-the-fills.npz'))[0]['things']:
            if max(map(abs, q['moved'])) > SHIFT or q['like'] < LIKE:
                t = next(t for t in things if t['name'] == q['name'])
                self.words.about(kind, t['x'], t['y'], f"what lies under {t['name']} is not what lay there: moved by {q['moved'][0]:+d},{q['moved'][1]:+d} px, "
                                 f"likeness {q['like']:.3f}, and {LIKE} is the least", goes=False)

    def _covers(self, r, said):
        """A row that lays covers or a tone by a rule: it changes light only where its own mask says so."""
        fine = self.job(f"what {r['name']} changed", check='changed', was=r['was'], now=r['now'], mask=r['mask'], bits=r.get('bits', 0))[0]
        if fine['outside']:
            raise Refused(f"row {r['name']!r} changed {fine['outside']} px that its own mask does not name. Nothing was made")
        self.touched[r['name']] = fine['px' if r['name'] in self.f.fills else 'moved']
        if said.strip():
            self.did[r['name']] = said.strip().splitlines()[-1]

    def _cuts(self, r, said):
        """The places that a hand cut out of the outline: on another merge the same things must lie there."""
        self.cut = [{'name': k, 'x': v['at'][0], 'y': v['at'][1], 'box': v['box']} for k, v in json.loads((self.work / 'cuts.json').read_text('utf-8')).items()]
        self.did[r['name']] = f'{len(self.cut)} places at the outline cut to black by hand'
        self.found[r['name']] = [f"{t['name']} at {t['x']},{t['y']}" for t in self.cut]
        if not self.keeping:
            self._under('cut', self.kept.get('cuts', []), r['light'])

    def _map_of(self, r):
        return next((m for m in self.f.maps.values() if m['row'] == r['name'] and 'kind' in m), None)

    def _map(self, r, said):
        """On another merge the map of the chosen picture holds; each piece where this merge's own differs is asked about."""
        if not self.another:
            return
        m = self._map_of(r)
        own, free = f"free-{m['file']}", []
        (self.work / m['file']).replace(self.work / own)
        spec = {'check': 'mapped', 'file': own, 'chosen': self.plate(m['file']), 'step': m['step']}
        pieces = self.job(f"the map of {r['name']}", **spec)[0]['pieces']
        for q in pieces:
            if self.words.about(m['kind'], q['x'], q['y'], f"{q['px']} px that this merge's own map {'has' if q['more'] else 'lacks'}, and the chosen one does not"
                                if q['more'] else f"{q['px']} px that the chosen map has, and this merge's own lacks", box=q['box'], px=q['px']) == 'let':
                free.append([q['x'], q['y']])
        self.job(f"the map of {r['name']}", free=free, out=m['file'], **spec)
        self.apart[m['file']] = free
        self.did[r['name']] = f'{len(pieces)} pieces held to the chosen map' + f', {len(free)} of them free of it' * bool(free)

    def _hairs(self, r, said):
        hairs = [{'x': h[0], 'y': h[1], 'long': h[2]} for h in json.loads((self.work / 'hairs.json').read_text('utf-8'))]
        got = self._same('hair', hairs,
                         lambda t: f'a hair of {t["long"]} px, and the chosen picture has none there',
                         lambda t: f'{t["name"]} of the chosen picture is not given back on this merge')
        off = [[t['x'], t['y']] for t, name, word in got if name in self.without or word == 'take']
        if off:
            shutil.copyfile(self.work / 'alpha.npy', self.work / 'alpha-whole.npy')
            self.job('the hairs', check='back', file='alpha.npy', was='alpha-rim.npy', all=[[t['x'], t['y']] for t in hairs], off=off)
        stay = [(t, name) for t, name, word in got if [t['x'], t['y']] not in off]
        self.hairs = hairs
        self.did[r['name']] = f'{len(stay)} hairs given back by their own light'
        self.found[r['name']] = [f"{name or 'a new hair'} at {t['x']},{t['y']}" for t, name in stay]

    def _stains(self, r, said):
        some = [{'x': int(x), 'y': int(y), 'px': int(n)} for y, x, n in re.findall(r'stain dropped at (\d+) (\d+) (\d+) px', said)]
        self._same('stain', some, lambda t: f'a loose piece of {t["px"]} px was dropped here, and the chosen picture has it',
                   lambda t: f'{t["name"]} of the chosen picture is not dropped on this merge')
        self.stains = some
        self.did[r['name']] = f'{len(some)} stain{"s" * (len(some) != 1)} dropped'
        self.found[r['name']] = [f"at {t['x']},{t['y']}" for t in some]

    def _outline(self, r, said):
        if self.keeping:
            return
        spec = {'check': 'held', 'file': 'alpha-free.npy', 'chosen': self.plate('outline.png')}
        (self.work / 'alpha.npy').replace(self.work / 'alpha-free.npy')
        whole = next(f for f in ('alpha-whole.npy', 'alpha-free.npy') if (self.work / f).is_file())     # a hair that somebody took off is not missing
        first = self.job('the outline', whole=whole, shown=self.plate('shown.png'), **spec)[0]
        for q in first['pieces']:
            if self.words.about('outline', q['x'], q['y'], f"{q['px']} px of light beyond the chosen outline", box=q['box'], px=q['px']) == 'let':
                self.free.append([q['x'], q['y']])
        for q in first['missing']:
            self.words.about('missing', q['x'], q['y'], f"{q['px']} px that the chosen picture shows, and here they are black", goes=False, box=q['box'], px=q['px'])
        got = self.job('the outline', free=self.free, out='alpha.npy', **spec)[0]
        self.did[r['name']] = f"{got['px held']} px held to the chosen outline" + f", {len(self.free)} places free of it" * bool(self.free)


def _off(source):
    return f'{source[0]:+d},{source[1]:+d} px'


# ---- to keep a chosen picture, and to hold a finish to its form ---------------------------------------------------------------

def keep(name, S, out, like=()):
    """Writes `chosen/`: what is kept of the chosen picture, out of a run over the merge that it was made of. `like`: the files of
    the chosen picture; where a pixel differs nothing is kept."""
    import numpy as np
    from PIL import Image
    f = Finish(name)

    def learn(run, shas, now):
        for file, sha in zip(like, shas):
            there = _job(run.work, 'the chosen file', check='pixels', files=[str(pathlib.Path(file).resolve())])[0]['pictures']
            if [v[0] for v in there.values()] != [sha]:
                raise Refused(f'{pathlib.Path(file).name} differs from what the finish makes: nothing was kept')
        (f.folder / 'chosen').mkdir(exist_ok=True)
        a = np.load(run.work / 'alpha.npy')
        Image.fromarray(a).save(f.folder / 'chosen/outline.png', optimize=True)
        _job(run.work, 'what the chosen picture shows', check='lit', file=f.card['pictures'][0], body=f.card['animal'], margin=f.card.get('margin'),
             out=str(f.folder / 'chosen/shown.png'))
        named = lambda some, kind: [{'name': f'{kind} {k}', 'x': t['x'], 'y': t['y']} for k, t in enumerate(some, 1)]
        for m in f.maps:
            shutil.copyfile(run.work / m, f.folder / 'chosen' / m)
        parts, things, many = [], {}, len(f.fills) > 1
        for row, used in run.used.items():
            spec = f.fills[row]
            some = [{'name': u.get('name', f'crumb {k}'), 'x': u['x'], 'y': u['y']} | ({'row': row} if many else {}) | {'source': u['source']}
                    for k, u in enumerate(used, 1)]
            things.setdefault(spec['things'], []).extend(some)
            parts.append({'file': spec['light'], 'mask': spec['mask'], 'things': {t['name']: t | {k: u[k] for k in ('box',) if k in u} for t, u in zip(some, used)}})
        if run.cut:
            things['cuts'] = [{k: v for k, v in t.items() if k != 'box'} for t in run.cut]
            parts.append({'file': next(r['light'] for r in f.rows if r.get('then') == 'cuts'), 'things': {t['name']: t for t in run.cut}})
        at = _job(run.work, 'the light round the fills', check='print_of', parts=parts, out=str(f.folder / 'chosen/round-the-fills.npz'))[0]['things']
        for t in [t for some in things.values() for t in some]:
            t['corner'] = at[t['name']]
        for some, kind in ((run.hairs, 'hair'), (run.stains, 'stain')):
            if some is not None:
                things[kind + 's'] = named(some, kind)
        told = {'text': f.text, 'master_sha256': _sha(S.master), 'pixels': shas, 'made_with': now,
                'plates': {p: _sha(f.folder / 'chosen' / p) for p in f.plates}, 'things': things}
        (f.folder / KEPT).write_text(_kept(told), 'utf-8', newline='\n')
    return _make(f, S, _new(S, out), _Words({}, {}), [], keep=learn)


def _kept(told):
    """The text of `things.json`: a thing a line."""
    lines = [f'  {json.dumps(k)}: ' + json.dumps(v) for k, v in told.items() if k != 'things']
    things = ',\n'.join(f'    {json.dumps(k)}: [\n' + ',\n'.join(f'      {json.dumps(t)}' for t in v) + '\n    ]' for k, v in told['things'].items())
    return '{\n' + ',\n'.join([*lines, '  "things": {\n' + things + '\n  }']) + '\n}\n'


def check():
    """What is wrong with the finishes, a line each; an empty list when all is well."""
    wrong = []
    for d in sorted(p for p in _root().iterdir() if p.is_dir() and p.name != '__pycache__') if _root().is_dir() else []:
        say = lambda what: wrong.append(f'finishes/{d.name}: {what}')
        try:
            f = Finish(d.name)
        except (Refused, ValueError, KeyError) as why:
            say(str(why))
            continue
        for k in ('answers', 'also', 'of', 'cannot', 'of_size', 'turn', 'pictures', 'animal', 'licence', 'rights', 'from'):
            if k not in f.card:
                say(f'its card lacks {k}')
        if f.kept.get('text') != f.text:
            say('its rows or programs were changed since the chosen picture was made with them: python scripts/finishes.py --keep')
        for file in ('README.md', KEPT, *(f'chosen/{p}' for p in f.plates)):
            if not (d / file).is_file():
                say(f'it lacks {file}')
        say_changed = [p for p in f.plates if (d / 'chosen' / p).is_file() and _sha(d / 'chosen' / p) != f.kept.get('plates', {}).get(p)]
        if say_changed:
            say(f'chosen/{", chosen/".join(say_changed)} is not what was kept of the chosen picture')
        for note in f.card.get('merge', []):
            if not note.get('by_hand') or not note.get('from') or not re.fullmatch('[0-9a-f]{64}', str(note.get('sha256'))) or 'marks' not in note:
                say('a note on a merge does not say by whom, from what, of which file, or what it owes')
        for file in sorted(p for p in d.rglob('*') if p.is_file() and '__pycache__' not in p.parts):
            if file.suffix in ('.py', '.toml', '.md', '.json'):
                for what, found in _loose.private(file.read_text('utf-8'), places=False):
                    say(f'{file.name} holds something private: a {what}, {found!r}')
            if file.stat().st_size > 2_000_000:
                say(f'{file.name} has {file.stat().st_size:,} bytes, and 2,000,000 are the most')
    return wrong


__all__ = ['remake']
