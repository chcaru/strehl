"""The studies: finished things, each with the program that made it and a small preview, to be opened on another photograph.

    from bench import studies
    studies()                                                   # all of them, a line each
    studies('a beetle as a night sky')                          # the nearest, in your own words
    studies('star-chart')                                       # the card of one: what one sees, what it needs, on whom it ran
    studies('star-chart', on=S)                                 # opened on your photograph, or what that photograph lacks
    studies('two-lights', master='a.tiff', crossed='b.tiff')    # the same with the files named by hand

A study is a folder: `study.toml` (the card), `make.py` (the program), `README.md`, `preview.jpg`. The repository's stand in
`studies/`; one from anywhere else is named by its folder. `studies/README.md` holds the form; `check()` holds a study to it.
"""
import ast
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import textwrap
import threading
import time
import tomllib

from . import loosen as _loose
from .help import call
from .shelf import Refused, shelf as _search

SH = sys.modules[__package__ + '.shelf']                    # the module: the package gives its name to the call
CARD, PROGRAM, PAGE, PREVIEW = 'study.toml', 'make.py', 'README.md', 'preview.jpg'
OWN = 'own.txt'                                             # which text of which study is the house's own
LACKS, LATER = 3, 4                                         # what a program ends with when the photograph lacks something, or the PC memory
ONE, ALL, SIDE = 200_000, 3_000_000, 1600                   # bytes of a preview, of all previews, and its longer side
SOURCE = ('.py', '.html', '.js', '.css', '.wgsl', '.toml', '.md')
MOST, LEAST = 6., 8.                                        # GB: what one program may hold, and what must stay free on this PC


def _root():
    return SH.ROOT / 'studies'


def words():
    """What a study may ask of a photograph, from `studies/words.toml`: {word: {what, gives}}."""
    if not (_root() / 'words.toml').is_file():
        raise Refused('this copy lacks the folder studies/: git sparse-checkout add studies')
    return tomllib.loads(SH._text(_root() / 'words.toml'))


def _named(word):
    """A word as Python writes it: other-places is given as other_places=."""
    return word.replace('-', '_')


