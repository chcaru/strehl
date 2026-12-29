"""The recipe that goes with a stack: `keep_recipe` lays it into the stack, `run_recipe` makes the picture of it again.

A kept result lies in `recipe/<name>/` of its stack, with all that it is made from but the shots, which lie beside it, and the Strehl,
which lies once for each version in the folder that BENCH_KEPT names, as <its SHA-256>/strehl.exe. `withstack_make.py` is laid into
the folder as `make.py`, and that copy makes the picture, here too: what this source becomes later moves no kept picture. Here is what
only this PC can do: the turn, the trust, the writing.

`withstack_lay.py` is the ONE file that changes anything in a stack, and the door to it. It runs in a process of its own. What is written
elsewhere, in BENCH_HOME, in BENCH_KEPT or in the folder that a person names, goes through one class, `Own` of `withstack_make.py`: this file has no
call that writes, copies, names or deletes, and a test reads it for that.
"""
import contextlib
import hashlib
import itertools
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import zipfile
import zlib

from . import closed, loosen, render, withstack_lay as lay, withstack_look as look, withstack_make as make
from .help import ROOT, call
from .photograph import read

NAME, KEBAB = lay.NAME, lay.KEBAB
LIES = ('Once for each version, outside the stack: in the folder that BENCH_KEPT named on the PC where this was kept, under its SHA-256. '
        'Without it nothing here is made again; no other Strehl is taken for it.')
PACKAGES = ('Outside the stack too, once for each version: in the folder python of the same place, as the files that pip fetches. The number behind '
            '"files" is the fingerprint of what is in such a file. To have them again: python -m pip install --no-index --find-links THAT-FOLDER NAME==VERSION')
# Names of a stack's folder that tell nothing: those of made_stack.
TELLS_NOTHING = ('stack', 'single', 'crossed')
TEXTS = ('.py', '.toml', '.json', '.txt', '.csv', '.md')
# What of the bench had a hand in a recipe: it made the merges, laid the folder down, and gives each step its turn.
HANDS = ('withstack.py', 'withstack_make.py', 'withstack_lay.py', 'withstack_look.py', 'render.py', 'whole.py', 'pace.py', 'closed.py')
AGAIN = ('make.py of this folder is the bench\'s part that makes the picture, whole, and needs no other. The rest gave turns and wrote the '
         'folder: each file is `git cat-file blob <its name here>` of Strehl\'s source, or lies in the commit.')


class Refused(render.Refused):
    """A plain reason, and what to do."""


class Kept:
    """A recipe that was laid down. `where`: its place in the stack; `size`: its bytes. It says neither the stack's name nor its folder, for
    what is printed is copied into records."""
    _called = 'kept recipe'

    def __init__(self, name, size):
        self.where, self.size = f'{NAME}/{name}', size

    def __repr__(self):
        return f'{self.where} lies in the stack, {self.size / 1e6:.1f} MB'


class Again:
    """What a recipe gave. `same`: whether every pixel is the kept one's; `said`: how alike, merge by merge and picture by picture;
    `changed`: what was another than when it was kept; `other`: which Python, package or file of the bench is another here, which moves
    no pixel where `same` is true; `files`: the pictures, in the folder that you named, with their record made.json."""
    _called = 'picture made again'

    def __init__(self, what, files):
        self.same, self.said, self.changed, self.files = what['same'], what['said'], what['changed'], files
        self.other = what['other_versions'] + what['other_bench']

    def __repr__(self):
        head = ('THE KEPT PICTURE' if not self.changed else 'the kept picture, by a changed recipe') if self.same else 'ANOTHER PICTURE, NOT THE KEPT ONE'
        return '\n  '.join([head, *self.said, *(f'changed: {c}' for c in self.changed), *(f'other here: {o}' for o in self.other)])


# ---- nothing says where the stack lies, or whose it is ----

def _names_of(stack):
    """Names that no file of a recipe may hold: of the stack's folder, and of the one above it where that is more than a word."""
    real = pathlib.Path(make.truly(stack))
    above = [real.parent.name] if len(real.parent.name) > 5 and re.search(r'\d|[^\w]', real.parent.name) else []
    return [n for n in (real.name, *above) if len(n) > 1 and n.casefold() not in TELLS_NOTHING]


def _holds(text, name):
    return re.search(rf'(?<![^\W_]){re.escape(name)}(?![^\W_])', text, re.I)


def _refuse_names(stage, stack):
    """No file may say where the stack lies: a copy of the folder may be handed on. A name of one plain word, as `beetle`, is looked for
    where a person wrote: in the programs, the data and the words of the recipe. The bench's own text may hold any word."""
    for file in sorted(stage.iterdir()):
        short, raw = file.name, file.read_bytes()
        text = raw.decode('utf-8', 'replace') if file.suffix.lower() in TEXTS else ''
        for n in _names_of(stack):
            plain = re.fullmatch(r'[^\W\d_]+', n)
            if plain and short in ('make.py', 'seal.json'):
                continue
            if _holds(text, n) or len(n) > 5 and any(n.lower().encode(code) in raw.lower() for code in ('utf-8', 'utf-16-le')):
                raise Refused(f'{short} holds the name of the capture\'s folder. Take it out of the file and call again'
                              + ('. The folder is called by one plain word: another word in the text does as well' if plain else ''))
        if text:
            shots = short == 'shots.json' or short.startswith('placement-')      # these must name the shots
            text = re.sub(r'\b[0-9a-f]{16}\b', '', text)     # a placement's numbers read as a day and an hour
            for at, line in enumerate(text.splitlines(), 1):
                if found := [what for what, _ in loosen.private(line, places=False) if not (shots and what == 'shot')]:
                    raise Refused(f'{short} holds what stays at home, in line {at}: a {found[0]}. Take it out and call again')


