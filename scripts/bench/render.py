"""Whole-stack renders, each in its turn where BENCH_LOCKS names a lock folder. README-recipe.md beside this file is the manual.

    python scripts/bench/render.py fold <stack> --recipe FILE --program EXE
    python scripts/bench/render.py fold <stack> --program EXE [--set NAME=VALUE ...]     by hand, no recipe
    python scripts/bench/render.py run <name> <GB> -- <command ...>                     any other heavy job

    from bench.render import fold, held, run                                            the same from Python

BENCH_HOME names this lane's own folder. It holds `stacks.json`, never committed, for a placement map names its stack:
    {"stacks": {"<label>": {"path": "<capture folder>", "map": "<placement map>"}}, "closed": ["<not to be read now>"]}
"""
import contextlib
import functools
import hashlib
import json
import os
import pathlib
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import tomllib

import psutil

try:
    from . import given
    from . import closed, pace, whole as reads
    from .attend import Watch
except ImportError:                                 # run as a script, from this folder
    import given
    import closed
    import pace
    import whole as reads
    from attend import Watch

START_GB, STOP_GB, LIMIT_S = 27.0, 10.0, 15 * 60
TICKETS = 2             # of one lane in the queue, or as many as there are slots
BELOW_NORMAL = 0x4000
# What the desktop sets for a four-shot stack. A recipe names its own, under [engine.settings].
DESKTOP = {
    'STREHL_TEMPORAL_ENERGY': 'off', 'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback',
    'STREHL_TONE_GROUND': 'key', 'STREHL_GROUND_REGION': 'robust', 'STREHL_PIXEL_SHIFT': 'remosaic',
    'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused', 'STREHL_RESTORE_GLINTS': 'carry',
}
# How to work, not what to make.
MACHINE = {
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_DEPTH_MAP': 'on', 'STREHL_DECODE_THREADS': '4',
    'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2',
}
ARGUMENTS = ['--merge', 'pyramid', '--srgb']
# A recipe is a text that anybody may hand on: its arguments name no place to write. Which options of `strehl stack` take a
# path is read where the engine defines them. Of those, these are only read; any other is taken for one that writes.
READS = ('--recipe', '--region-recipe', '--reuse-ca-from')
REGISTER = pathlib.Path(__file__).resolve().parents[2] / 'crates/strehl-cli/src/switches.toml'
OPTIONS = REGISTER.with_name('lib.rs')
STACK = ['stack'], ['merge']                    # the engine takes both words for the same
BEGUN, ENDED = 'begun.json', 'ended.json'       # in the folder of a render until its record is written: see `fold`


class Refused(Exception):
    """A plain reason, and what to do."""


def home():
    if 'BENCH_HOME' not in os.environ:
        raise Refused('BENCH_HOME is not set. Name a folder of your own with room for masters (about 1 GB each).')
    return _open(closed.folder, os.environ['BENCH_HOME'])


def lane():
    return pace.tidy(os.environ.get('BENCH_LANE') or home().name)


def locks():
    """The folder of this PC's lock, or None: then nothing waits. See pace.py."""
    return _open(pace.locks)


def settings():
    path = home() / 'stacks.json'
    return json.loads(path.read_text('utf-8')) if path.exists() else {}


def note(line):
    line = time.strftime('%Y-%m-%d %H:%M:%S ') + line
    print(line, flush=True)
    with contextlib.suppress(OSError, MemoryError, Refused):    # it was said; no render is lost for a line of the ledger
        home().mkdir(parents=True, exist_ok=True)
        with open(_open(closed.safe, home() / 'ledger.txt'), 'a', encoding='utf-8') as f:
            f.write(line + '\n')


def _say():
    return note if os.environ.get('BENCH_HOME') else lambda line: print(line, flush=True)


def available():
    """GB of memory free to use. BENCH_MEMORY_TEST names a file with a lower figure, to rehearse a shortage."""
    real = psutil.virtual_memory().available / 2 ** 30
    test = os.environ.get('BENCH_MEMORY_TEST')
    try:
        return min(real, float(pathlib.Path(test).read_text())) if test else real
    except (OSError, ValueError):
        return real


def _in_words(why):
    """An error of the PC, as a person reads it."""
    return str(why) if isinstance(why, MemoryError) and str(why) else closed.none_for('go on here') if closed.no_room(why) else (
        '%s: %s' % (type(why).__name__, why))


@contextlib.contextmanager
def _no_traceback():
    """A PC without memory is a refusal, and no fault of a program; so is a place that is closed, whoever asked for it."""
    try:
        yield
    except closed.Closed as why:
        raise Refused(str(why)) from None
    except (OSError, MemoryError) as why:
        if not closed.no_room(why):
            raise
        raise Refused(_in_words(why)) from None


def sha(path):
    try:
        return closed.sha(path)
    except (OSError, MemoryError) as why:
        raise Refused(str(why) if isinstance(why, MemoryError) else '%s cannot be read now: %s' % (path, why)) from None


# ---- where nothing may be written ----

def _open(ask, *given):
    """A refusal of closed.py, as this file says it."""
    try:
        return ask(*given)
    except closed.Closed as why:
        raise Refused(str(why)) from None