class Study:
    """One study. `name`, `folder`, `card`, `author`; `ours`, whether its program may run here; `held`, on whom it ran; `state`,
    'tied to its animal' or 'carries over: 3 subjects'; `needs` and `helps`, the words for the files it takes; `memory`, in GB, as measured."""

    def __init__(self, folder):
        self.folder = pathlib.Path(folder).resolve()
        self.name = self.folder.name
        self.card = SH.read_card(self.folder / CARD)
        wrong = ([f'the name of its folder {SH.short(self.name)}'] if SH.short(self.name) else []) + SH.faults(self.card)
        if wrong:
            raise Refused(f'{ascii(self.name)} has a card that cannot be shown: {ascii(wrong[0])[1:-1][:200]}')
        self.entry = SH.Entry(self.name, 'study', self.folder, self.card)
        self.author, self.state, self.held = self.entry.author, self.entry.state, self.entry.held
        for k in ('files', 'helps'):
            v = self.card.get('needs', {}).get(k, [])
            if not isinstance(v, list) or not all(isinstance(w, str) and re.fullmatch('[a-z-]{1,32}', w) for w in v):
                raise Refused(f'{self.name} has a card that cannot be shown: needs.{k} is a list of words')

    @property
    def needs(self):
        return list(self.card.get('needs', {}).get('files', []))

    @property
    def helps(self):
        return list(self.card.get('needs', {}).get('helps', []))

    @property
    def memory(self):
        got = re.match(r'\d+(\.\d+)?', str(self.card.get('cost', {}).get('memory', '')))
        return float(got[0]) if got else 0.

    @property
    def faster(self):
        """The library that makes it faster where it is there: never needed."""
        return str(self.card.get('cost', {}).get('faster', ''))

    def parts(self):
        """The files that run, or that a program of it reads. Compiled ones are left out, and never read either."""
        return sorted(f for f in self.folder.rglob('*') if f.is_file() and '__pycache__' not in f.relative_to(self.folder).parts
                      and f.relative_to(self.folder).as_posix() not in (CARD, PAGE, PREVIEW))

    @property
    def text(self):
        """All that runs, or that a program of it reads: every file but the card, the page and the preview, one after the other."""
        return ''.join(f'--- {f.relative_to(self.folder).as_posix()}\n{f.read_bytes().decode("utf-8", "backslashreplace")}'
                       for f in self.parts()).replace('\r\n', '\n')

    @property
    def mark(self):
        """The fingerprint of its text. One changed letter, and it is another study."""
        return SH._print_of(self.text)

    @property
    def ours(self):
        """Is this very text the house's own, or has the person said that its author is trusted?"""
        here = self.folder.is_relative_to(SH.ROOT.resolve())            # a copy that lies elsewhere has other neighbours
        return here and (self.name, self.mark) in own() or (self.author, self.mark) in trusted()

    @property
    def preview(self):
        return self.folder / PREVIEW

    def __repr__(self):
        return f"{self.name} ({self.state}): {SH.claim(self.card['answers'], self.author)}"

    def __str__(self):
        c, rows, known = self.card, [], words()
        say = lambda k, v: rows.extend(_wrapped(k, v)) if v else None
        claim = lambda s: SH.claim(s, self.author) if s else ''
        about = lambda w: f"{_named(w)}=  {known.get(w, {}).get('what', 'a word that this copy does not know')}"
        say(self.name, claim(c['answers']))
        say('one sees', claim(c.get('shows', '')))
        say('it leaves', claim(c.get('leaves_as', '')))
        for w in self.needs:
            say('needs', about(w))
        for w in self.helps:
            say('may take', about(w))
        say('places', ', '.join(c.get('needs', {}).get('places', [])))
        say('ground', 'the animal alone on a dark ground' if c.get('needs', {}).get('dark_ground') else '')
        say('turn', 'turn=1 stands a merge upright whose camera lay on its side, and is taken when nothing is said; turn=0 for a level camera'
            if {'master', 'planes', 'depth'} & {*self.needs} else '')
        say('ran on', '; '.join(f"{r.get('subject')} ({r.get('result', 'tried')}{': ' + claim(r['why']) if r.get('why') else ''})"
                                for r in self.entry.rows) or 'nobody has said')
        say('so', self.state)
        say('unsure', claim(c.get('unsure', '')))
        say('memory', f'{self.memory:g} GB at the most, as measured' if self.memory else '')
        say('faster', f'with {claim(self.faster)}; it does not need it' if self.faster else '')
        say('its rights', claim(c.get('rights', '')))
        say('see', f'{_near(self.preview)}, then {_near(self.folder / PAGE)}')
        more = ''.join(f', {_named(w)}=...' for w in self.needs if w not in ('master', 'depth'))      # a photograph has the others itself
        say('on yours', f"studies({_called(self)!r}, {', '.join(_named(w) + '=...' for w in self.needs)})"
            + (f", or studies({_called(self)!r}, on=S{more})" if {'master', 'planes'} & {*self.needs} else ''))
        if not self.ours:
            say('it waits', _untrusted(self))
        return '\n'.join(rows)


def _near(file):
    try:
        return file.relative_to(SH.ROOT.resolve()).as_posix()
    except ValueError:
        return str(file)


def _called(s):
    """How this study is named in a call: by its name if it stands among the repository's, else by its folder."""
    return s.name if s.folder.parent == _root().resolve() else _near(s.folder)


def _wrapped(key, body):
    return textwrap.wrap(' '.join(str(body).split()), 104, initial_indent=f'  {key:<11}' if len(key) < 11 else f'  {key}  ',
                         subsequent_indent=' ' * 13, break_long_words=False, break_on_hyphens=False)


class Made:
    """What came of a study on one photograph. `made`: True, or False when the photograph lacks something, and then `lacks` says
    what; `later` when only this PC lacks the memory just now. `folder` and `files`: what was made; `marks`: the line that has to stand under it; `numbers`: what was measured,
    `memory_gb` among them, the most that its program held."""

    def __init__(self, study, lacks='', folder=None, said='', later=False):
        self.study, self.lacks, self.folder, self.said, self.later = study, lacks, folder, said, later
        note = folder / 'made.json' if folder else None
        note = json.loads(note.read_text('utf-8')) if note and note.is_file() else {}
        self.made, self.memory = not lacks, note.get('numbers', {}).get('memory_gb')
        self.files = [folder / f for f in note.get('files', [])] or (sorted(folder.iterdir()) if folder else [])
        self.marks, self.numbers = note.get('marks', ''), note.get('numbers', {})

    def __bool__(self):
        return self.made

    def __repr__(self):
        if self.lacks:
            return f"{self.study} {'was not made' if self.later else 'cannot be made of this photograph'}: {self.lacks}"
        rows = [f'{self.study}, in {self.folder}: ' + ', '.join(f.name for f in self.files)]
        rows += [f'  has to stand under it: {self.marks}'] if self.marks else []
        return '\n'.join(rows + [f"  {k.replace('_', ' ')}: {v}" for k, v in self.numbers.items()])


