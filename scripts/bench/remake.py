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
CARD, KEPT, MOST, SPARE, DISK = 'finish.toml', 'chosen/things.json', 2.5, 8., 6e9      # GB of a row; GB that stay free; bytes on the disk
LIBRARIES = ('opencv-python', 'numpy', 'scipy', 'tifffile', 'pillow')
MARKS = ('chosen', 'toned', 'cut to black', 'mixed', 'moved', 'parted', 'added', 'drawn', 'given back')
KINDS = ('rule', 'hand', 'drawn')
NEAR = 12                                               # px: a thing of another merge is the chosen one if it lies so near
LIKE, SHIFT = .97, 1                                    # what lies under a fill: the least likeness, and px off at the most
LISTED = 12                                             # places of one kind that a question prints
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
                body = json.dumps(self.card.get('row', []), sort_keys=True)
            h.update(f'{f.name}\n{len(body)}\n{body}'.encode())
        return h.hexdigest()[:32]

    def __repr__(self):
        c, out = self.card, []
        out.append(f"{self.name}: {c['answers']}")
        out.append(f"  of {c['of']}. {c['cannot']}")
        for k, r in enumerate(self.rows, 1):
            mark = f' MARK: {r["mark"]}.' if r.get('mark') else ''
            out.append(f"  {k}. {r['name']} ({', '.join(r['kind'])}): {r['what']} It reads {', '.join(r['reads'])}.{mark}")
        for what, some in self.kept.get('things', {}).items():
            out.append(f"  {what}: " + ', '.join(f"{t['name']} at {t['x']},{t['y']}" for t in some))
        out.append(f"  made again: remake({self.name!r}, on=S, out='again.tif'). Its page: finishes/{self.name}/README.md")
        return '\n'.join(out)


class Asks(Refused):
    """The finish does not fit this merge by itself. `asks`: {name: what is asked}, each to be looked at, and answered in let= or take=;
    `places`: [(x, y)], for look(at=); `sheet`: a picture of them, each as `let` leaves it and as `take` does."""

    def __init__(self, words, asks, sheet):
        super().__init__(words)
        self.asks, self.places, self.sheet = asks, [_name(k)[1:3] for k in asks], sheet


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
        lines += [f'  said by hand: {k}: {v}' for k, v in r.get('words', {}).items()]
        lines.append(f"  a place x, y of the merge lies at x {-r['frame'][0]:+d}, y {-r['frame'][1]:+d} of the file")
        lines.append(f"  marks: {', '.join(r['layers'] + r['marks'])}")
        lines += [f'  the merge owes: {w}' for w in r['owed']]
        return '\n'.join(lines)


def names():
    return sorted(d.name for d in _root().iterdir() if (d / CARD).is_file()) if _root().is_dir() else []


def _file(read):
    return read.partition(' of ')[0]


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
        if 'drawn' in r.get('kind', []) and r.get('mark') != 'drawn':
            say('draws and is not marked drawn')
        for read in r.get('reads', []):
            file, _, of = read.partition(' of ')
            if file in ('the merge', 'the depth'):
                continue
            if file not in last:
                say(f'reads {file}, and no row before it gives that')
            elif len({q['name'] for q in f.rows if file in q.get('gives', [])}) > 1 and not of:
                say(f'reads {file}, which more than one row gives: say of which')
            elif of and last[file] != of:
                say(f'reads {read}, and there it is of {last[file]} by then')
        last |= dict.fromkeys(r.get('gives', []), r.get('name'))
        if r.get('name') in seen:
            say('stands there twice')
        seen.add(r.get('name'))
    return out


# ---- the merge, and what it owes ---------------------------------------------------------------------------------------------

def _sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while part := f.read(1 << 24):
            h.update(part)
    return h.hexdigest()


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
            [sys.executable, '-B', str(pathlib.Path(__file__).with_name('rows.py')), str(file)], env=env, stdout=out,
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


ALL = 'outline'                                         # in take=: each piece of it that nothing else names