def refuse_place(path):
    """Refuse a path inside a capture folder, the owner's library or the installed program's own folders: see closed.py."""
    return _open(closed.refuse, path)


@functools.lru_cache(1)
def options():
    """{an option of `strehl stack`, long or short: its type}, from the engine's source; {} where that is not there."""
    try:
        stack = re.search(r'^    Stack \{\n(.*?)^    \}', OPTIONS.read_text('utf-8'), re.M | re.S)
    except OSError:
        return {}
    out, at, text = {}, 0, re.sub(r'^\s*//.*\n', '', stack[1] if stack else '', flags=re.M)
    for field in re.finditer(r'^ {8}(\w+): (.+),$', text, re.M):
        about, at = text[at:field.start()], field.end()
        long = re.search(r'\blong(?: = "([\w-]+)")?(?=\s*[,)])', about)
        short = re.search(r"\bshort(?: = '(.)')?(?=\s*[,)])", about)
        names = ['--' + n for n in re.findall(r'\balias = "([\w-]+)"', about)]
        names += ['--' + (long[1] or field[1].replace('_', '-'))] if long else []
        names += ['-' + (short[1] or field[1][0])] if short else []
        out |= dict.fromkeys(names, field[2])
    return out


def refuse_arguments(words, recipe):
    """Refuse a recipe whose arguments name a place to write, or an option of which nobody here can tell whether it does."""
    for word in map(str, words):
        if word[:2] == '--':
            names = [word.split('=')[0]]
        elif re.match('-[A-Za-z]', word):           # -ox.tiff; and of several in one word, only the last takes a value
            names = []
            for letter in word[1:]:
                names.append('-' + letter)
                if options().get(names[-1]) != 'bool':
                    break
        else:
            continue
        for name in names:
            kind = options().get(name)
            if not OPTIONS.is_file():
                raise Refused('%s asks for %s. Which options of `strehl stack` write a file is read in %s, and this checkout lacks it: so '
                              'nobody can tell. Bring it in, git sparse-checkout add crates, and call again.' % (recipe, name, OPTIONS))
            if kind is None:
                raise Refused('%s asks for %s, and no such option of `strehl stack` stands in %s. So nobody can tell whether it writes a '
                              'file. Take it out of [engine] arguments, or run from a checkout that knows it.' % (recipe, name, OPTIONS))
            if re.search('Path|OsStr', kind) and name not in READS:
                raise Refused('%s names a place to write, %s. A recipe says what is made; where it goes, this driver says. '
                              'Take it out of [engine] arguments.' % (recipe, word))


def refuse_writes(command, env, cwd=None):
    """Refuse a job whose own words or switches have a program write among shots. Of `strehl stack` the engine's source says which option names
    a place to write; of one that it does not name nobody can tell, so its value counts for a place too. What another program does with its words
    nobody can tell. Not every option has one value: a `bool` has none, --photometric may go without, --gate has one or more. The engine takes no
    word that begins with a dash for a value, but for a negative number, and neither does this."""
    words, at = [str(c) for c in command], pathlib.Path(cwd or '.')
    rest, known, switches = words[:1:-1] if words[1:2] in STACK else [], options(), list((env or {}).items())

    def its_value():
        return rest.pop() if rest and not re.match('-.', rest[-1]) else ''
    while rest:
        word = rest.pop()
        if word[:2] == '--':
            name, given_, value = word.partition('=')
        elif re.match('-[A-Za-z]', word):           # -ox.tiff, -o x.tiff, -o=x.tiff; and of several in one word, only the last takes a value
            n = next((n for n in range(1, len(word)) if known.get('-' + word[n]) != 'bool'), len(word) - 1)
            name, value = '-' + word[n], word[n + 1:].removeprefix('=')
            given_ = value
        else:
            continue
        kind = known.get(name, '')
        if kind == 'bool' or name in READS:
            if name in READS and not given_:
                its_value()
            continue
        value = value if given_ else its_value()
        if re.match('STREHL_[A-Z0-9_]+=', value):   # --set NAME=VALUE
            switches.append(value.split('=', 1))
        elif value and (re.search('Path|OsStr', kind) or not kind and not (at / value).is_dir()):     # that is the stack
            refuse_place(at / value)
    for name, value in switches:
        name = name.upper() if os.name == 'nt' else name            # there `Temp` and `TEMP` are one name
        about = closed._register().get(name)
        for one in filter(None, str(value).split(os.pathsep) if name not in closed.READ_ONLY else ()):
            if about.get('form') == 'path' and about.get('stage') == 'machine' if about else re.search(r'[\\/]', one) or (at / one).is_dir():
                refuse_place(at / one)


def refuse_closed(stack):
    for area in settings().get('closed', []):
        if pathlib.Path(os.path.realpath(stack)).is_relative_to(os.path.realpath(area)):
            raise Refused('%s is closed for reading now (stacks.json, "closed").' % area)


# ---- a heavy job in its turn ----

def _lock_folder():
    return pathlib.Path(os.environ['BENCH_LOCKS']) if os.environ.get('BENCH_LOCKS') else None