# --- whose program it is ----------------------------------------------------------------------------------------------

def _rows(file):
    rows = [[c.strip() for c in row.split('|')] for row in SH._text(file).splitlines()] if file and file.is_file() else []
    return {(r[0], r[1]): r[2:] for r in rows if len(r) > 2 and r[0][:1] != '#'}


def own():
    """{(name, mark): [whose]}: the studies whose present text the house itself wrote, from `studies/own.txt`."""
    return _rows(_root() / OWN)


def _trust_file():
    home = os.environ.get('BENCH_STORE')
    return pathlib.Path(home) / 'trusted-studies.txt' if home and pathlib.Path(home).is_dir() else None


def trusted():
    """{(author, mark): [when, what the person said]}: kept in BENCH_STORE, for this PC alone."""
    return _rows(_trust_file())


def _untrusted(s):
    whose = ('its card says that this house wrote it, and no row of studies/own.txt says so of this text' if s.author in SH.HOUSE
             else f'it is by {s.author}, and a stranger\'s program can do to this PC whatever you can')
    return (f'{whose}. Read {_near(s.folder / PROGRAM)}, then ask your person: "Trust the author?" With a yes in their own words: '
            f'python scripts/studies.py --trust {_called(s)} "what they said"')


def trust(what, said):
    """Writes down, for this PC, that its person trusts the author of one study, in the person's own words. It holds for that
    author and this very text: a name can be typed by anybody, so another text by the same name asks again."""
    s, said = find(what), ' '.join(str(said).split())
    if not said or '|' in said or len(said) > 200:
        raise Refused('trust takes what the person said, in their own words: a sentence without |, 200 signs at the most')
    file = _trust_file()
    if file is None:
        raise Refused('BENCH_STORE names no folder that exists: the word of a person is kept there')
    if s.ours:
        return f'{s.name} may run here already'
    if not file.is_file():
        SH._save(file, '# Whose studies may run on this PC: author | mark of the text | when | what its person said.\n')
    with open(file, 'a', encoding='utf-8', newline='\n') as f:
        f.write(f"{s.author} | {s.mark} | {time.strftime('%Y-%m-%d')} | {said}\n")
    return f'{s.name}, by {s.author}, may run on this PC from now on, as long as its text stays as it is'


def sign_own(what):
    """Writes one row into `studies/own.txt`: this text is by an agent of this house. Whoever made the study writes the row; a merge
    never does, and `--check` says when it is missing."""
    s = find(what)
    if s.author not in SH.HOUSE:
        raise Refused(f"{s.name} is by {s.author}, and this house did not write it. Its person's word lets it run: --trust")
    if not s.folder.is_relative_to(SH.ROOT.resolve()):
        raise Refused(f'{s.name} does not lie in this repository')
    file, row = _root() / OWN, f'{s.name} | {s.mark} | {s.author}'
    rows = [r for r in (SH._text(file).splitlines() if file.is_file() else []) if r.split('|')[0].strip() != s.name]
    head = [r for r in rows if r[:1] == '#'] or [
        "# Studies that this house's own agents wrote: name | mark of the text | who. Who made the study makes its row:",
        '# python scripts/studies.py --own NAME. One changed letter in its program, and the row is made again.']
    SH._save(file, '\n'.join(head + sorted([r for r in rows if r and r[0] != '#'] + [row])) + '\n')
    return row


# --- find, and open on another photograph -----------------------------------------------------------------------------

def every():
    """The studies of the repository, by name. One whose card cannot be shown is left out, and `check` says why."""
    out = []
    for d in sorted(_root().iterdir()) if _root().is_dir() else []:
        if (d / CARD).is_file():
            try:
                out.append(Study(d))
            except (Refused, OSError, ValueError, KeyError):
                continue
    return out