def _quiet(words, *stacks):
    """Words without the folder of a stack: what a call refuses is copied into records, and those are public."""
    for stack in stacks:
        given, real = str(stack), make.truly(stack)
        for way in sorted({given, real, os.path.abspath(given)}, key=len, reverse=True):
            for form in {way, way.replace('\\', '\\\\'), way.replace('\\', '/')} if len(way) > 3 else ():
                words = re.sub(re.escape(form), 'the stack', words, flags=re.I)
        for name in _names_of(stack):
            words = re.sub(rf'(?<![^\W_]){re.escape(name)}(?![^\W_])', 'the stack', words, flags=re.I)
    return words


@contextlib.contextmanager
def _plain(*stacks):
    """Whatever goes wrong inside is refused in words that do not say where the stack lies."""
    try:
        yield
    except (Refused, make.Refused, look.Refused, render.Refused, closed.Closed) as why:
        said = str(why)
    except Exception as why:                            # noqa: BLE001 - an error of Windows holds a path as a rule
        said = f'{type(why).__name__}: {why}'
    else:
        return
    raise Refused(_quiet(said, *stacks)) from None


# ---- the kept Strehl, the bench, and the recipes that this PC knows ----

def _kept():
    where = os.environ.get('BENCH_KEPT')
    if not where or not pathlib.Path(where).is_dir():
        raise Refused('BENCH_KEPT names no folder. It holds the kept Strehls, one for each version, about 40 MB each, and the list of '
                      'the recipes that this PC knows. Name one that is never cleared')
    return make.apart(closed.folder(where), 'BENCH_KEPT')


def _shelf():
    """BENCH_KEPT as a place to write new files into."""
    return make.Own(_kept(), judge=lambda at: make.apart(at, 'BENCH_KEPT'), new=False)


def _keep_strehls(wanted, given):
    """Have each Strehl of `wanted`, {merge: SHA-256}, in BENCH_KEPT: it lies there, or one of the programs `given` is it."""
    here = {make.sha(p): p for p in map(pathlib.Path, given) if p.is_file()}
    for name, digest in wanted.items():
        if not any((_kept() / digest).glob('strehl*')):
            if digest not in here:
                raise Refused(f'the Strehl that made the merge {name} is not there, so this can never be made again: {digest}. Nothing was kept. '
                              'Find that program, today, and name it: program=')
            shelf, part = _shelf(), f'.part-{make.new_name()}'
            shelf.copy(here[digest], part)                  # under another name until it is whole
            if (_kept() / digest).is_dir():
                shelf.laid[digest] = 'd'
            shelf.take(shelf, part, f'{digest}/strehl{here[digest].suffix}')
        make.strehl_of({'name': name, 'strehl': digest}, _kept())       # by its bytes


def _lay(*words):
    """Start the one program that writes into a stack. Its last line, where it ended well."""
    command = [str(w) for w in (sys.executable, '-I', '-S', '-B', '-X', 'utf8', lay.__file__, *words)]
    with make.let(command):
        ran = subprocess.run(command, env=render.clean(), stdin=subprocess.DEVNULL, capture_output=True, encoding='utf-8', errors='replace')
    if ran.returncode:
        raise Refused((ran.stderr.strip().splitlines() or ['it ended without a word'])[-1].removeprefix('REFUSED: '))
    return ran.stdout.strip()


def _ended_by_force(stack, mend=False):
    """What layings left in this stack that were ended by force: taken away if `mend`, else told, in sentences."""
    real, root = lay.place(stack)
    parts = [p.name for p in lay.left_by_force(root)]
    if mend and (parts or root.is_dir() and not any(root.iterdir())):
        with render.whole('what an ended laying left is taken away', stack):       # so that no laying runs meanwhile
            print(_lay(real))
    return [] if mend or not parts else [f'{look.told(parts)} in {NAME}/ was left by a laying that was ended by force. keep_recipe(stack) takes it away']


def _known(seal=None, name='', why=''):
    """The recipes that this PC kept or was told to trust, by the fingerprint of their seal; with `seal`, one more. One file for each, made new."""
    known = {p.stem for p in (_kept() / 'known').glob('*.json')}
    if seal and seal not in known:
        shelf = _shelf()
        if (_kept() / 'known').is_dir():
            shelf.laid['known'] = 'd'
        shelf.write(f'known/{seal}.json', json.dumps({'name': name, 'why': why, 'day': time.strftime('%Y-%m-%d')}, ensure_ascii=False))
    return known


def _commit():
    """The commit of this checkout, read where git keeps it; no program is started."""
    with contextlib.suppress(OSError, IndexError):
        at = ROOT / '.git'
        at = at if at.is_dir() else pathlib.Path(at.read_text('utf-8').split('gitdir:')[1].strip())
        head = (at / 'HEAD').read_text('utf-8').strip()
        if not head.startswith('ref: '):
            return head
        common = at / (at / 'commondir').read_text('utf-8').strip() if (at / 'commondir').is_file() else at
        if (common / head[5:]).is_file():
            return (common / head[5:]).read_text('utf-8').strip()
        return next(row.split()[0] for row in (common / 'packed-refs').read_text('utf-8').splitlines() if row.endswith(' ' + head[5:]))
    return 'not known'