def _holds(pid, began):
    """Whether a process has a ticket, a lock or the sign. It only reads, so it does not ask whether one may write there."""
    root = _lock_folder()
    return root is not None and any(pace.written_by(file) == (pid, began) for file in (
        *root.glob('gpu*.lock/owner.txt'), *root.glob('queue/*.txt'), *root.glob('whole/*.txt'), root / 'quiet.flag'))


def _drop(pid, began):
    """Give back what a process that has ended left: the lock and the tickets whose line of `born` names it. A number in a
    name is not enough: a Git Bash script may call itself by the same one."""
    def ours(file):                             # what it says, if that is ours. Read once: at the next look a living job may stand there
        text = pace._sure(file)
        return text if pace.names(text) == (pid, began) else None
    root = _lock_folder()                       # what is taken away there is asked for piece by piece: see `may` in closed.py
    if root is None:
        return
    for lock in root.glob('gpu*.lock'):
        if text := ours(lock / 'owner.txt'):
            pace.give_back(lock, text)
    for ticket in (*(root / 'queue').glob('*.txt'), *(root / 'whole').glob('*.txt')):
        if ours(ticket):
            pace.away(ticket)
    if text := ours(root / 'quiet.flag'):       # the sign of a whole job; the keeper's own has no line of `born`
        pace._take_away(root / 'quiet.flag', text)


def _guard():
    """Start a watcher outside this process tree. It gives lock and ticket back if this process is ended by force."""
    pace.guard(locks())


def _watch(pid, born):
    children = {}
    while not pace.ended(pid, born):            # a question that Windows refuses is no end
        with contextlib.suppress(psutil.Error):
            process = psutil.Process(pid)
            if abs(process.create_time() - born) < 1:
                children.update({c.pid: c.create_time() for c in process.children(recursive=True)})
        time.sleep(1)
    if not _holds(pid, born):                   # it ended in its own way: what it started may be meant to go on
        return
    for orphan in psutil.process_iter():        # one started within the last second; Windows keeps its parent's number
        with contextlib.suppress(psutil.Error):
            # First when it began: its parent costs a list of all programs each time, a quarter of a minute for 500.
            if orphan.create_time() >= born and orphan.ppid() == pid:
                children[orphan.pid] = orphan.create_time()
    for child, started in children.items():
        with contextlib.suppress(psutil.Error):
            c = psutil.Process(child)
            if abs(c.create_time() - started) < 1 and child != os.getpid():
                c.kill()
    for _ in range(30):                         # what lies where nobody can look now stays; then the next job that waits takes it away
        _drop(pid, born)
        if not _holds(pid, born):
            break
        time.sleep(1)


@contextlib.contextmanager
def held(what, need=START_GB):
    """Hold the PC's lock, or one of its locks, in the folder that BENCH_LOCKS names. Without that name there is no
    lock: it says so once, and goes on at once, whatever `need` says. Waits its turn with a ticket; gives both back on
    every way out. Inside another hold of the same thread, its own or one of `look` and `develop`, it goes on at once,
    and `need` is not asked. Another thread waits its turn. Start no program inside a hold that takes one too, and wait
    there for no thread of your own that does. Where no other lock is free, or too little memory, it waits for you, and
    if you wait for it, neither ever goes on."""
    me = threading.get_ident()
    if me in pace._mine:
        yield
        return
    if locks() is None:
        if not held.told:
            print('  BENCH_LOCKS names no lock folder, so no lock is taken and nothing waits its turn', flush=True)
            held.told = True
        yield
        return
    try:
        pace.never(what, need)
    except MemoryError as why:
        raise Refused(str(why)) from None
    home().mkdir(parents=True, exist_ok=True)       # before the ticket: a word on the wait is written down there
    _guard()
    with pace.turn(locks(), lane(), what, need, note, available, 0, TICKETS):
        yield


held.told = False


@contextlib.contextmanager
def whole(what, stack, switches=None, say=None, program=None, arguments=()):
    """Hold the whole PC for a job of your own that has the program read every shot of a stack: `stack` is the folder of its shots,
    `switches` what the job sets, or a whole recipe as a dict. Says what it will take, then waits until no other job runs and the
    memory is there. Without BENCH_LOCKS it refuses where the memory is not there. What the bench does inside it, in the same thread, goes on at once.
    `program`, where the job is one render by it with these `arguments`: then what this stack took before counts, and not the table.
    Gives what it expects: .planes, .private in GB, .minutes, and .pace, the switches that say how hard to work: hand them to the program.
    Where memory is short and `switches` do not name the pace, it is a lesser one. Below 1 GB of shots it is a small hold, `held`."""
    cost, light = _open(reads.foretell, stack, switches, 'render' if program else None, program, arguments), sum(p.stat().st_size for p in raws(stack)) <= reads.HEAVY
    if light:
        with held(what, 2.):
            yield cost
        return
    say = say or _say()
    who = None
    if locks() is not None:
        home().mkdir(parents=True, exist_ok=True)
        who = lane()
    if threading.get_ident() not in pace._whole:
        say('%s: the whole stack is read once: %s' % (what, reads.words(cost)))
    with contextlib.ExitStack() as turn:
        try:
            turn.enter_context(pace.whole(what, cost, 'BENCH_ROOM_GB or BENCH_FREE_GB', say, who))
        except (MemoryError, pace.Inside) as why:
            raise Refused(str(why)) from None
        taken = pace.chosen()
        yield cost if taken is None else taken if taken in (cost, *cost.slower) else cost._replace(pace=taken.pace)     # inside another whole job: at its pace