def find(what):
    """A study by its name in `studies/`, or by its folder anywhere."""
    if isinstance(what, Study):
        return what
    words()                                                 # it says so when this copy lacks the folder
    here, inside = pathlib.Path(str(what)), SH.ROOT / str(what)
    if re.fullmatch(r'[\w-]+', str(what)) and (_root() / str(what) / CARD).is_file():
        return Study(_root() / str(what))
    for d in (here, inside):
        if (d / CARD).is_file():
            return Study(d)
    raise Refused(f"no study is called {str(what)!r}. studies('in your own words') searches, studies() lists them")


def files_of(S):
    """What a photograph of the bench has for a study: its master, how it is turned, and the depth map beside that master."""
    got = {'master': pathlib.Path(S.master), 'turn': S.turn}
    deep = [f for f in (got['master'].with_name('result.depth.tif'), got['master'].with_suffix('.depth.tif')) if f.is_file()]
    return got | ({'depth': deep[0]} if deep else {})


def missing(s, given):
    """In words: which of the files a study needs were not given, or are not there. '' when all are."""
    known, out = words(), []
    for w in s.needs + [h for h in s.helps if given.get(_named(h))]:
        about, v = known.get(w), given.get(_named(w))
        if about is None:
            out.append(f'it asks for {w!r}, a word that this copy does not know')
        elif v in (None, '', []):
            out.append(f"it needs {about['what']} ({_named(w)}=). How it comes by it: {about['gives']}")
        else:
            out += [f'{_named(w)}= names {f}, and that is not there' for f in (v if isinstance(v, (list, tuple)) else [v])
                    if not pathlib.Path(f).exists()]
    return '. '.join(out)


def _place(s, out):
    if out is None:
        home = os.environ.get('BENCH_STORE')
        if not home or not pathlib.Path(home).is_dir():
            raise Refused('where shall it go? out= names a new folder, or BENCH_STORE a folder that exists')
        top, n = pathlib.Path(home) / 'studies', 1
        while (top / f'{s.name}-{n}').exists():
            n += 1
        out = top / f'{s.name}-{n}'
    out = pathlib.Path(out).resolve()
    if out.is_file() or out.is_dir() and any(out.iterdir()):
        raise Refused(f'{out} holds something already: name a new folder. Nothing is written over')
    if out.is_relative_to(s.folder) or out.is_relative_to(_root().resolve()):
        raise Refused('what is made does not lie among the studies: a repository keeps previews only. Name a folder elsewhere')
    return out


def _watch(p, over, most):
    """Ends the program that was started here, and no other, before it takes the memory of this PC. `most` gets what it held."""
    import psutil
    try:
        me = psutil.Process(p.pid)
        while p.poll() is None:
            now = [q.memory_info() for q in [me, *me.children(recursive=True)]]
            held = sum(getattr(m, 'private', m.rss) for m in now) / 2 ** 30
            most[0] = max(most[0], sum(getattr(m, 'peak_pagefile', m.rss) for m in now) / 2 ** 30)
            free = psutil.virtual_memory().available / 2 ** 30
            if held > MOST or free < LEAST and held > 1:
                over.append(f'it held {held:.1f} GB with {free:.1f} GB free on this PC, and was ended. A smaller window, or a '
                            'smaller side= if it has one, takes less')
                for q in me.children(recursive=True):
                    q.kill()
                p.kill()
                return
            time.sleep(.2)
    except psutil.Error:
        return


# The house's own kit is there before the program is: `import kit` finds that one, whatever lies beside a study from elsewhere.
START = ('import sys, runpy, importlib, os; root, names, file = sys.argv[1:4]; sys.path.insert(0, root); '
         '[importlib.import_module(n) for n in names.split(",")]; sys.path[:2] = [os.path.dirname(file)]; sys.argv = sys.argv[3:]; '
         'runpy.run_path(file, run_name="__main__")')