def _bench():
    """Which bench this is: its commit, and each file that has a hand in a recipe by the name that git gives its content."""
    def blob(name):
        text = pathlib.Path(__file__).with_name(name).read_bytes().replace(b'\r\n', b'\n')
        return hashlib.sha1(b'blob %d\0' % len(text) + text).hexdigest()
    return {'commit': _commit(), 'files': {n: blob(n) for n in HANDS}, 'how_to_have_it_again': AGAIN}


def _other_bench(r):
    """What of the bench is another than when the recipe was kept, in words. It refuses nothing: make.py in the folder does the work."""
    was, now = r.get('bench', {}), _bench()
    off = [n for n, v in was.get('files', {}).items() if now['files'].get(n) != v]
    return [f'the bench that keeps turns and trust: {", ".join(off)} changed since commit {was["commit"][:9]} (here {now["commit"][:9]}). '
            'The picture is made by the folder\'s own make.py'] if off else []


# ---- the text of a recipe ----

def _toml(v):
    if isinstance(v, bool):
        return str(v).lower()
    if isinstance(v, (list, tuple)):
        return '[' + ', '.join(map(_toml, v)) + ']'
    if isinstance(v, dict):
        return '{ ' + ', '.join(f'{json.dumps(k)} = {_toml(x)}' for k, x in v.items()) + ' }'
    return json.dumps(v, ensure_ascii=False).replace('\x7f', '\\u007f') if isinstance(v, str) else repr(v)


def _text(r):
    out = ['# All that one kept picture was made from. make.py beside this file makes it again. A copy may be changed; the kept one',
           '# stays: seal.json holds a fingerprint of each part here, and what differs is told by its name.', '']
    out += [f'{k} = {_toml(v)}' for k, v in r.items() if k not in ('merge', 'row', 'picture')]
    for kind in ('merge', 'row', 'picture'):
        for q in r[kind]:
            out += ['', f'[[{kind}]]', *(f'{k} = {_toml(v)}' for k, v in q.items() if k not in ('switches', 'how_to_work'))]
            for k in ('switches', 'how_to_work'):
                if k in q:
                    out += [f'[{kind}.{k}]', *(f'{n} = {_toml(v)}' for n, v in q[k].items())]
    return '\n'.join(out) + '\n'


def _ran(name, seen):
    """What `render.fold` wrote down of a merge by hand: (its folder, run.json)."""
    folder = pathlib.Path(seen['folder'] if isinstance(seen, dict) else seen)
    ran = read(folder / 'run.json')
    if ran is None or not ran.get('master'):
        raise Refused(f'the merge {name}: {folder} is no render of render.fold that ended well')
    if 'by_hand' not in ran['key']:
        raise Refused(f'the merge {name} was made by a recipe of the engine. That form still takes what it does not know in silence, and '
                      'this one waits until it does not. Make the merge with switches=')
    return folder, ran