def watched(command, env, log, cwd=None, what='a job', stack=None, kind=None, say=None):
    """Run a command under the lock already held. Ends it under 10 GB or after 15 minutes. All that it started ends with
    it, stopped or not. Returns what was seen. Inside a whole turn it is summed up in a line, and what it took is written
    down for the next forecast, where `stack` and `kind` say of what."""
    command = [str(c) for c in command]
    load, stopped = [], ''
    with open(_open(closed.safe, log), 'w', encoding='utf-8') as out, Watch(what, say or _say(), stack, kind, threading.get_ident() in pace._whole,
                                                     lambda: available()) as watch:
        out.write('command: %s\n%s\n' % (' '.join(command), '\n'.join(
            '%s=%s' % kv for kv in sorted(env.items()) if kv[0].startswith(('STREHL_', 'RAYON_')))))
        out.flush()
        watch.log = log
        psutil.cpu_percent(None)
        with pace.Started(command, what=what, env=env, cwd=cwd, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                          creationflags=BELOW_NORMAL) as process:
            while process.poll() is None:
                time.sleep(.5)
                load.append(psutil.cpu_percent(None))
                its = []
                with contextlib.suppress(psutil.Error):
                    p = psutil.Process(process.pid)
                    its = [p, *p.children(recursive=True)]
                if watch(its):
                    stopped = 'stopped: ' + watch.why
                    break
        watch.exit = process.returncode
    return {
        'command': command, 'switches': {k: v for k, v in sorted(env.items()) if k.startswith('STREHL_')},
        'exit': process.returncode, 'stopped': stopped, 'host_load_percent': round(sum(load) / max(1, len(load))),
        'peak_working_set_gb': round(watch.used, 2), 'peak_private_gb': round(watch.private, 2), 'least_room_gb': round(watch.least, 1),
        'lowest_free_gb': round(watch.lowest, 1), 'seconds_not_a_timing': watch.seen()['seconds'],
    }


def clean():
    """This shell's environment without any switch, and with a scratch place for the user's own files."""
    scratch = refuse_place(home() / 'local')
    scratch.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    return env | {'LOCALAPPDATA': str(scratch), 'PYTHONDONTWRITEBYTECODE': '1'}


def _stack_of(command, cwd=None):
    """The folder of the shots that this command has the engine read, if it is one of 1 GB or more; else None."""
    words = [str(c) for c in command]
    if 'strehl' not in pathlib.Path(words[0]).stem.lower() or words[1:2] not in STACK:
        return None
    folders = [pathlib.Path(cwd or '.') / w for w in words[2:]]
    return next((f for f in folders if f.is_dir() and sum(p.stat().st_size for p in raws(f)) > reads.HEAVY), None)


def _took(asked, seen, log, program, name):
    """Told to take a restoration from a file, a job counts only where the engine says that it did. Its words on that are noted."""
    if not asked or seen['exit'] or seen['stopped']:
        return True
    said = log.read_text('utf-8', 'replace')
    for line in given.lines(said):
        note('%s: the engine says %s' % (name, line))
    if why := given.refusal(asked, said, program):
        seen['stopped'] = why
        note('%s: REFUSED: %s' % (name, why))
    return not why


@_no_traceback()
def run(name, need, command, cwd=None, env=None):
    """Any heavy job, in its turn. Its output goes to <BENCH_HOME>/log/<name>.log. Where the command is `strehl stack` with the
    folder of a stack it is a job that has the PC to itself, as for `whole`, and what that takes counts and not `need`."""
    asked = given.asked(env or {}, command, cwd=cwd)            # of any program: an engine may have any name
    stack = _stack_of(command, cwd)
    _open(reads.places)
    refuse_writes(command, env, cwd)
    log = refuse_place(home() / 'log' / (name + '.log'))
    log.parent.mkdir(parents=True, exist_ok=True)
    words = [str(c) for c in command[2:] if str(c) != str(stack)]       # `strehl stack` and its folder are the same in each
    with whole(name, stack, env, program=command[0], arguments=words) if stack else held(name, need) as cost:
        how = cost.pace if stack else {}            # the engine's own is far fuller: it took over 40 GB
        kind = cost.kind and reads.kind_of('render', command[0], how | (env or {}), words) if stack else None
        seen = watched(command, clean() | how | (env or {}), log, cwd, name, stack, kind)
    note('%s: exit %s %s' % (name, seen['exit'], seen['stopped']))
    _took(asked, seen, log, command[0], name)
    return seen


# ---- one render ----

def raws(stack):
    found = [p for p in pathlib.Path(stack).iterdir() if p.suffix.lower() in reads.SHOTS]
    return sorted(found, key=lambda p: p.name)