def run(s, given, out=None):
    """The program of a study on the files given: a `Made`."""
    import psutil
    s = find(s)
    if not s.ours:
        raise Refused(f'{s.name} does not run: {_untrusted(s)}')
    given = {_named(k): v for k, v in given.items() if v is not None}
    lack = missing(s, given)
    if lack:
        return Made(s.name, lack)
    free = psutil.virtual_memory().available / 2 ** 30
    need = s.memory or 2.                                  # one that was never measured is taken for a middling one
    if free < need + LEAST:
        return Made(s.name, f'it takes {need:g} GB of memory, {free:.1f} GB are free on this PC, and {LEAST:g} stay free '
                            'for the rest. Try it again later', later=True)
    out, home = _place(s, out), s.folder
    line, takes = [], {*map(_named, s.needs + s.helps)}
    for k, v in given.items():
        if not re.fullmatch(r'[A-Za-z]\w*', k):
            raise Refused(f'{k!r} is no name of an argument')
        some = [str(pathlib.Path(f).resolve()) if k in takes or isinstance(f, (str, pathlib.Path)) and f and pathlib.Path(f).is_file()
                else str(f) for f in (v if isinstance(v, (list, tuple)) else [v])]
        name = '--' + k.replace('_', '-')
        line += [name, *some] if len(some) > 1 else [f'{name}={some[0]}']
    out.mkdir(parents=True, exist_ok=True)
    apart = None if home.is_relative_to(SH.ROOT.resolve()) else out / '.program'
    if apart:                                               # from elsewhere only what the mark covers runs, with no neighbour of its folder
        home = apart / s.name
        for f in [*s.parts(), *(s.folder / n for n in (CARD, PAGE) if (s.folder / n).is_file())]:
            to = home / f.relative_to(s.folder)
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, to)
    env = {**os.environ, 'PYTHONIOENCODING': 'utf-8', 'PYTHONPYCACHEPREFIX': str(out / '.none'),       # compiled files lying about are not read
           'PYTHONPATH': os.pathsep.join([str(_root()), *filter(None, [os.environ.get('PYTHONPATH')])])}
    for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
        env.setdefault(k, '4')                             # each thread of these keeps memory, even one that waits
    over, most = [], [0.]
    shared = ','.join(sorted(f.stem for f in _root().glob('*.py')))
    p = subprocess.Popen([sys.executable, '-B', '-c', START, str(_root()), shared, str(home / PROGRAM), *line, f'--out={out}'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, cwd=out,
                         stdin=subprocess.DEVNULL)
    threading.Thread(target=_watch, args=(p, over, most), daemon=True).start()
    said = p.communicate()[0].decode('utf-8', 'replace').replace('\r\n', '\n')
    if apart:
        shutil.rmtree(apart, ignore_errors=True)
    lack, later = ([row[len(w):] for row in said.splitlines() if row.startswith(w)] for w in ('LACKS: ', 'LATER: '))
    if p.returncode and not any(out.iterdir()):
        out.rmdir()
    if p.returncode == LACKS and lack:
        return Made(s.name, ' '.join(lack))
    if over or p.returncode == LATER and later:
        return Made(s.name, (over or later)[0], later=True)
    if p.returncode:
        raise Refused(f'{s.name} ended with {p.returncode}. The end of what it said:\n' + '\n'.join(said.strip().splitlines()[-6:]))
    _note(s, out, most[0])
    return Made(s.name, folder=out, said=said)


def _note(s, out, most):
    """What the runner knows and the program may not: how much memory was held, and which text of it ran."""
    file = out / 'made.json'
    told = json.loads(file.read_text('utf-8')) if file.is_file() else {'files': sorted(f.name for f in out.iterdir())}
    told['numbers'] = told.get('numbers', {}) | {'memory_gb': round(max(most, told.get('numbers', {}).get('memory_gb') or 0), 2)}
    file.write_text(json.dumps(told | {'study': s.name, 'text': s.mark}, indent=1), 'utf-8')


def ran(what, folder, subject, result='carried', why=''):
    """Writes a row of what came of a study onto its card, out of the folder that a run of it made: the memory is the one measured
    there, and never typed. `subject` is the kind of animal, by its label; `result` 'carried' when somebody has looked at the
    picture and would keep it, else 'tried', and `why`."""
    s, file = find(what), pathlib.Path(folder) / 'made.json'
    if not file.is_file():
        raise Refused(f'{folder} holds no made.json: a row comes out of a run, studies({s.name!r}, master=..., out=...)')
    told = json.loads(file.read_text('utf-8'))
    if told.get('study') != s.name or told.get('text') != s.mark:
        raise Refused(f'what lies in {folder} was made by another study, or by another text of {s.name}: open it once more')
    row = {'subject': subject, 'result': result, 'why': why, 'memory': told['numbers']['memory_gb'], 'text': s.mark}
    rows = [r for r in s.card.get('ran', []) if r.get('subject') != subject] + [{k: v for k, v in row.items() if v != ''}]
    card = s.card | {'ran': rows, 'cost': s.card.get('cost', {}) | {'memory': f"{max(r.get('memory', 0) for r in rows):g} GB"}}
    wrong = SH.faults(card)
    if wrong:
        raise Refused('; '.join(wrong))
    SH._save(s.folder / CARD, SH.card_text(card))
    return Study(s.folder)


@call
def studies(what=None, *, on=None, out=None, **more):
    """Finds a finished study of another animal, and opens it on your photograph.

    When: What could I make of this picture that nobody expects? And would that one work on my beetle?
    Changes: nothing of a photograph. Opened on one, it writes new files into a new folder. It never asks, but a study by a
        stranger does not run before your person has said that its author is trusted.
    Group: Beside the calls
    Asked as: study, studies, inspiration, ideas, art, poster, hologram, film of the stack, star chart, stereo, template, example,
        gallery, something new, surprise me, show me what others made, open on mine
    Arguments:
        what (a study's name, a folder that holds one, or a sentence): a name prints its card. A sentence is a search. Nothing
            at all lists them.
        on (a photograph): from stack(...). Its master, its turn and the depth map beside that master are taken from it.
        out (a new folder): where the files go. Without it, a new one in BENCH_STORE.
        more (files and numbers, by name): master=, depth=, planes=, crossed=, places=, as the card asks, a path each; and any
            number of the study's own, which its README names.
    Example:
        studies('star-chart')
    Gives: a card, or the list. Opened on a photograph: .made, .folder, .files, .marks, the line that has to stand under the
        picture, and .numbers. Where the photograph lacks something .made is False, and .lacks says what, and what would give it.
    Costs: a card, nothing. Opened on a photograph, one program of its own, 6 GB of memory at the most: it is refused when this
        PC has too little free, and ended before it runs short.
    Cannot: say that a study suits your animal: look at what it made. Nor put your own among them: write one as
        studies/README.md says, and python scripts/studies.py --check holds it to the form.
    Near: shelf, stack, window
    """
    asked = on is not None or out is not None or more
    if what is None:
        if asked:
            raise Refused("which study? studies('star-chart', on=S)")
        return _list()
    try:
        s = find(what)
    except Refused:
        if asked or not re.search(r'\w', str(what)) or not _root().is_dir() or re.search(r'[/\\]', str(what)):
            raise
        return _search(str(what), kind='study', n=5)
    if not asked:
        print(s)
        return s
    given = {}
    if on is not None:                                      # a photograph has more than this study takes
        given = {k: v for k, v in files_of(on).items() if k == 'turn' or k in map(_named, s.needs + s.helps)}
    got = run(s, given | more, out)
    print(got)
    return got


def _list():
    words()
    some = sorted(every(), key=lambda s: (-s.entry.carries, s.name))
    print(f'{len(some)} studies. Look at studies/<name>/{PREVIEW} before you read further. studies(name) prints a card.')
    for s in some:
        print(f"  {s.name:<20} {SH.claim(s.card['answers'], s.author)}")
        print(f"  {'':<20} {s.state}; needs {', '.join(s.needs)}{'' if s.ours else '; waits for a word about its author'}")
    return SH.Shown(some)


# --- the check --------------------------------------------------------------------------------------------------------

def check(folders=None):
    """What is wrong with the studies, a line each; an empty list when all is well. `folders` names some that stand elsewhere."""
    known, wrong, size, here = words(), [], 0, folders is None
    some = ([d for d in sorted(_root().iterdir()) if d.is_dir() and d.name[0] not in '._'] if here
            else [pathlib.Path(f).resolve() for f in folders])
    for d in some:
        wrong += [f'{d.name}: {w}' for w in _wrong(d, known, here)]
        size += (d / PREVIEW).stat().st_size if (d / PREVIEW).is_file() else 0
    if size > ALL:
        wrong.append(f'the previews hold {size:,} bytes together: {ALL:,} are the most')
    if not here:
        return wrong
    try:
        page = SH._text(_root() / PAGE)
        wrong += [] if _table(page) == page else [f'the table of studies/{PAGE} is not what the cards say: python scripts/studies.py --write']
    except (Refused, OSError) as why:
        wrong.append(str(why))
    standing = {d.name for d in some} | {f.parent.name for f in (SH.ROOT / 'experiments').glob(f'agent-toolbox-*/*/{CARD}')}
    wrong += [f'studies/{OWN} names {name}, and there is no such study' for name, _ in own() if name not in standing]
    for f in sorted(p for p in _root().iterdir() if p.is_file()):
        if f.suffix not in ('.py', '.toml', '.md', '.txt'):
            wrong.append(f'studies/{f.name} does not belong there')
        else:
            wrong += [f'studies/{f.name} holds something private: a {what}, {found!r}'
                      for what, found in _loose.private(SH._text(f), places=False)]
    return wrong


BEGIN, END = '<!-- the table: python scripts/studies.py --write -->', '<!-- the end of the table -->'


def _table(page):
    """The page of the studies with its table worked out from the cards: those first that were made of the most animals."""
    rows = ['', '| Study | What it answers | It takes | Made of |', '| --- | --- | --- | --- |']
    for s in sorted(every(), key=lambda s: (-s.entry.carries, s.name)):
        kept = [str(r.get('subject')) for r in s.entry.rows if r.get('result') in ('carried', 'changed')]
        state = s.state if s.state.startswith('carries') else 'tied to its animal'
        cells = SH.claim(s.card['answers'], s.author), ', '.join(s.needs), f"{state}{': ' * bool(kept)}{', '.join(kept)}"
        rows.append(f'| [{s.name}]({s.name}/{PAGE}) | ' + ' | '.join(c.replace('|', '/') for c in cells) + ' |')
    if page.count(BEGIN) != 1 or page.count(END) != 1 or page.index(BEGIN) > page.index(END):
        raise Refused(f'studies/{PAGE} lacks the two lines that its table stands between: {BEGIN} and {END}')
    return page[:page.index(BEGIN) + len(BEGIN)] + '\n'.join([*rows, '', '']) + page[page.index(END):]


def write():
    """Writes the table of `studies/README.md` anew, out of the cards. Then `python scripts/shelf.py --write` for the search."""
    file = _root() / PAGE
    SH._save(file, _table(SH._text(file)))
    return f'the table of studies/{PAGE} is written. The search: python scripts/shelf.py --write'


def _wrong(d, known, here):
    """What keeps one folder from being a study."""
    yield from (f'it lacks {f}' for f in (CARD, PROGRAM, PAGE, PREVIEW) if not (d / f).is_file())
    if not (d / CARD).is_file():
        return
    try:
        s = Study(d)
    except (Refused, OSError, ValueError) as why:
        yield str(why)
        return
    c, origin = s.card, s.card.get('from', {})
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', d.name):
        yield 'the folder is not in kebab-case'
    yield from (f'its card lacks {k}: {SH.KEYS[k]}' for k in ('answers', 'also', 'shows', 'leaves_as', 'licence', 'rights', 'unsure')
                if not c.get(k))
    if c.get('kind') != 'study':
        yield 'its card does not say kind = "study"'
    if set(re.split(r'\s+(?:OR|AND)\s+|[()]', str(c.get('licence', '')))) - {''} - SH.LICENCES:
        yield f"its licence is {c['licence']!r}: one of {', '.join(sorted(SH.LICENCES))}, or two of them with OR"
    yield from (f'its card lacks from.{k}' for k in ('author', 'first') if not origin.get(k))
    yield from (f"needs: {w!r} is none of {', '.join(known)}" for w in s.needs + s.helps if w not in known)
    if not s.needs:
        yield 'needs.files is empty: what does it take from a photograph?'
    held = [r.get('memory') for r in s.entry.rows if isinstance(r.get('memory'), (int, float))]
    if not s.memory or not held or abs(max(held) - s.memory) > .005:
        yield ('cost.memory is not the most that its runs held: it is measured and never typed. Open it once, and then '
               f'python scripts/studies.py --ran {d.name if here else d} FOLDER "the subject"')
    elif s.memory > MOST:
        yield f'it takes {s.memory:g} GB, and {MOST:g} are the most: read in strips, or at a smaller size'
    kept = [r.get('subject') for r in s.entry.rows if r.get('result') in ('carried', 'changed')]
    if origin.get('first') not in kept:
        yield 'no row [[ran]] says that it was carried on its first animal'
    yield from (f"the row of {r.get('subject')} ends as {r.get('result', 'tried')!r} and says no why" for r in s.entry.rows
                if r.get('result', 'tried') not in ('carried', 'changed') and not r.get('why'))
    for f in sorted(p for p in d.rglob('*') if p.is_file() and '__pycache__' not in p.relative_to(d).parts):
        name = f.relative_to(d).as_posix()
        if name == PREVIEW:
            yield from _preview(f)
        elif f.suffix not in SOURCE:
            yield f'{name} does not belong there: a study holds its card, its program, its page and one preview'
        elif f.stat().st_size > ONE:
            yield f'{name} has {f.stat().st_size:,} bytes, and {ONE:,} are the most'
        else:
            yield from _source(name, SH._text(f), s)
    if here and not s.ours:
        yield (f'this text of it is not in studies/{OWN}, so it waits for a word of each person. Who wrote it for this house: '
               f'python scripts/studies.py --own {d.name}')


def _source(name, text, s):
    for what, found in _loose.private(text, places=name == CARD):
        yield f'{name} holds something private, or a place on one animal: a {what}, {found!r}'
    if name == PAGE:
        rows = text.splitlines()
        long = [k for k, row in enumerate(rows, 1) if len(row) > 104 and '](' not in row]
        if long or len(rows) > 60:
            yield f'{name} has lines of more than 104 signs ({long[:5]})' if long else f'{name} has {len(rows)} lines, and 60 are the most'
    if not name.endswith('.py'):
        return
    try:
        tree = ast.parse(text)
    except SyntaxError as why:
        yield f'{name} is no Python: {why}'
        return
    faster = {m for m in _imports(tree, loose=True) - _imports(tree, loose=False) if not _known(m, s)}
    needed = {m for m in _imports(tree, loose=False) if not _known(m, s)}
    if needed:
        yield (f"{name} cannot run without {', '.join(sorted(needed))}: a study needs {', '.join(sorted(LIBRARIES))} at the most. "
               'What makes it faster is imported under try, and it runs without it')
    if faster and not s.faster:
        yield f"{name} is faster with {', '.join(sorted(faster))}, and its card does not say so: cost.faster"
    if name != PROGRAM:
        return
    if not ast.get_docstring(tree):
        yield f'{PROGRAM} does not say at its head what it does'
    if 'kit.given' not in {ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)}:      # a program of its own kind
        said = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
        yield from (f'{PROGRAM} takes no --{w}, and its card names it' for w in [*s.needs, *s.helps, 'out'] if '--' + w not in said)