class _Words:
    """What somebody said by hand: `let`, it may stand as this merge shows it; `take`, it is taken off. Each by a name such as
    'crumb 1667,4568'. What nobody asked about is refused at the end: a word that does nothing misleads."""

    def __init__(self, let, take):
        self.let, self.take, self.used, self.asks = dict(let or {}), dict(take or {}), set(), {}
        self.rest = []
        for k, v in [*self.let.items(), *self.take.items()]:
            if not isinstance(v, str) or not v.strip():
                raise Refused(f'{k!r} needs a reason in words: they stay in the record of the file')
            if k == ALL and k in self.take:
                continue
            _name(k)
        both = set(self.let) & set(self.take)
        if both:
            raise Refused(f'{", ".join(both)} stands in let= and in take=')

    def about(self, kind, x, y, asks, goes=True):
        """'let', 'take', or '' and then it is asked. `goes`: there is something here that could be taken off."""
        for some, word in ((self.let, 'let'), (self.take, 'take')):
            for k in some:
                if k == ALL:
                    continue
                q = _name(k)
                if q[0] == kind and max(abs(q[1] - x), abs(q[2] - y)) <= max(NEAR, q[3]):
                    if word == 'take' and not goes:
                        raise Refused(f'take= {k}: there is nothing here to take off, for {asks}. Say let=, or finish another merge')
                    self.used.add(k)
                    return word
        if kind == ALL and ALL in self.take:
            self.used.add(ALL)
            self.rest.append(f'{x},{y}')
            return 'take'
        self.asks[f'{kind} {x},{y}'] = asks
        return ''

    def places(self, some, kind):
        return [(k, _name(k)[1:]) for k in some if k != ALL and _name(k)[0] == kind]

    def told(self):
        said = {f'{word} {k}': v for word, some in (('let', self.let), ('take', self.take)) for k, v in some.items() if k in self.used}
        return said | ({'the outline places that take outline answered': ' '.join(self.rest)} if self.rest else {})


def _name(k):
    got = re.fullmatch(r'(outline|crumb|hair|stain|source|place) (\d+),(\d+)(?:,(\d+))?', str(k))
    if not got:
        raise Refused(f"{k!r} is no place that was asked about. It is written as it was asked: 'outline 4472,6891', or with half the "
                      "side of a square, 'outline 4472,6891,45'")
    return got[1], int(got[2]), int(got[3]), int(got[4] or 0)


# ---- the call ----------------------------------------------------------------------------------------------------------------