def identity(stack):
    """The stack's identity as the engine reckons it (recipe-run.rs `identity`): names and sizes of its RAW files."""
    return reads.identity(stack)


def listing(folder):
    """What lies in a capture, to see whether it changes under a render. The bench's own recipe/ is left out: one may be laid at any time, and
    the engine reads no folder. A file or a link of that name counts."""
    return [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(pathlib.Path(folder).iterdir())
            if p.name.lower() != 'recipe' or not p.is_dir() or p.is_symlink() or p.is_junction()]


def find(stack):
    """(label, folder, placement map or None) of a label in stacks.json, or of a path."""
    known = settings().get('stacks', {})
    for label, entry in known.items():
        if stack == label or os.path.realpath(entry['path']) == os.path.realpath(stack):
            return label, pathlib.Path(entry['path']), entry.get('map')
    if pathlib.Path(stack).is_dir():
        return 'stack-' + hashlib.sha256(os.path.realpath(stack).encode()).hexdigest()[:8], pathlib.Path(stack), None
    raise Refused('no stack is called %s. Known: %s. Or give its folder.' % (stack, ', '.join(known) or 'none'))


# ---- the marks of a render by hand ----

def marks(switches):
    """[(name, value, marks, debts)] of settings that are not what an ordinary render uses, by the register beside this
    script. The rules are those of switches.rs `marks` and `debts`; driver-check.py compares the two."""
    register = tomllib.loads(REGISTER.read_text('utf-8'))
    found = []
    for name, value in sorted(switches.items()):
        s = register.get(name) if name.startswith('STREHL_') else None
        if s is None:
            words = [n for n in register if name.upper().removeprefix('STREHL_') in n]
            raise Refused('%s is no switch in %s.%s Check the spelling; for a newer program use its own checkout\'s driver.'
                          % (name, REGISTER.name, ' Near it: %s.' % ', '.join(words[:3]) if words else ''))
        _refuse_value(name, s, value)
        same = [s['default'], *s.get('shipped', [])]
        if s['rung'] in ('machine', 'cleared') or any(_same(value, v) for v in same):
            continue
        timed = s.get('timed', False)
        said = {'not-timed': [], 'not-cleared': ['NOT CLEARED'], 'refused': ['REFUSED AS A DEFAULT', 'NOT CLEARED']}
        debts = {'refused': ['nothing would clear it: it was measured and refused as a default (%s)'
                             % s.get('source', s['record'])],
                 'default': ['every check: an ordinary render uses %s, and this value is a comparison arm' % s['default']],
                 'experiment': ['every check: a knob or a control arm that was never on the ladder']}
        found.append((name, value, said.get(s['rung'], ['EXPERIMENT', 'NOT CLEARED']) + ([] if timed else ['NOT TIMED']),
                      debts.get(s['rung'], s.get('owed', []))
                      + ([] if timed else ['timings with peak memory (rule 51)'])))
    return found


def _number(v):
    try:
        return float(v)
    except ValueError:
        return None


def _same(a, b):
    return a == b or (_number(a) is not None and _number(a) == _number(b))


def _refuse_value(name, s, value):
    lo, hi = s.get('range', [0, 0])
    inside = [n is not None and lo <= n <= hi for n in map(_number, value.split(','))]
    good = {'path': True, 'text': True, 'number': inside == [True], 'int': inside == [True] and value.isdigit(),
            'numbers': all(inside) and len(inside) == s.get('count')}.get(s.get('form'), False)
    if not value.strip() or not (value in s.get('values', []) or good):
        raise Refused('%s does not take %r. It takes: %s.' % (
            name, value, ', '.join([*s.get('values', []), *([s['form']] if 'form' in s else [])])))


def _made_by_hand(picture, key, found, handed=None):
    """The file beside a picture rendered by hand, in the words that the engine writes beside one rendered by recipe.
    The linear master and the photograph each have their own: a photograph that is merged again is known by it."""
    quote = json.dumps                          # a JSON text in ASCII is a TOML text too
    shown = lambda v: pathlib.PureWindowsPath(v).name if '/' in v or '\\' in v else v
    everything = sorted({m for f in found for m in f[2]})
    part, name = picture.parent, picture.name
    lines = ['# What ran to make this picture, by hand and without a recipe. Written by scripts/bench/render.py; the marks',
             "# are those of the register in the driver's checkout.", 'format = 0', 'picture = %s' % quote(name),
             'picture_sha256 = %s' % quote(sha(picture)), 'program_sha256 = %s' % quote(key['program']),
             *(['restoration_sha256 = %s' % quote(handed[1])] if handed else []),
             'files = %s' % quote(key['stack']), 'marks = %s' % quote(everything),
             'owed = %s' % quote(['%s = %s: %s: %s' % (n, shown(v), ', '.join(m), '; '.join(d)) for n, v, m, d in found])]
    (part / (name + '.made.toml')).write_text('\n'.join(lines) + '\n', 'utf-8')