LIBRARIES = {'numpy', 'scipy', 'cv2', 'PIL', 'tifffile', 'psutil'}


def _known(module, s):
    return (module in LIBRARIES or module in sys.stdlib_module_names or module == 'bench' or (s.folder / f'{module}.py').is_file()
            or (_root() / f'{module}.py').is_file())


def _imports(tree, loose):
    """The modules that a program imports. With `loose`, also those under a `try` that goes on without them."""
    out = set()

    def walk(node):
        for n in ast.iter_child_nodes(node):
            if isinstance(n, ast.Import):
                out.update(a.name.split('.')[0] for a in n.names)
            elif isinstance(n, ast.ImportFrom) and not n.level:
                out.add((n.module or '').split('.')[0])
            elif isinstance(n, ast.Try) and not loose and any(
                    h.type is None or {'ImportError', 'ModuleNotFoundError', 'Exception'} & set(re.findall(r'\w+', ast.unparse(h.type)))
                    for h in n.handlers) and not any(isinstance(x, ast.Raise) for h in n.handlers for x in ast.walk(h)):
                for x in (*n.handlers, *n.orelse, *n.finalbody):
                    walk(x)
                continue
            walk(n)
    walk(tree)
    return out


def _preview(file):
    from PIL import Image
    if file.stat().st_size > ONE:
        yield f'{PREVIEW} has {file.stat().st_size:,} bytes, and {ONE:,} are the most'
    try:
        with Image.open(file) as im:
            if im.format != 'JPEG' or max(im.size) > SIDE:
                yield f'{PREVIEW} is a {im.format} of {im.size[0]} by {im.size[1]}: a JPEG of {SIDE} pixels at the longer side is the most'
            told = sorted(k for k in im.info if k in ('exif', 'comment', 'xmp', 'photoshop', 'icc_profile'))
            if told:
                yield f"{PREVIEW} says more than its picture: {', '.join(told)}. Save it without"
    except OSError as why:
        yield f'{PREVIEW} cannot be read: {why}'


__all__ = ['studies']