@call
def remake(what=None, *, on=None, out=None, let=None, take=None, without=None):
    """Makes one chosen picture again, of one green scarab; its programs know no other animal.

    When: The finished green scarab was made step by step, some of it by hand. I want it again: of its merge, or of a better one.
    Changes: nothing of a photograph. It is no finish for an animal of yours: no call here finds the outline or the crumbs of
        every animal. It writes a TIFF, a JPG, a small JPG and their record, and never over a file. It may ask:
        of another merge it writes nothing until each place that does not fit has been looked at.
    Group: Beside the calls
    Asked as: make again, make the finished picture again, repeat, redo the finish, finished file, retouched, dust off, clean up by
        hand, apply my edits to a better merge, carry over, same finish, recipe of a picture, how was it finished
    Arguments:
        what (a finish's name): remake() lists them; the name alone prints its card.
        on (a photograph): from stack(...). S.master is the merge that it is made of.
        out (a file that is not there yet, .tif): the JPGs and the record get its name.
        let ({place: reason}): what may stand as this merge shows it. The places as they were asked: 'outline 4472,6891'. A
            third number is half the side of a square round it, in px, for a place with small pieces beside it.
        take ({place: reason}): the same, for what goes: light beyond the outline, one crumb more. {'outline': reason} answers
            for each piece of the outline that no other word names.
        without (a thing's name, or a list): leaves one crumb unfilled or one hair out, as 'crumb 4'. The card names them.
    Example:
        remake('green-scarab-a2')
    Gives: a card; or what was made: .files, .same, True where every pixel is the chosen picture's, .record. Where it asks,
        an error with .asks, {place: what is asked}, .places, and .sheet, a picture of each as let and as taken.
    Costs: a card, nothing. Made again, one process after another, 2.5 GB of memory each and never more, and 6 GB of disk in
        BENCH_STORE that are free again at the end. No graphics card, no shot, no render.
    Cannot: finish an animal of yours: the programs hold the places of that one. It cannot bring back the stain that it drops,
        and another animal's merge it refuses. For your own: develop with your function, and `python scripts/bench retouch` for a crumb by hand.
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
def _place():
    """An empty folder in BENCH_STORE, gone at the end; and one remake at a time in this store."""
    top = closed.folder(ph.home()) / 'remakes'
    top.mkdir(exist_ok=True)
    if shutil.disk_usage(top).free < DISK + 4e9:
        raise OSError(f'{top} has too little room: {DISK / 1e9:.0f} GB are needed for the time it runs')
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


def _make(f, S, files, words, without, keep=None):
    """All rows, in their order. `keep`: a function that is given the work folder before it goes, to learn the chosen picture."""
    if [S.lying[0], S.lying[1]] != f.card['of_size'] or S.turn != f.card['turn']:
        raise Refused(f"{f.name} is of a merge of {f.card['of_size'][0]} x {f.card['of_size'][1]} px, turned {f.card['turn']} to the left, and this one "
                      f'is {S.lying[0]} x {S.lying[1]}, turned {S.turn}. Its programs hold the places of one animal, in one capture')
    if not f.kept and keep is None:
        raise Refused(f'{f.name} keeps nothing of its chosen picture: {KEPT} is missing')
    known = {t['name'] for some in f.kept.get('things', {}).values() for t in some}
    if [w for w in without if w not in known or w.startswith('stain')]:
        raise Refused(f"without= takes {', '.join(sorted((k for k in known if not k.startswith('stain')), key=lambda k: (k.split()[0], int(k.split()[1]))))}"
                      ', not ' + ', '.join(repr(w) for w in without if w not in known or w.startswith('stain')))
    sha = _sha(S.master)
    marks, owed, by = debts(f, S, sha)
    now, then = versions(), f.kept.get('made_with', {})
    news = [f'{k} {now.get(k, "missing")}, not {v}' for k, v in then.items() if now.get(k) != v]
    if news:
        print('  THE LIBRARIES ARE NOT THOSE OF THE CHOSEN PICTURE: ' + '; '.join(news) + '. A pixel may differ for that alone.')
    if f.kept and f.text != f.kept.get('text'):
        print('  THE PROGRAMS ARE NOT THOSE THAT MADE THE CHOSEN PICTURE: its rows or its code were changed since.')
    depth = pathlib.Path(S.master).with_name('result.depth.tif')
    if any('the depth' in r['reads'] for r in f.rows) and not depth.is_file():
        raise Refused(f'{f.name} reads the depth map of the merge, {depth.name} beside the master, and there is none')
    with _place() as work:
        run = _Run(f, S, work, words, without, {'the merge': str(S.master), 'the depth': str(depth)})
        run.keeping = keep is not None
        for r in f.rows:
            if r.get('last') and words.asks:
                break
            run.row(r)
        idle = set(words.let) | set(words.take)
        idle -= words.used
        if words.asks:
            sheet = run.shown(ph.home() / 'remakes' / f'asked-{f.name}-{sha[:8]}.png')
            raise Asks(_asked(f, words.asks, idle, sheet), words.asks, sheet)
        if idle:
            raise Refused(f'nobody asked about {", ".join(sorted(idle))}: on this merge that word does nothing, and it would mislead in the record. '
                          'Nothing was written')
        made = [work / p for p in f.card['pictures']]
        told = _job(work, 'the last look', check='pixels', files=f.card['pictures'])[0]['pictures']
        shas = [told[p][0] for p in f.card['pictures']]
        if keep:
            keep(run, shas, now)
        same = Finish(f.name).kept.get('pixels') == shas
        lit, box = _job(work, 'the count', check='counted', file=f.card['animal'])[0]['animal']
        x, y = (v - f.card['margin'] for v in box)
        _, w, h = told[f.card['pictures'][0]]
        record = {'finish': f.name, 'finish_text': f.text, 'master_sha256': sha, 'same_pixels_as_the_chosen': same,
                  'frame': [x, y, w, h],
                  'layers': list(dict.fromkeys(r['mark'] for r in f.rows if r.get('mark') and run.touched.get(r['name'], 1))),
                  'marks': marks, 'owed': owed, 'owed_by': by, 'by': S.author, 'without': without, 'made_with': now, 'words': words.told(),
                  'row': [run.told(r, lit) for r in f.rows]}
        files[0].parent.mkdir(parents=True, exist_ok=True)
        _write(files, made, record)
    ph.write(ph.home() / 'files' / (ph.fingerprint(files[0]) + '.json'), {
        'stack': S.name, 'frame': {'turn': 0., 'crop': [x, y, w, h], 'margin': 0}, 'size': [w, h], 'made_by': f'finish {f.name}', 'true': True,
        'light': ph.fingerprint(S.master), 'code': True, 'picture': f.name, 'key': f.text, 'author': S.author, 'when': time.strftime('%Y-%m-%d %H:%M')})
    return Remade(files[:3], same, record, run.peaks)


SAYS = {'outline': 'light beyond the chosen outline. let: a part of the animal, it may show; take: light of the merge, it is cut off',
        'crumb': 'let: it is left as this merge shows it; take: it is filled',
        'hair': 'let: it stands as this merge gives it; take: it goes',
        'stain': 'let: as this merge gives it',
        'source': 'where a fill came from. let: it may look for another place by itself',
        'place': 'what lies under a fill. let: it is filled all the same'}


def _asked(f, asks, idle, sheet):
    """All that is asked, one kind after another; of a long list the largest, for .asks holds every one."""
    out = [f'{f.name} does not fit this merge by itself: {len(asks)} place{"s" * (len(asks) != 1)} to look at. Nothing was written.']
    for kind in SAYS:
        some = [(k, v) for k, v in asks.items() if k.startswith(kind + ' ')]
        out += [f'{kind}, {SAYS[kind]}:'] if some else []
        out += [f'  {k}: {v}' for k, v in some[:LISTED]]
        out += [f'  and {len(some) - LISTED} smaller ones: .asks of this error has them all'] * (len(some) > LISTED)
    k = next(iter(asks))
    out.append(f'See each of them, left as let leaves it, right as take does, the chosen outline as a line: {sheet}')
    out.append(f"Then answer all in one call, each with its "
               f"reason: let={{{k!r}: '...'}}, take={{...}}. take={{'outline': '...'}} answers for each piece of the outline that no other word names.")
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
    flat = {k: v for k, v in record.items() if not isinstance(v, dict) and k != 'row'}
    out = ['# What this picture was made of: scripts/bench/remake.py wrote it.'] + [f'{k} = {json.dumps(v)}' for k, v in flat.items()]
    for k, v in record.items():
        if isinstance(v, dict):
            out += ['', f'[{k}]', *(f'{json.dumps(a)} = {json.dumps(b)}' for a, b in v.items())]
    for r in record['row']:
        out += ['', '[[row]]', *(f'{k} = {json.dumps(v)}' for k, v in r.items())]
    return '\n'.join(out) + '\n'


class _Run:
    """One run of the rows over one merge."""

    def __init__(self, f, S, work, words, without, outside):
        self.f, self.S, self.work, self.words, self.without, self.outside = f, S, work, words, without, outside
        self.peaks, self.did, self.touched, self.keeping, self.found = {}, {}, {}, False, {}
        self.kept = f.kept.get('things', {})

    def job(self, what, **job):
        got, said = _job(self.work, what, **job)
        self.peaks[what] = max(self.peaks.get(what, 0), got['peak'])
        return got, said

    def row(self, r):
        print(f"  {r['name']} ...", flush=True)
        said = ''
        if r['name'] == self.f.card.get('fills', {}).get('row') and not self.keeping:
            self._pins()
        if r.get('program'):
            inside = [_file(q) for q in r['reads'] if not q.startswith('the ')] + ['sources.json']
            args = [self.outside.get(a, a) for a in r.get('args', [])]
            _, said = self.job(f"row {r['name']!r}", program=str(self.f.folder / r['program']), args=args, reads=inside,
                               outside=[self.outside[q] for q in r['reads'] if q in self.outside])
        check = {'crumbs': self._crumbs, 'hairs': self._hairs, 'stains': self._stains, 'fills': self._fills, 'outline': self._outline}.get(r.get('then'))
        if check:
            check(r, said)
        for g in r['gives']:
            if not (self.work / g).is_file():
                raise RuntimeError(f"row {r['name']!r} gives no {g}")

    def shown(self, file):
        """A picture of all that is asked. The last row makes the finish twice: with the outline as this merge gives it, and held."""
        places, last = [[*_name(k)[:3]] for k in self.words.asks], next(r for r in self.f.rows if r.get('last'))
        names, held = [f'asked-{w}.npy' for w in ('let', 'take')], self.work / 'alpha.npy'
        held.replace(self.work / names[1])
        for w, was in zip(('let', 'take'), ('alpha-free.npy', names[1])):
            shutil.copyfile(self.work / was, held)
            self.row(last)
            self.job('the sheet', check='pieces', file=self.f.card['pictures'][0], body=self.f.card['animal'], margin=self.f.card['margin'],
                     places=places, out=f'asked-{w}.npy')
        self.job('the sheet', check='sheet', files=names, places=places, chosen=str(self.f.folder / 'chosen/outline.png'), out=str(file))
        return file

    def told(self, r, animal):
        out = {'row': r['name'], 'what': r['what'], 'kind': r['kind']} | ({'mark': r['mark']} if r.get('mark') else {})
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
        spec = {'file': 'dust-half.npy', 'step': 2}
        things = self.job('the crumbs', check='found', **spec)[0]['things']
        got = self._same('crumb', things,
                         lambda t: f'found here, {t["px"]} px, and the chosen picture has nothing filled there',
                         lambda t: f'{t["name"]} of the chosen picture is not found on this merge, so nothing would be filled')
        leave = [[t['x'], t['y']] for t, name, word in got if name in self.without or not name and word != 'take' and not self.keeping]
        if leave:
            self.job('the crumbs', check='found', leave=leave, **spec)
        self.crumbs = [t for t in things if [t['x'], t['y']] not in leave]
        self.did[r['name']] = f'{len(things)} found, {len(self.crumbs)} to fill'

    def _pins(self):
        """The source of each fill is the chosen one: a fill never looks for another by itself. Unless somebody let it."""
        free = [p for _, p in self.words.places(self.words.let, 'source')]
        for k, p in self.words.places(self.words.let, 'source'):
            self.words.used.add(k)
        pins = {f"{t['x']},{t['y']}": t['source'] for t in self.kept['crumbs'] if not _near([{'x': x, 'y': y} for x, y, _ in free], t['x'], t['y'])}
        (self.work / 'sources.json').write_text(json.dumps(pins), 'utf-8')

    def _fills(self, r, said):
        used = json.loads((self.work / 'sources-used.json').read_text('utf-8'))
        used = [{'x': int(k.split(',')[0]), 'y': int(k.split(',')[1]), 'source': v} for k, v in used.items()]
        self.used = used
        fine = self.job('the fills', check='changed', was='up.npy', now='up-clean.npy', mask='drawn.npy')[0]
        if fine['outside']:
            raise Refused(f"row {r['name']!r} changed {fine['outside']} px that its own mask does not name. Nothing was made")
        self.touched[r['name']], self.did[r['name']] = fine['px'], f'{len(used)} crumbs filled with light from beside them'
        self.found[r['name']] = [f"{(_near(self.kept.get('crumbs', []), t['x'], t['y']) or {'name': 'a new crumb'})['name']} at {t['x']},{t['y']}"
                                 for t in used]
        if self.keeping:
            return
        filled = [t for t in self.kept['crumbs'] if t['name'] not in self.without and _near(self.crumbs, t['x'], t['y'])]
        for t in filled:
            now = _near(used, t['x'], t['y'])
            if now is None or now['source'] != t['source']:
                if not any(max(abs(x - t['x']), abs(y - t['y'])) <= NEAR for _, (x, y, _) in self.words.places(self.words.let, 'source')):
                    self.words.about('source', t['x'], t['y'], f"{t['name']} was filled from {_off(t['source'])} beside it, and here "
                                     + (f"from {_off(now['source'])}" if now else 'that place is not clean, so it was not filled'))
        if filled:
            at = {t['name']: t['corner'] for t in filled}
            for q in self.job('the things under the fills', check='alike', file='up.npy', things=at,
                              chosen=str(self.f.folder / 'chosen/round-the-fills.npz'))[0]['things']:
                if max(map(abs, q['shift'])) > SHIFT or q['like'] < LIKE:
                    t = next(t for t in filled if t['name'] == q['name'])
                    self.words.about('place', t['x'], t['y'], f"what lies under {t['name']} is not what lay there: moved by {q['shift'][0]},{q['shift'][1]} px, "
                                     f"likeness {q['like']:.3f}, and {LIKE} is the least", goes=False)

    def _hairs(self, r, said):
        hairs = [{'x': h[0], 'y': h[1], 'long': h[2]} for h in json.loads((self.work / 'hairs.json').read_text('utf-8'))]
        got = self._same('hair', hairs,
                         lambda t: f'a hair of {t["long"]} px, and the chosen picture has none there',
                         lambda t: f'{t["name"]} of the chosen picture is not given back on this merge')
        off = [[t['x'], t['y']] for t, name, word in got if name in self.without or word == 'take']
        if off:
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
        spec = {'check': 'held', 'file': 'alpha.npy', 'chosen': str(self.f.folder / 'chosen/outline.png')}
        free = [list(p) for _, p in self.words.places(self.words.let, 'outline')]
        shutil.copyfile(self.work / 'alpha.npy', self.work / 'alpha-free.npy')
        first = self.job('the outline', free=[], hold=False, **spec)[0]
        for q in sorted(first['pieces'], key=lambda q: -q['px']):
            q['r'] = max(q['box'][2:]) // 2 + 6
            inside = next((k for k, (x, y, half) in self.words.places(self.words.let, 'outline')
                           if max(abs(x - q['x']), abs(y - q['y'])) <= max(half, NEAR)), None)
            if inside:
                self.words.used.add(inside)
                for p in free:
                    if not p[2] and max(abs(p[0] - q['x']), abs(p[1] - q['y'])) <= NEAR:
                        p[2] = q['r']
            else:
                self.words.about('outline', q['x'], q['y'], f"{q['px']} px, up to {q['most'] / 2.55:.0f} % more opaque than in the chosen picture")
        got = self.job('the outline', free=free, hold=True, **spec)[0]
        self.did[r['name']] = (f"{got['px held']} px held to the chosen outline" + f", {len(free)} places free of it" * bool(free))
        self.pieces = first['pieces']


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
        named = lambda some, kind: [{'name': f'{kind} {k}', 'x': t['x'], 'y': t['y']} for k, t in enumerate(some, 1)]
        crumbs = named(run.used, 'crumb')
        at = _job(run.work, 'the light round the fills', check='print_of', mask='drawn.npy', file='up.npy',
                  things={t['name']: [t['x'], t['y']] for t in crumbs}, out=str(f.folder / 'chosen/round-the-fills.npz'))[0]['things']
        for t, u in zip(crumbs, run.used):
            t |= {'source': u['source'], 'corner': at[t['name']]}
        told = {'text': f.text, 'master_sha256': _sha(S.master), 'pixels': shas, 'made_with': now,
                'things': {'crumbs': crumbs, 'hairs': named(run.hairs, 'hair'), 'stains': named(run.stains, 'stain')}}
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
        for file in ('README.md', KEPT, 'chosen/outline.png', 'chosen/round-the-fills.npz'):
            if not (d / file).is_file():
                say(f'it lacks {file}')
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