@_no_traceback()
def fold(stack, recipe=None, program=None, switches=None, out=None, keep_picture=False):
    """Render a whole stack by a recipe, or by hand with `switches` over the desktop's own. Returns run.json's content.

    What was rendered before with the same stack, recipe or switches, program and placement is returned at once. Program, placement
    and any file that a switch or the recipe names are known by what they hold, not by their path. The shots are known by name,
    size and time: where one was changed since, it refuses. So it does where any of these changes while the call waits.

    From the moment when the engine has ended well nothing deletes what it made. If its master cannot be read then, or its record not be
    written, the call says so and leaves the folder, with ENDED in it; the same call takes that one up, and starts no engine."""
    program = pathlib.Path(program or os.environ.get('BENCH_PROGRAM') or '')
    if not program.is_file():
        raise Refused('name the program: --program EXE, or BENCH_PROGRAM.')
    if recipe and switches:
        raise Refused('a recipe decides every switch. Write the change into a copy of the recipe.')
    _open(closed.switches, switches)
    label, folder, mapped = find(stack)
    refuse_closed(folder)
    _open(reads.places)
    base = home()                               # this call's own, to its end: whoever changes the name while it waits moves nothing of it
    out = _open(reads.apart, out or base / 'renders', 'the folder for renders')
    if label in ('', '.', '..') or pathlib.PurePath(label).name != label:       # it comes out of a file, and a folder is called by it
        raise Refused('the label %r in stacks.json is no plain name, and a folder is called by it: letters, figures, - and _ can. Change it '
                      'there. Nothing was started.' % label)
    machine = dict(MACHINE)
    if recipe:
        found = []
        try:                                    # the engine takes a byte-order mark; so must this
            asked_by = pathlib.Path(recipe).read_bytes()
            asked = tomllib.loads(asked_by.decode('utf-8-sig')).get('engine', {}).get('arguments', [])
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError, AttributeError) as e:
            raise Refused('%s cannot be read as a recipe: %s' % (recipe, e)) from None
        refuse_arguments(asked if isinstance(asked, list) else (), recipe)
        settled, settings_of = [machine], tomllib.loads(asked_by.decode('utf-8-sig'))
    else:
        found = marks(switches or {})
        settings_of = switches or {}
        asked, settled = ARGUMENTS, [machine, DESKTOP | {k: v for k, v in (switches or {}).items() if k not in reads.FULL}, ARGUMENTS]      # the pace changes no pixel
        asked_by = json.dumps(settled, sort_keys=True).encode()
    how = hashlib.sha256(asked_by).hexdigest()

    def now():
        try:
            names = reads.named(settings_of)
        except PermissionError as why:
            raise Refused('a file that a setting names cannot be read now: %s. Nothing was started. Call again' % why) from None
        return ({'settled': settled, 'stack': identity(folder), 'recipe' if recipe else 'by_hand': how, 'program': sha(program),
                 'map': sha(mapped) if mapped else None} | ({'named': names} if names else {}), reads.shots_as_they_are(folder))

    key, shots = now()
    settings = hashlib.sha256(json.dumps([settled, key['named']] if 'named' in key else settled, sort_keys=True).encode()).hexdigest()
    name = '%s%s-%s-%s-%s' % ('' if recipe else 'hand-', how[:12], key['program'][:12], (key['map'] or 'solved')[:8],
                              settings[:4])
    place, handed = out / label / name, given.asked(settings_of)

    def where(*more):
        """Refuse where a place that this call writes in lies among shots, or a link leads there: before anything is written, and again when its
        turn has come, for hours may have gone."""
        _open(reads.apart, place.parent, 'the folder for the renders of %s' % label)
        for at in (place, base / 'work', base / 'local', *more):
            refuse_place(at)
        _open(closed.switches, switches)

    where()

    def made():
        try:
            old = json.loads(closed.read(place / 'run.json'))
        except FileNotFoundError:
            if place.exists():
                raise Refused('%s stands there without its run.json, so nobody can say what it is. Look at it, and move it away to have '
                              'this rendered. Nothing was started.' % place) from None
            return None
        except (OSError, MemoryError, ValueError) as why:
            raise Refused('%s was made before, and its run.json cannot be read now: %s. Nothing was started. Call again; if it stays so, look '
                          'at that folder.' % (place, _in_words(why))) from None
        if old['key'] != key or sha(place / 'master.tiff') != old['master']:
            raise Refused('%s holds something else, or a damaged master. Look at it; nothing is overwritten.' % place)
        written = (place / 'run.json').stat().st_mtime_ns
        if old['shots'] != shots if 'shots' in old else any(p.stat().st_mtime_ns > written for p in raws(folder)):
            raise Refused('the shots of %s were changed since %s was made of them, though names and sizes are the same. Move that '
                          'folder away to have them rendered again; nothing is overwritten.' % (label, place))
        return old | {'folder': str(place), 'again': False}

    def finish(part):
        """From the end of the engine to the record. A step that fails leaves everything where it is, and all can be done once more. Which folder
        it worked in is made of what this call knows: a path that stands in the file is never followed, for that folder is deleted."""
        seen = json.loads(closed.read(part / ENDED))
        seen.pop('work', None)                  # an older version wrote it down
        work, before = base / 'work' / part.name, seen.pop('before')
        refuse_place(part)                      # hours may have gone since
        if 'capture_unchanged' not in seen:
            seen['capture_unchanged'] = before == [list(row) for row in listing(folder)]
        if not seen['capture_unchanged']:       # it is still arriving, or something wrote there: nobody can say what this is
            seen['stopped'] = seen['stopped'] or 'not kept: the capture changed while it was read'
        good = not seen['stopped']
        seen['master'] = sha(part / 'master.tiff') if good else None
        if good and not mapped:
            solved = sorted((work / 'cache').rglob('*.warpmap.txt'), key=lambda p: ('infocus' not in p.name, p.name))
            if solved:                          # the cache may hold two: the in-focus one was used
                shutil.copyfile(solved[0], part / 'warpmap.txt')
                note('%s: placement solved; name %s in stacks.json as its map' % (label, place / 'warpmap.txt'))
            else:
                note('%s: the placement that it solved is not in %s, so none is kept beside it' % (label, work))
        if good and not recipe:
            for name_ in ('master.tiff', *(['picture.tiff'] if keep_picture and (part / 'picture.tiff').exists() else [])):
                _made_by_hand(part / name_, key, found, handed)
        for name_, value, said, _ in found:
            note('%s: %s=%s is marked %s' % (label, name_, value, ', '.join(said)))
        if not _took(handed, seen, part / 'render.log', program, label):
            good, seen['master'] = False, None          # its folder is kept, as one that failed
        return put(part, work, seen, good)

    def put(part, work, seen, good):
        """Its record, and its name."""
        to = place if good else place.with_name('%s.failed-%s' % (name, time.strftime('%Y%m%dT%H%M%S')))
        for at in (part, to):
            refuse_place(at)
        if not keep_picture:
            for beside in part.glob('picture.tiff*'):       # the engine writes its record beside each picture
                beside.unlink()
        (part / 'run.json').write_text(json.dumps(seen, indent=1), 'utf-8')
        closed.patiently(lambda: part.rename(to))       # its program is ended, and may hold the log for a moment still
        for do in ((to / BEGUN).unlink, (to / ENDED).unlink, lambda: closed.discard(work)):      # it is written up: nothing here counts any more
            with contextlib.suppress(OSError, MemoryError):
                do()
        note('%s %s: exit %s %s master %s, capture unchanged %s' % (
            label, name, seen['exit'], seen['stopped'], seen['master'], seen['capture_unchanged']))
        return seen | {'folder': str(to)}

    def stands(part, why):
        return Refused('the render of %s ended well, and it could not be looked at or written up: %s\nNothing of it was deleted: it stands in '
                       '%s, unread. %s' % (label, _in_words(why) if not isinstance(why, Refused) else why, part,
                                           'Type the same call again: it takes that one up, and renders nothing.' if (part / ENDED).exists() else
                                           'Not even that could be written into it, so no call finds it by itself: its master.tiff is whole.'))

    def up(part, again):
        """Write up a render that has ended well: this call's own, or one that an earlier call had to leave."""
        try:
            (base / 'work').mkdir(parents=True, exist_ok=True)
            with closed.alone(base / 'work' / name, 600):
                if not (got := finish(part) if part.exists() else made()):
                    raise Refused('that folder is not to be found now')
                return got | {'again': again}
        except (OSError, MemoryError, ValueError, Refused) as why:
            raise stands(part, why) from None

    def left():
        """A render of this very thing that ended well and has no record yet."""
        for part in sorted(place.parent.glob(name + '.part-*')):
            try:
                closed.refuse(part)
                if ENDED not in os.listdir(part):           # it runs now, or was ended
                    continue
                its = json.loads(closed.read(part / ENDED))
                same = its['key'] == key and its['shots'] == shots
            except FileNotFoundError:           # it has just got its name
                continue
            except closed.Closed as why:
                if not isinstance(why, closed.Unseen):
                    continue                    # a link to somewhere else
                raise Refused('%s may hold a finished render of this. %s Nothing was started.' % (part, why)) from None
            except (OSError, MemoryError, ValueError, LookupError, TypeError) as why:
                raise Refused('%s holds a render that ended well, and what it is cannot be read now: %s. Nothing was started. Call again; if it '
                              'stays so, move that folder away to have this rendered.' % (part, _in_words(why))) from None
            if same:
                return up(part, False)
            note('%s: %s holds a finished render of shots or files that were changed since. It is left there' % (label, part))
        return None

    if old := left() or made():
        return old
    n = 0
    while (part := place.with_name('%s.part-%d%s' % (name, os.getpid(), '-%d' % n if n else ''))).exists():
        n += 1                                  # this program left one there
    work = base / 'work' / part.name
    closed.discard(work)                        # of a program that was killed and had this number
    where(work, part)
    for d in (work, part):
        d.mkdir(parents=True)
    env = clean() | machine | {'STREHL_CACHE_DIR': str(work / 'cache'),
                               'STREHL_HIGHLIGHT_REPORT': str(work / 'highlights.jsonl')}
    if mapped:                                  # the render's own copy: the engine may write to the map it is given
        shutil.copyfile(mapped, work / 'warpmap.txt')
        env['STREHL_WARPMAP'] = str(work / 'warpmap.txt')
    if recipe:
        copy = work / pathlib.Path(recipe).name         # it may be edited while this call waits its turn
        copy.write_bytes(asked_by)
        command = [program, 'stack', folder, *asked, '--recipe', copy]
    else:
        command = [program, 'stack', folder, *asked]
        env |= DESKTOP | (switches or {})
    command += ['--out', part / 'picture.tiff', '--linear-master', part / 'master.tiff']
    ended = kept = False
    try:
        if recipe:                              # a refusal must not wait in the queue
            check = subprocess.run([str(c) for c in [*command, '--recipe-check']], env=env, capture_output=True)
            if check.returncode:
                raise Refused(check.stderr.decode('utf-8', 'replace').strip())
        with whole('%s %s' % (label, name), folder, {k: v for k, v in MACHINE.items() if k not in reads.FULL} | settings_of, note, program, asked if isinstance(asked, list) else ()) as cost:
            if old := left() or made():         # another call made it while this one waited
                return old
            if now() != (key, shots):
                raise Refused('the program, the map, a shot or a file that a setting names was changed while this call waited. '
                              'Nothing was rendered. Call again.')
            where(work, part)
            before = listing(folder)
            its = {'key': key, 'shots': shots, 'label': label, 'before': before, 'exit': 0, 'stopped': ''}
            (part / BEGUN).write_text(json.dumps(its), 'utf-8')     # what it is, while there is room to say so
            begun = os.stat(part / BEGUN)
            env |= cost.pace | ({} if recipe else switches or {})
            kind = cost.kind and reads.kind_of('render', program, MACHINE | cost.pace | settings_of, asked if isinstance(asked, list) else ())
            seen = watched(command, env, part / 'render.log', None, label, folder, kind)
            ended = seen['exit'] == 0 and not seen['stopped'] and (part / 'master.tiff').exists()
            if ended:
                _mark(part, begun, its | seen, lambda: before == listing(folder))
        if not ended:
            seen |= {'key': key, 'shots': shots, 'label': label, 'master': None, 'capture_unchanged': before == listing(folder)}
            if not seen['capture_unchanged']:
                seen['stopped'] = seen['stopped'] or 'not kept: the capture changed while it was read'
            kept = True                         # its log says why
            return put(part, work, seen, False) | {'again': True}
    except (OSError, MemoryError, closed.Closed, Refused) as why:
        if ended:
            raise stands(part, why) from None
        if kept:
            raise Refused('the render of %s failed, and its folder could not get its name: %s. It is %s' % (label, _in_words(why), part)) from None
        raise
    finally:
        if not ended:
            closed.discard(work)
            if not kept:
                closed.discard(part)
    return up(part, True)