def _merge(stage, stack, name, folder, ran):
    """A merge as a part of the recipe. Every switch is written out: a constant of the bench may change, and this picture may not."""
    key = ran['key']
    if key['stack'] != render.identity(stack):
        raise Refused(f'the merge {name} was made of other shots than these')
    if make.sha(folder / 'master.tiff') != ran['master']:
        raise Refused(f'the merge {name}: its master is not what was written')
    how, switches, arguments = key['settled']
    closed.switches(switches)
    make.judged({'name': name, 'arguments': arguments, 'switches': switches, 'how_to_work': how})
    source = folder / 'warpmap.txt'
    if key['map']:
        source = pathlib.Path(render.find(stack)[2] or 'none')
        if not source.is_file() or make.sha(source) != key['map']:
            raise Refused(f'the merge {name}: the placement that it was made with is no longer the one that stacks.json names')
    if not source.is_file():
        raise Refused(f'the merge {name}: no placement was kept beside it, and one that is reckoned again may be another')
    text = re.sub(r'(?m)^stack-name .*$', 'stack-name taken-out', source.read_text('utf-8'))       # the engine knows a stack by its digest
    stage.write(f'placement-{name}.txt', text)
    import numpy as np
    a = make.pixels(folder / 'master.tiff')
    with stage.open(f'proof-{name}.npy') as f:
        np.save(f, a[make.STEP // 2::make.STEP, make.STEP // 2::make.STEP])
    marked = [f'{n}={v}: {", ".join(m)}' for n, v, m, _ in render.marks({k: v for k, v in switches.items() if render.DESKTOP.get(k) != v})]
    return {'name': name, 'strehl': key['program'], 'arguments': arguments, 'placement': f'placement-{name}.txt',
            'pixels': make.fingerprint(a), 'marks': marked, 'switches': switches, 'how_to_work': how}


def _rows(stage, rows, programs, data, merges, chosen):
    """The rows with their programs and data, each of which must say what it is made from. (the rows, the files there are, packages)."""
    programs = {p.name: p for p in sorted(pathlib.Path(programs).glob('*.py'))} if programs else {}
    for n, source in (*programs.items(), *((f'data/{k}', pathlib.Path(v)) for k, v in (data or {}).items())):
        if not make.plain(n.removeprefix('data/')) or n == 'make.py':
            raise Refused(f'{n} leads out of its folder, or is the name of another file there. The files of a recipe lie side by side: give it a plain name')
        if n.lower().endswith(closed.SHOTS):
            raise Refused(f'{n} is called as a shot is. A folder that holds one is taken for a stack by the desktop')
        if make.sha(source) in chosen:
            raise Refused(f'{n} is the chosen picture itself: a recipe that copies it proves nothing')
        stage.copy(source, n.replace('/', '-', 1))
    there, out = {f'{m}.tiff' for m in merges} | {f'data/{n}' for n in data or {}}, []
    for q in rows:
        lacks = {'name', 'program', 'reads', 'gives'} - set(q)
        more = set(q) - {'name', 'program', 'arguments', 'reads', 'gives', 'why', 'mark'}
        if lacks or more:
            raise Refused(f'the row {q.get("name", q)}: ' + ' and '.join([f'it lacks {", ".join(sorted(lacks))}'] * bool(lacks)
                                                                          + [f'nobody knows {", ".join(sorted(more))}'] * bool(more)))
        if not re.fullmatch(KEBAB, q['name']) or q['name'] in [o['name'] for o in out]:
            raise Refused(f'{q["name"]!r}: each row has a name of its own, of small letters, figures and hyphens')
        make.within(stage.top, q['program'])
        if q['program'] not in programs:
            raise Refused(f'the row {q["name"]}: {q["program"]} is not in the folder of programs')
        for n in (*q['reads'], *q['gives']):
            make.within(stage.top / 'work', n)
        if gone := [n for n in q['reads'] if n not in there]:
            raise Refused(f'the row {q["name"]} reads {", ".join(gone)}, which no merge, no datum and no row before it gives')
        if over := [n for n in q['gives'] if n in there]:
            raise Refused(f'the row {q["name"]} writes over {", ".join(over)}: give it a name of its own')
        there |= set(q['gives'])
        out.append({k: q[k] for k in ('name', 'why', 'mark', 'program', 'arguments', 'reads', 'gives') if k in q})
    named = set().union(*(make.imports(p.read_text('utf-8')) for p in make.programs_of(stage.top)))
    if 'bench' in named:
        raise Refused('a program imports the bench, which changes every day. It must carry what it needs')
    if unheard := named & {*make.UNHEARD}:
        raise Refused(f'a program imports {sorted(unheard)[0]}, by which it opens files unheard. A row says what it reads and gives')
    return out, there, named


def _packages(named):
    """{a package as it is installed: its version and fingerprint} of what the programs import, what make.py needs, and what those bring."""
    import importlib.metadata
    of, wants, all_ = importlib.metadata.packages_distributions(), named | {'numpy', 'tifffile'}, set()
    left = {d for n in wants for d in of.get(n, [])[:1]}
    while left:
        all_.add(one := left.pop())
        for line in importlib.metadata.requires(one) or ():
            name = re.match(r'[\w.-]+', line)[0]
            if 'extra ==' not in line and name not in all_:
                with contextlib.suppress(importlib.metadata.PackageNotFoundError):         # for another system or an older Python
                    importlib.metadata.version(name)
                    left.add(name)
    return make.versions(sorted(all_))


def _not_kept(python):
    """What of a recipe's Python does not lie in BENCH_KEPT, in sentences: the packages, each as the file that pip fetches and by what is in
    it, and Python itself by the name of its installer. A file that cannot be read whole does not count, and is named."""
    lie, broken, said = set(), [], []
    for file in sorted(_kept().glob('python/*.whl')):
        try:
            with zipfile.ZipFile(file) as z:
                of = make.files_of(z.read(next(n for n in z.namelist() if n.endswith('.dist-info/RECORD'))).decode())
                if any(v.endswith(of) for v in python.values()) and z.testzip():
                    raise ValueError('a part of it is not what it was')
            lie.add(of)
        except (OSError, ValueError, StopIteration, zipfile.BadZipFile, zlib.error, EOFError):
            broken.append(file.name)
    if broken:
        said.append(f'cannot be read in BENCH_KEPT, and does not count: {", ".join(broken)}. Fetch it again')
    if lack := [f'{n} {v.split(",")[0]}' for n, v in python.items() if n not in ('python', 'system') and v.rpartition(' ')[2] not in lie]:
        said.append(f'not in BENCH_KEPT: {", ".join(lack)}. On the day that pip has them no more, this picture cannot be made again. Fetch them today, into '
                    'its folder python: python -m pip download --no-deps --only-binary :all: -d THAT-FOLDER ' + ' '.join(n.replace(' ', '==') for n in lack))
    if not [p for p in _kept().glob('python/*') if re.match(rf'python-{re.escape(python["python"])}\b(?!\.\d)', p.name, re.I) and p.stat().st_size]:
        said.append(f'not in BENCH_KEPT: Python {python["python"]} itself, for {python["system"]}. Its installer is on python.org; lay it into the folder python')
    return said


def _gone(r):
    """What a recipe needs and the store lacks: its Strehls first, for no other is ever taken."""
    try:
        kept, said = _kept(), []
    except Refused as why:
        return [f'this cannot be made here: {why}']
    for m in r['merge']:
        try:
            make.strehl_of(m, kept)
        except make.Refused as why:
            said.append(str(why))
    return said + (_not_kept(r['python']) if r.get('python') else [])


# ---- making it, each step in its turn ----

def _made(folder, stack, out, moved, because, program=None, prove=False):
    """Have a copy of a recipe's folder make its picture, so that nothing changes under it while it waits. `out`: where it goes, or None.
    `prove`: the rows run a second time, on merges turned about; a picture that comes out the same was not made from the shots.
    Then the stack is looked at: a step that wrote into it is refused, whatever it was."""
    r, before = make.recipe(folder), look.snapshot(pathlib.Path(stack), False)
    for m in r['merge']:                                # each time, also of a recipe that was sealed as it stands: somebody else may have
        closed.switches(make.judged(m)['switches'] | m.get('how_to_work', {}))
    kept, home = None if program else _kept(), render.home()
    programs = {m['name']: make.strehl_of(m, kept, program) for m in r['merge']}       # before anybody waits for a turn
    with make.own(home / make.new_name()) as top:
        copy, room, give, env, count = top.sub('copy'), top.sub('room'), top.sub('give'), render.clean(), itertools.count()
        for p in sorted(folder.iterdir()):
            if not p.is_file():
                raise Refused(f'the recipe holds {p.name}, which is no file. The files of a recipe lie side by side in one folder')
            copy.copy(p, p.name)
        if make.parts(copy.top) != make.parts(folder):
            raise Refused('the recipe changed while it was read')

        def step(only, *words, room=room, gives=(), into=room, may_fail=False):
            for n in gives:                             # into the list of what will be taken away, before another program writes it
                into.new(n)
            log = top.new(f'step-{next(count)}.log')
            command = [sys.executable, '-E', '-B', copy.top / 'make.py', '--only', only, '--shots', stack, '--room', room.top, '--give', into.top,
                       '--work', home / make.new_name(), *words]
            with make.let(command):
                seen = render.watched(command, env, log, top.top)
            if may_fail and seen['exit'] != 0 and not seen['stopped']:
                return False
            if seen['exit'] != 0 or seen['stopped']:
                last = log.read_text('utf-8', 'replace').strip().splitlines()[-1:]
                raise Refused(seen['stopped'] or ' '.join(last).removeprefix('REFUSED: '))
            for line in log.read_text('utf-8', 'replace').splitlines():
                if line.startswith(make.CACHE):
                    print(_quiet(line, stack), flush=True)
            return True
        for m in r['merge']:
            with render.whole(f'the merge {m["name"]} of a recipe', stack, m['switches']):
                step(f'merge:{m["name"]}', '--strehl', programs[m['name']], gives=[f'{m["name"]}.tiff'])
        for q in r.get('row', []):
            step(f'row:{q["name"]}', gives=q['gives'])
        step('end', into=give, gives=['end.json', *(pathlib.Path(p['file']).name for p in r['picture'])])
        same, said = read(give.at('end.json'))
        if prove and r.get('row') and same:
            turned = top.sub('turned')
            step('turn', into=turned, gives=[f'{m["name"]}.tiff' for m in r['merge']])
            # A row that does not run on them has looked at them, which is all that is asked.
            if all(step(f'row:{q["name"]}', room=turned, into=turned, gives=q['gives'], may_fail=True) for q in r['row']):
                step('unmoved', '--of', room.top, room=turned, into=give, gives=['unmoved.json'])
                if copied := read(give.at('unmoved.json')):
                    raise Refused(f'the rows do not make {copied[0]} from the shots: it comes out the same when every merge is turned about, as in a '
                                  'mirror. A copy of a picture is no recipe for it')
        # The folder's own time alone is no harm: Windows sets it anew up to a second after somebody took a file out, and a row that sets a
        # time is stopped by its own check. A file or a folder that came, went or changed shows by itself.
        if moved_there := [n for n in look.differs(before, look.snapshot(pathlib.Path(stack), False)) if n != '.']:
            raise Refused(f'THE STACK WAS CHANGED while this was made: {look.told(moved_there)}. Look at it. A step of the recipe did that, or '
                          'somebody else at the same time. Nothing was given')
        if out is not None and not same and not because:
            raise Refused(make.ANOTHER.format('. '.join(said + make.others(r) + _other_bench(r))))
        what = make.record(copy.top, give, same, said, because, moved, {n: make.sha(p) for n, p in programs.items()}, other_bench=_other_bench(r))
        if out is not None:
            make.given(give, out, r)
        return Again(what, [out / pathlib.Path(p['file']).name for p in r['picture']] if out else [])


@call
def keep_recipe(stack, name=None, what='', *, merges=None, pictures=None, rows=(), programs=None, data=None, program=None):
    """Keeps all that a picture was made from in its stack, in one folder, once it is proven.

    When: This picture is the one. It must be possible to make it again long after this, from the shots, with nothing else in my head.
    Changes: nothing that is there. It never asks. It adds one new folder, `recipe/<name>`, in the stack, and the Strehl that merged it, once for
        each version, in the folder that BENCH_KEPT names, with a line in its list of known recipes. The first recipe of a stack brings a file
        that says what the folder is, `recipe/what-this-is.txt`. Nothing else in the stack changes, no time either, and nothing is written over,
        linked or deleted. Where a laying is ended by force, by the power or the task manager, what it had written stays in recipe/, in a folder
        `.part-` and twelve signs, and is no recipe. The next keep_recipe(stack), with that same stack, takes it away: one by one, only files that
        hold the very bytes that the laying wrote, by the list that lies in that folder. A file that was cut off in the writing, or changed since,
        stays and is named, and so does all of it where that list is spoilt. The stack's folder keeps its old time in all this, but for one
        instant: cut off within some 70 millionths of a second, in which recipe/ itself is made, it keeps the time of that moment. The desktop
        asks the stack that changed last whether it is being taken, and this one has its end: so it would show nothing being taken, and this stack
        first among the finished ones, until something newer comes or a capture that runs lays down its next shot. If anything else in the stack
        changes meanwhile, its new time stays, for it tells of that. A kept recipe that somebody renames to `.part-` and twelve signs counts as
        left behind, and is taken away. This call takes no real capture: only the three stacks that made_stack() draws, known by every byte of
        their shots. That guards against a mistake and not against intent: it cannot stop a script of yours that writes into a capture with open()
        or by other means, nor one that calls the laying with a changed list. That is forbidden, and nothing here holds you to it. While the call
        runs a net is stretched for mistakes: a step in this process, of the call or of a thread of yours, that would change the stack and that Python
        tells of before it is done, is stopped, by whatever way its path leads there. The net does not hear a package in C that writes by itself, as
        cv2 or pyarrow; nor another program, but it refuses to start one whose words name the stack; nor a file that was open before; nor anything
        once a line has switched it off. What keeps the stack is not the net but this: one small file alone changes anything in it, by eight calls.
    Group: Beside the calls
    Asked as: keep the recipe, save how it was made, recipe in the stack, reproducible, archive the result, pack up, keep with the shots,
        all that it was made from
    Arguments:
        stack (a folder of shots): the one that the picture was made of.
        name (a word): what the recipe is called, as `glossy-mix`. Without it the call only says whether the stack may be written.
            The answer reads every shot once.
        what (a sentence): what the picture is.
        merges ({name: a render}): what `bench.render.fold(stack, switches=...)` gave, or its folder. Its master is `<name>.tiff` for the rows.
        pictures ({file: the chosen picture}): which file of the rows, or `<name>.tiff` of a merge, is which chosen picture.
        rows (a list): the steps after the merges, in order. Each is {'name', 'program', 'arguments', 'reads', 'gives', 'why', 'mark'}:
            the files it reads and gives by their names, `data/x.npy` for a datum. `mark` says what is drawn and not photographed.
        programs (a folder): its .py files are copied. They run where the files lie, and import nothing of the bench.
        data ({name: a file}): what the rows read beside the merges: a mask, a mend, light that was kept.
        program (a file, or a list): the Strehl that made the merges, where BENCH_KEPT has it not yet. Without it BENCH_PROGRAM.
    Example:
        m = made_stack()
        keep_recipe(m.stack)                             # may it be written, and what lies there
    Gives: its place in the stack, .where, and its bytes, .size. Without a name, the names of the recipes that lie there.
    Costs: it makes the picture once from the shots and lays nothing down unless every pixel is the chosen one's: so each merge again, on
        the graphics card, in its turn. The rows run once more, on merges turned about, and a picture that stays the same is refused as a
        copy. While it lasts BENCH_HOME holds each merge twice, a copy of what one row reads, and twice what the rows give: some 4 to 5 GB
        for a real stack of two merges. At the end it is taken away again; after an end by force clear_home does that. And every shot is
        read three times more, before, at the door and after. The folder is a little larger than the chosen pictures and the data, and the
        call says how large before it writes; 12 GB stay free on the stack's disk, or it refuses. Needs BENCH_HOME and BENCH_KEPT.
    Cannot: prove that a picture was made from the shots. It refuses a plain copy, and no more: a row that looks at a merge and then gives
        an old picture all the same is kept, whether somebody meant it or left the old one among the data. Nor can it stop somebody who, while
        Strehl works, lays a second name of a foreign file at the place of its picture in the working folder: Strehl writes through that. Nor can
        it keep a merge that was made by a recipe of the engine, or a picture whose steps were done by hand and not by a program. It refuses a
        stack over a link, a capture without an end or with something still coming, and any while one beside it runs. It keeps no Python and no
        packages: recipe.toml says which, with a fingerprint of their files, and before it lays anything the call names those that do not lie in
        the folder python of BENCH_KEPT. The desktop's compressed photograph and its exported bundle do not carry the folder, and when the shots
        are deleted it stays behind alone.
    Near: run_recipe, clear_home, remake, made_stack
    """
    with _plain(stack), make.guard(stack):
        make.rooms()                                    # before anything of Python asks for a temporary file
        lay.place(stack)
        _ended_by_force(stack, mend=True)
        real, _ = lay.place(stack, name)
        before = {}
        look.finished(real, lay.door(real, lambda: before.update(look.snapshot(real)) or look.digests(before)))
        look.room(real, 0)
        if name is None:
            print(f'{NAME} may be written in this stack. It holds: {", ".join(_names(stack)) or "nothing yet"}')
            return _names(stack)
        if not merges or not pictures or not what.strip():
            raise Refused('a recipe has a sentence that says what it is, what=; its merges, merges={name: a render}; and the chosen '
                          'pictures, pictures={file: the chosen one}')
        if bad := [n for n in merges if not re.fullmatch(KEBAB, n)]:
            raise Refused(f'{bad[0]!r} is no name for a merge: small letters, figures and hyphens')
        ran = {n: _ran(n, seen) for n, seen in merges.items()}
        given = program or os.environ.get('BENCH_PROGRAM') or ()
        _keep_strehls({n: r['key']['program'] for n, (_, r) in ran.items()}, [given] if isinstance(given, (str, os.PathLike)) else given)
        with make.own(render.home() / make.new_name()) as top:
            stage = top.sub('stage')
            stage.copy(make.__file__, 'make.py')
            chosen = {make.sha(pathlib.Path(p)) for p in pictures.values()}
            parts = [_merge(stage, stack, n, *of) for n, of in ran.items()]
            steps, there, named = _rows(stage, rows, programs, data, merges, chosen)
            if len({pathlib.Path(f).name for f in pictures}) < len(pictures):
                raise Refused('pictures: two of them have one name')
            for file, source in pictures.items():
                if file not in there or file.startswith('data/'):
                    raise Refused(f'pictures: no merge and no row gives {file}. There are: {", ".join(sorted(there))}')
                stage.copy(source, f'chosen-{pathlib.Path(file).name}')
            stage.write('shots.json', '[\n' + ',\n'.join(map(json.dumps, make.shots_of(real, look.digests(before)))) + '\n]\n')
            stage.write('recipe.toml', _text({
                'format': make.FORMAT, 'name': name, 'what': what, 'where_the_strehl_lies': LIES,
                'where_the_packages_lie': PACKAGES, 'python': (python := _packages(named)),
                'bench': _bench(), 'merge': parts, 'row': steps,
                'picture': [{'file': f, 'chosen': f'chosen-{pathlib.Path(f).name}'} for f in pictures]}))
            if shot := [p.name for p in stage.top.iterdir() if p.name.lower().endswith(closed.SHOTS)]:
                raise Refused(f'{shot[0]} is called as a shot is. A folder that holds one is taken for a stack by the desktop')
            stage.write('seal.json', json.dumps(make.parts(stage.top), indent=1, ensure_ascii=False) + '\n')
            _refuse_names(stage.top, stack)
            size = look.size_of(stage.top)
            print(f'{NAME}/{name} will take {size / 1e6:.1f} MB of the stack\'s disk, {sum(p.stat().st_size for p in stage.top.glob("chosen-*")) / 1e6:.1f} MB of it the '
                  'chosen pictures. First it is made once from the shots, and its rows once more from turned merges', flush=True)
            look.room(real, size)
            print('\n'.join(_not_kept(python)) or 'every package, and Python, lies in BENCH_KEPT', flush=True)      # before anything is laid
            again = _made(stage.top, stack, None, [], None, prove=True)
            if not again.same:
                raise Refused('made again from the shots it is not the chosen picture, so nothing was laid down. ' + '. '.join(again.said))
            top.write('before.json', json.dumps(before, ensure_ascii=False))
            _known(make.sha(stage.at('seal.json')), name, 'kept on this PC')     # before it, so that nothing can go wrong after the laying
            with render.whole('a recipe is laid into its stack', stack):         # so that no other job of the bench reads the stack meanwhile
                if more := _lay(real, stage.top, name, top.at('before.json'), _kept()):
                    print(_quiet(more, stack))
            return Kept(name, size)


def _names(stack):
    root = pathlib.Path(stack) / NAME
    return sorted(p.parent.name for p in root.glob('*/recipe.toml') if p.parent.name[0] != '.') if root.is_dir() else []


@call
def run_recipe(stack, recipe=None, out=None, *, program=None, because=None):
    """Makes the picture of a stack's recipe again from its shots, and says which part changed.

    When: I have the shots and the recipe beside them. Give me that picture again, and tell me whether it is truly the same.
    Changes: nothing in the stack, and it looks whether that is so. It writes one new folder: the pictures and their record. For a recipe
        that this PC has never seen, a line in the list of BENCH_KEPT. It never asks.
    Group: Beside the calls
    Asked as: make it from the shots again, rebuild the picture, reproduce, run the recipe, is it still the same, what changed in the recipe,
        recipe of a stack
    Arguments:
        stack (a folder of shots): the one that the recipe lies in.
        recipe (a name, or a folder): one of the stack's; or a copy of its folder that you changed, to see what the change gives.
            Without it the call lists what the stack has.
        out (a folder that is not there yet): where the pictures go. Without it the call only looks: what is another than it was.
        program (a file): another Strehl than the kept one, for once. It counts as a change.
        because (a reason): goes on although something was changed, although this PC has never seen the recipe, or although it comes out as
            another picture. The record holds it.
    Example:
        m = made_stack()
        run_recipe(m.stack)                              # which recipes the stack has
    Gives: the names; or, with a recipe, all that is another than it was, as a list of sentences, and all that BENCH_KEPT lacks to make it
        again: its Strehl, a package, Python itself. An empty list: it can be made. Or, with `out`, what was made: .same, .said, .changed,
        .other, .files. It prints whether it is the kept picture. Another picture is refused, and nothing is given, unless you said
        because=.
    Costs: a look reads every shot once. The picture takes each merge anew on the graphics card, in its turn, by the kept Strehl of
        BENCH_KEPT; a newer one on this PC plays no part. Needs BENCH_HOME and BENCH_KEPT.
    Cannot: make it when the kept Strehl is gone or does not start, or when shots were deleted, packed or compacted: it says which, takes
        nothing in their place, and where shots were packed, unpacked or compacted no because= helps. Another driver of the graphics card
        may move a value; then .said tells how far. On Windows a row can write nowhere but in its own working folder, whatever it calls:
        that folder is a new one that the call makes in BENCH_HOME and marks while it is empty, by icacls. It holds copies, and no link to
        anything. That was tried on NTFS and on ReFS. Where the mark cannot be set, as is to be expected on FAT, which was not tried, or
        where icacls is not there, the row is not run, and the call says so. On another system only what Python tells of a program is
        heard; so it is everywhere with what a row reads. That is a check and no cage.
    Near: keep_recipe, clear_home, remake, made_stack
    """
    with _plain(stack), make.guard(stack):
        make.rooms()
        if recipe is None:
            print('\n'.join(f'{n}: {make.recipe(pathlib.Path(stack, NAME, n)).get("what", "")}' for n in _names(stack)) or 'this stack has no recipe')
            for n in _names(stack):
                print('\n'.join(f'{n}: {g}' for g in _gone(make.recipe(pathlib.Path(stack, NAME, n)))))
            return _names(stack)
        own = isinstance(recipe, str) and recipe in _names(stack)
        folder = pathlib.Path(stack, NAME, recipe) if own else pathlib.Path(recipe)
        if not (folder / 'recipe.toml').is_file():
            raise Refused(f'no recipe {str(recipe)!r} in this stack. It has: {", ".join(_names(stack)) or "none"}')
        r, force = make.recipe(folder), _ended_by_force(stack)
        moved = make.changed(folder) + make.shots_changed(folder, stack)
        if program:
            program = pathlib.Path(program)
            if not program.is_file():
                raise Refused(f'{program} is not there')
            moved += [f'the Strehl of the merge {m["name"]} is another' for m in r['merge'] if m['strehl'] != make.sha(program)]
        if out is None:
            gone = force + _gone(r)
            print('\n'.join((moved or ['nothing was changed: the recipe and the shots are as they were kept']) + gone + make.others(r) + _other_bench(r)))
            return moved + gone + make.others(r)
        out = pathlib.Path(out)
        make.outside(out)
        closed.refuse(out)
        if os.path.lexists(out):
            raise Refused(f'{out} is there already: name a new folder')
        seal, why = make.sha(folder / 'seal.json') if (folder / 'seal.json').is_file() else '', (because or '').strip()
        make.bound(moved)
        if moved and not why:
            raise Refused('it is not what was kept: ' + '; '.join(moved[:8]) + '. To see what it gives all the same: because=')
        if new := seal not in _known():
            if not why:
                raise Refused('this PC has never seen this recipe, and it runs programs of its own. Read them'
                              + (', and make.py with them, for it is not the one of this bench' if make.sha(folder / 'make.py') !=
                                 make.sha(pathlib.Path(make.__file__)) else '') + '; then say because=')
            if not moved:
                _known(seal, r['name'], why)
        again = _made(folder, stack, out, moved, why or None, program, prove=new)
        print(again)
        return again


@call
def clear_home():
    """Takes away what a recipe call that was ended by force left among the bench's files.

    When: The power went in the middle, or I ended it, and my disk has a few GB less than it should.
    Changes: nothing of a stack, a kept recipe or a picture. It never asks. It deletes files in BENCH_HOME and among the temporary files: only in
        folders called `strehl-recipe-` and twelve signs, only what the call that made such a folder wrote down there as its own, one by one and by
        its name, and never a file that is called as a shot is. What Strehl keeps in its cache there is written down when it ends. A file that
        somebody lays into that cache while Strehl works goes with it, if it has no ending, or one that Strehl uses there (.txt, .json, .bin and
        others): that cannot be told from Strehl's own. So a picture without an ending goes too. Each name that goes from the cache is said. All
        else stays, and is named. A file that you saved over one of its names goes with it.
    Group: Beside the calls
    Asked as: clean up after a recipe, leftovers of a recipe, strehl-recipe folders, a recipe crashed, take away what a recipe left
    Arguments: none.
    Example:
        clear_home()
    Gives: what stays, as a list of sentences; an empty list where nothing is left.
    Costs: a moment. What one call left can be 4 to 5 GB for a real stack of two merges. It refuses a BENCH_HOME or a TEMP that lies in a
        folder of shots, or holds one, and says what to do; only to a TEMP that is Windows' own folder for you does what lies there not matter.
        Without BENCH_HOME it looks among the temporary files alone.
    Cannot: take away what a row of a recipe wrote for itself and nobody named, nor the cache of a Strehl that was ended by force, some
        11 MB, nor a folder without its list. It names them: look at those yourself. It leaves a folder whose program runs still; on another
        system than Windows it cannot tell, so call it there when none runs.
    Near: keep_recipe, run_recipe
    """
    said = []
    with _plain():
        if not os.environ.get('BENCH_HOME'):
            print('BENCH_HOME is not set, so only the temporary files are looked at')
        for at in {make.temporary(), *([make.apart(render.home(), 'BENCH_HOME')] if os.environ.get('BENCH_HOME') else [])}:
            for folder in sorted(at.glob(f'{make.WORK}*')):
                try:
                    old = make.Own.again(folder)
                    if went := [n for n, kind in old.laid.items() if kind == 'f' and 'cache/' in n]:
                        print(make.cached(went))
                    left = old.clear()
                    said += [f'{left}: nobody wrote down who laid that there'] if left else []
                except make.Refused as why:
                    said.append(f'{folder.name}: {why}')
    print('\n'.join(said) or 'nothing is left')
    return said