def _mark(part, begun, all_, unchanged):
    """Say in the folder that its render ended well. Giving a name takes no room: where all that was seen cannot be written any more, what was
    written before the start still says what it is. Where nobody can look now nothing is written: `begun`, the very file that lay there when the
    place was judged, gets its other name, and that is all."""
    try:
        closed.refuse(part)
    except closed.Unseen as why:
        if not os.path.samestat(os.stat(part / BEGUN), begun):
            raise Refused(str(why)) from None
        return closed.patiently(lambda: os.rename(part / BEGUN, part / ENDED))
    except closed.Closed as why:
        raise Refused(str(why)) from None
    with contextlib.suppress(OSError, MemoryError):
        whole_ = part / (BEGUN + '.new')
        with contextlib.suppress(OSError):
            all_ = all_ | {'capture_unchanged': unchanged()}
        whole_.write_text(json.dumps(all_), 'utf-8')
        os.replace(whole_, part / BEGUN)
    closed.patiently(lambda: os.replace(part / BEGUN, part / ENDED))


def main(words):
    if words[:1] == ['_watch']:
        return _watch(int(words[1]), float(words[2]))
    signal.signal(signal.SIGBREAK, signal.default_int_handler)      # Ctrl+Break ends a render as Ctrl+C does
    if words[:1] == ['run'] and '--' in words:
        cut = words.index('--')
        seen = run(words[1], float(words[2]), words[cut + 1:])
        return 0 if seen['exit'] == 0 and not seen['stopped'] else 1
    if words[:1] != ['fold'] or len(words) < 2:
        print(__doc__)
        return 2
    options, switches = {}, {}
    rest = iter(words[2:])
    for word in rest:
        if word == '--set':
            name, _, value = next(rest).partition('=')
            switches[name] = value
        elif word == '--keep-picture':
            options['keep_picture'] = True
        elif word in ('--recipe', '--program', '--out'):
            options[word[2:]] = next(rest)
        else:
            raise Refused('%s is not understood.\n%s' % (word, __doc__))
    seen = fold(words[1], switches=switches or None, **options)
    print('%s\n%s\n%s' % (seen['folder'], seen['master'], 'made now' if seen['again'] else 'made before'))
    return 0 if seen['master'] else 1


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except (Refused, pace.NoFolder) as refusal:
        sys.exit('REFUSED: %s' % refusal)
    except KeyboardInterrupt:
        sys.exit('stopped by hand; the lock and the ticket are given back')
