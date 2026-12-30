"""What a job that reads a whole stack will take: memory, time, and room for the window that it keeps. No call lives here.

A new window and a whole render have the engine read every shot once. `foretell` says beforehand what that takes, from what
the capture's own journal says and from what was MEASURED: of this stack, if such a job has read it before on this PC, else of
others. `pace.whole` waits for it, one such job at a time. `attend.Watch` measures it, and `learn` writes it down.
"""
import collections
import contextlib
import hashlib
import json
import mmap
import os
import pathlib
import re
import time

import psutil

try:
    from . import closed
except ImportError:                                 # beside render.py, run as a script
    import closed

# The most that was MEASURED on 2026-12-24 and 26: 131 to 182 planes of four shots of 60 million pixels, on one PC with a card.
# One run each, so another may take more. The count of planes made no difference that could be seen.
# (planes with a shorter exposure too, every shot read twice): (GB of its own, GB of it in use at once, minutes)
MEASURED = {(False, False): (24., 8., '1 to 2'), (True, False): (34., 16., '1.5 to 3'),
            (False, True): (30., 13., '2 to 3'), (True, True): (40., 21., '2 to 4')}
# How hard the engine works: names of switches that change no pixel and no window's name. The full pace, and a sparing one.
FULL, SPARING = PACES = tuple(dict(zip(('STREHL_DECODE_THREADS', 'STREHL_READ_AHEAD_MB', 'STREHL_PYRAMID_WORKERS'), v)) for v in (('4', '2048', '2'), ('3', '512', '1')))
# GB by pace, for a program that holds the memory cuts of 2026-12-26 and a stack with shorter exposures, each shot read once, merged by the card.
# MEASURED, one run each: 30.8 at the full pace and 29.8 at the sparing one, on two stacks. 2 GB more, and what the first would have taken at the
# full pace: experiments/agent-toolbox-build/whole-jobs-2, "Round six". Every other kind has the figures above at each pace, until it is measured.
PACED = 34., 32.
CUTS = b'[STREHL_SITE_LIFT_DETAIL]'             # a switch that came in after the cuts. Every program carries the register of its switches
LONGER = .15                                    # so much longer the sparing pace takes: MEASURED on one stack, 59.7 against 51.8 seconds
PLAIN = ['--merge', 'pyramid', '--srgb']        # the arguments of an ordinary render
LEFT = 10., 1.                              # GB of free memory under which a job is ended, and what is asked over that
# GB that the PC can still promise to others when the job has all of its own: BENCH_SPARE_GB names another figure. On a PC that was watched for
# half an hour, LEAST: under that the job is ended in any case, and as much more as others moved in that time. On one that has not been watched
# so long, a burst that nobody saw besides: the largest that others were seen to take on this PC, 11.8 GB in two seconds, rounded up
# (experiments/agent-toolbox-build/whole-jobs-2, "Round six"). The keeper of a PC may name another in burst.txt.
LEAST, BURST = 3., 12.
FLOOR = 24.                                 # GB: the least that any whole stack took. A measured run may lower a forecast to that, never under
SPREAD = 2.                                 # GB between runs of one stack, MEASURED up to 1.8: experiments/agent-toolbox-build/whole-jobs-2
HEAVY = 1e9                                 # bytes of shots. A stack of less is a small job, as the made stack is
SHOTS = ('.arw', '.straw')

# How to work, not what to make, and it moves the memory. Other switches made no difference that could be seen, but for a second read.
HOW = ('STREHL_GPU_FOLD', 'STREHL_DECODE_THREADS', 'STREHL_READ_AHEAD_MB', 'STREHL_PYRAMID_WORKERS')

Cost = collections.namedtuple('Cost', 'planes short twice private room free minutes said least runs kind under dares second pace slower proven notes',
                              defaults=(None, (), None, '', True, '', {}, (), True, ()))
Cost.__doc__ = """`planes` of the stack, None if nobody wrote it down; `short`: do some have a shorter exposure too, None if not known;
`twice`: is every shot read twice. `private`: GB of memory that the job makes its own at the peak. It starts when the PC can still
promise `room` GB and `free` GB are free. `minutes` in words. `said`: what BENCH_NEED_GB says, or None. `least`: the room that is
enough where nothing else took memory while it waited; None where somebody named the figure. `runs`: what was measured of this very
stack and kind of job. `kind`: the kind, None if nobody can say. `under`: in words, where a figure that somebody named is under the forecast; `dares`: he wrote
`anyway` behind it, and `second` is how that is written. `pace`: how hard it works; `slower`: the same job at each lesser pace that takes
less memory, or () where the caller named the pace, or the program is not known to hold the memory cuts. `proven`: whether anybody has
measured this program at this pace. `notes`: what else there is to say of the figure, in sentences."""


def asked(name='BENCH_NEED_GB', least=1e-9):
    """The number of GB in this variable, or None. A second word, `anyway`, says that it is meant though it is under the forecast."""
    said = os.environ.get(name)
    if not said:
        return None
    try:
        number, *more = said.split()
        need = float(number) if more in ([], ['anyway']) else -1
    except ValueError:
        need = -1
    if not least <= need < float('inf'):
        raise ValueError(f'{name} is {said!r}, and that is no number of GB: 20 or 12.5 is one. Nothing was started')
    return need


def planes_of(stack):
    """(how many planes, does any have a shorter exposure), from the journal that the rig wrote; (None, None) without one. Of a kept window,
    whose shots may lie nowhere any more: the planes that it holds."""
    if its := kept(stack):
        return its['planes'], its['short']
    planes, short = set(), False
    try:
        with open(pathlib.Path(stack) / 'events.jsonl', encoding='utf-8', errors='replace') as rows:
            for row in rows:
                if '"files"' not in row:
                    continue
                try:
                    data = json.loads(row)['data']
                    for f in data['response']['files']:
                        planes.add(f['plane'])
                        short |= (f.get('tier') or data.get('tier') or 'base') == 'highlight'
                except (ValueError, KeyError, TypeError):
                    continue                    # the last row of a run that is still being written, or one of another kind
    except OSError:
        pass
    return (len(planes), short) if planes else (None, None)


def kept(folder):
    """What a kept window says of its stack: {'planes', 'short', 'stack': the folder of the shots}, None for what nobody wrote down. {} where
    `folder` is no window. A fill writes it into the window; of an older one the store's notes, beside the window, name the folder."""
    def read(file):
        with contextlib.suppress(OSError, ValueError):
            its = json.loads(file.read_text('utf-8'))
            return its if isinstance(its, dict) else {}
        return {}
    folder = pathlib.Path(folder)
    if not (frames := read(folder / 'window.json').get('frames')):
        return {}
    fill = read(folder / 'fill.json')
    stack = fill.get('stack') or next((its['stack'] for note in sorted((folder.parent / 'asked').glob('*.json'))
                                       if (its := read(note)).get('kept') == folder.name and its.get('stack')), None)
    return {'planes': len(frames), 'short': fill.get('short'), 'stack': stack and pathlib.Path(stack)}


def twice(settings):
    """Whether these settings, of a render or a whole recipe, have every shot read twice."""
    if not isinstance(settings, dict):
        return False
    return any(k in ('pits', 'STREHL_PYRAMID_PITS') and str(v).strip() == 'two-reads' or twice(v) for k, v in settings.items())


def pace_of(settings):
    """The pace that these settings name, and the full one for what they do not."""
    return FULL | {k: str(v) for k, v in _flat(settings or {}) if k in FULL}


def has_cuts(program):
    """Whether a program holds the memory cuts of 2026-12-26. One that cannot be read does not say so."""
    with contextlib.suppress(OSError, ValueError, TypeError):
        with open(program, 'rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as held:
            return held.find(CUTS) >= 0
    return False


def _table(short, two, paced, pace):
    """(GB of its own, GB of it in use at once, the minutes in words) where nobody has read this stack like this. A pace counts for the leanest
    listed one that is less in none of its three figures. What goes beyond the full one takes a GB more for each decoder, and what it reads ahead."""
    private, used, minutes = MEASURED[short, two]
    if paced:
        try:
            its = [float(pace[k]) for k in FULL]
        except ValueError:                                          # the engine's own, then: it takes up to 16 decoders and 3 GB ahead
            its = [16., 3072., 2.]
        covers = [gb for gb, p in zip(PACED, PACES) if all(a <= float(b) for a, b in zip(its, p.values()))]
        private = covers[-1] if covers else PACED[0] + max(0., its[0] - 4) + max(0., its[1] / 1024 - 2)
    return private, used, minutes


MEMORY_GB = psutil.virtual_memory().total / 2 ** 30


class Broken(closed.Closed):
    """What the keeper of this PC wrote down cannot be taken. No whole job starts."""


def _lines(data):
    """The lines of a file that a person wrote, with or without the mark that Windows editors put in front."""
    text = data.decode('utf-16' if data[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig')
    return [line.strip() for line in text.splitlines() if line.strip()]


def _keepers(root, name, says):
    """The lines of a file that the keeper of this PC wrote by hand into its lock folder; None where there is none. No code writes one."""
    root = root or os.environ.get('BENCH_LOCKS')
    file = root and pathlib.Path(root) / name
    if not file or not os.path.lexists(file):
        return None
    try:
        if file.is_symlink() or not file.is_file():
            raise ValueError('it is no plain file')
        return _lines(file.read_bytes())
    except (OSError, ValueError) as why:
        raise Broken(f'{name} in the lock folder of this PC is to say {says}, and cannot be read: {type(why).__name__}. Tell whoever keeps this PC') from None


def _figure(root, name, says, without):
    if (lines := _keepers(root, name, says)) is None:
        return without
    with contextlib.suppress(ValueError):
        if len(lines) == 1 and 0 < (gb := float(lines[0])) < MEMORY_GB:
            return gb
    raise Broken(f'{name} in the lock folder of this PC is to say {says}: one figure, over 0 and under the {MEMORY_GB:.0f} GB that it has. It does not. '
                     'Tell whoever keeps this PC')


def floor(root=None):
    """GB of room under which the keeper of this PC lets no whole job start: `floor.txt` in the lock folder. 0 where there is none."""
    return _figure(root, 'floor.txt', 'with how many GB of room a whole job may start', 0.)


def burst(root=None):
    """GB that a start at once keeps for others, for a burst that nobody saw yet: `burst.txt` in the lock folder, else BURST."""
    return _figure(root, 'burst.txt', 'for how large a burst of others, in GB, a start at once keeps room', BURST)


def beside(root=None):
    """The names of the programs that are this PC's other heavy work, small and without .exe: its keeper wrote them one a line into `beside.txt` in the
    lock folder. FILL_BESIDE names a file with more of them. () where there is neither. Nobody prints them: they say what else is done on this PC."""
    says, out = 'which programs are its other heavy work, one name a line', set()
    named = os.environ.get('FILL_BESIDE')
    for what, lines in (('beside.txt in the lock folder of this PC', _keepers(root, 'beside.txt', says)),
                        ('the file that FILL_BESIDE names', named and _more(named))):
        if lines is None or lines == '':
            continue
        names = {n.lower().removesuffix('.exe').strip() for n in lines}
        if not names or any(re.search(r'[\\/:*?"<>|\x00-\x1f]', n) or not n for n in names):
            raise Broken(f'{what} is to say {says}. It does not. Tell whoever keeps this PC')
        if any(re.fullmatch(r'strehl.*|pythonw?[\d.]*|py', n) for n in names):
            raise Broken(f'{what} names the engine of the bench, or Python. Then no whole job would ever start. Tell whoever keeps this PC')
        out |= names
    return tuple(sorted(out))


def _more(file):
    try:
        return _lines(pathlib.Path(file).read_bytes())
    except (OSError, ValueError):
        return []


def identity(stack):
    """The stack as the engine reckons it (recipe-run.rs `identity`): names and sizes of its shots. It names no folder."""
    files = sorted((p for p in pathlib.Path(stack).iterdir() if p.suffix.lower() in SHOTS), key=lambda p: p.name)
    return hashlib.sha256(''.join(f'{p.name}\t{p.stat().st_size}\n' for p in files).encode()).hexdigest()


def shots_as_they_are(stack):
    """Name, size and time of change of every shot. Two four-shot files have the same size, so the size alone tells no retake."""
    rows = sorted((p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in pathlib.Path(stack).iterdir() if p.suffix.lower() in SHOTS)
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def named(*given):
    """{a file that a switch, an option or a recipe names: the hash of what it holds}. A result is known by that, not by the path."""
    out = {}
    for g in given:
        if isinstance(g, (dict, list, tuple)):
            out |= named(*(g.values() if isinstance(g, dict) else g))
        elif isinstance(g, str):
            for word in {g, g.partition('=')[2]} - {''}:
                with contextlib.suppress(ValueError):
                    path = pathlib.Path(word)
                    if os.path.isfile(path):                    # one that cannot be read now is not left out: the key would be another, and all made anew
                        out[word] = closed.sha(path)
                    elif re.search(r'[\\/]', word) and os.path.isdir(path):
                        rows = sorted((str(p.relative_to(path)), p.stat().st_size, p.stat().st_mtime_ns) for p in path.rglob('*'))
                        out[word] = hashlib.sha256(json.dumps(rows).encode()).hexdigest()
    return out


def _flat(settings):
    for k, v in settings.items() if isinstance(settings, dict) else ():
        yield from _flat(v) if isinstance(v, dict) else [(k, v)]


def kind_of(job, program, settings=None, arguments=()):
    """What a run is compared by, beside its stack: 'fill' or 'render', the very program, its arguments, a second read of every shot, and how
    it works. A new build once took 7 GB more than the one before it, so what an older one took says nothing; and a run with `--limit 8`
    reads a part, and says nothing of the whole. Of an argument that is a path only the place in the row counts. Of a fill: the size."""
    names = dict(_flat(settings or {}))
    return {'job': job, 'program': closed.sha(program)[:16], 'twice': twice(settings or {}),
            'how': [str(names.get(k, '')) for k in HOW], 'arguments': ['*' if re.search(r'[\\/]', str(a)) else str(a) for a in arguments]}


OWN = 'BENCH_MEASURED', 'BENCH_LOCKS', 'BENCH_HOME', 'BENCH_STORE'     # what names a folder that a whole job writes into


def apart(path, name):
    """Refuse a folder for what a whole job writes where it lies in a folder with shots, or holds one: then a file or a folder of the bench would
    come to lie among captures. A made stack in the store lies one folder deeper."""
    real = closed.refuse(path)
    for its in closed.listed(real):
        if its.is_dir() and closed.is_capture(its.path):
            raise closed.Closed(f'{name} is {path}, and that holds the capture folder {its.name}. Captures are only read, and nothing is laid beside them; '
                                'name a folder of your own. Nothing was started')
    return real


def places():
    """The same of each folder that is named to the bench. Before anything is written."""
    for name in OWN:
        if os.environ.get(name):
            apart(os.environ[name], name)


def _folders():
    """Where the measured runs lie: with the lock folder, which all on this PC share; else with the lane, or with its windows. They are
    written in the first of them. BENCH_MEASURED names another folder before these."""
    own = [pathlib.Path(os.environ['BENCH_MEASURED'])] if os.environ.get('BENCH_MEASURED') else []
    return own + [pathlib.Path(os.environ[n]) / 'measured' for n in ('BENCH_LOCKS', 'BENCH_HOME', 'BENCH_STORE') if os.environ.get(n)]


def _rows(name, odd=None):
    """The runs in the files of this name, in every folder that this program knows. One that was written into two of them counts once. One that says
    more than this PC has at all is passed over, and goes into `odd`: else it would keep every whole job of this PC from starting."""
    out, seen = [], set()
    for folder in _folders():
        with contextlib.suppress(OSError):
            for file in sorted(folder.glob(name)):
                with contextlib.suppress(OSError):
                    for row in file.read_text('utf-8', errors='replace').splitlines():
                        with contextlib.suppress(ValueError, KeyError, TypeError):      # a row cut short is none
                            run = json.loads(row)
                            if isinstance(run['private_gb'], bool) or isinstance(run['minutes'], bool):
                                continue
                            run |= {k: float(run[k]) for k in ('private_gb', 'minutes')}       # a figure may stand there as text
                            if not isinstance(run['kind'], dict) or not 0 < run['private_gb'] < float('inf') or not 0 <= run['minutes'] < float('inf') or run.get('when') and row in seen:
                                continue
                            seen.add(row)
                            (out if run['private_gb'] < MEMORY_GB else odd if odd is not None else []).append(run)
    return out


def measured(stack, kind):
    """The runs of this stack and kind that were written down: [{'private_gb', 'minutes', 'ended', ...}]."""
    return [run for run in _rows(identity(stack)[:24] + '.jsonl') if run['kind'] == kind]


def _elsewise(run, kind):
    """Whether a run worked at another pace, and on the same of card and processor."""
    its, how = run['kind'].get('how'), kind['how']
    return isinstance(its, list) and len(its) == len(how) and all(isinstance(v, str) for v in its) and its != how and its[0] == how[0]


def _akin(run, kind, any_pace=False):
    """Whether a run is of the same program, pace and reading, though a fill and not a render, or of a place of another size: a fill is a whole render
    that also copies a rectangle. One with arguments of its own may have read a part. `any_pace`: or at another pace."""
    its = run['kind']
    return (its.get('how') == kind['how'] or any_pace and _elsewise(run, kind)) and all(its.get(k) == kind[k] for k in ('program', 'twice')) and (
        its.get('job') == 'fill' or its.get('job') == 'render' and its.get('arguments') == PLAIN)


def _covers(run, kind):
    """Whether such a run says that this job takes no more: a fill of a smaller place does not."""
    size = lambda its: int(its['arguments'][0]) if its['job'] == 'fill' else 0
    with contextlib.suppress(LookupError, ValueError, TypeError):
        return _akin(run, kind) and (run['kind']['job'] != 'fill' or size(run['kind']) >= size(kind))
    return False


SHARE = True                                    # whether `learn` writes into the lock folder: a trial is no measure for others


def learn(stack, kind, run):
    """Write down what a run took, for the next forecast. The file names the stack by its fingerprint, never by its folder. The folder is
    looked at once more: hours may have gone since the job began. Among shots nothing is written, and the figures are lost.
    It is written into the first folder of `_folders`, and into the lock folder of the PC besides: there the next lane's forecast reads it.
    Gives in words where it could not be written, or ''."""
    shared = [pathlib.Path(os.environ['BENCH_LOCKS']) / 'measured'] if os.environ.get('BENCH_LOCKS') else []
    folders, row, lost = [f for f in _folders() if SHARE or f not in shared], None, []
    shared = shared if SHARE else []
    for folder in dict.fromkeys([*folders[:1], *shared]):
        try:
            row = row or json.dumps({'kind': kind, 'short': planes_of(stack)[1], 'when': f'{time.time():.3f}-{os.getpid()}'} | run) + '\n'
            apart(folder, 'the folder of the measured runs').mkdir(parents=True, exist_ok=True)
            with open(closed.safe(folder / (identity(stack)[:24] + '.jsonl')), 'a', encoding='utf-8') as f:
                f.write(row)
        except (OSError, MemoryError, closed.Closed) as why:
            lost.append(f'{"the lock folder" if folder in shared else "the folder of the lane"} ({type(why).__name__})')
    return f'What it took could not be written down in {" and in ".join(lost)}' if lost else ''


def foretell(stack, settings=None, job=None, program=None, arguments=()):
    """What a job will take. With `job`, 'fill' or 'render', its `program` and `arguments`, from what this very stack took before, if it did.
    The settings name the pace, or it is the full one. For a program with the memory cuts `slower` tells the same of the sparing pace, if that takes
    less, as far as the settings leave the pace open."""
    places()
    floor(), burst(), beside()                                      # a file of the keeper that cannot be read refuses here, before anything waits
    settings = settings or {}
    known, cuts, own = planes_of(stack), bool(program) and has_cuts(program), {k for k, _ in _flat(settings)}
    paces = [{**settings, **{k: v for k, v in pace.items() if k not in own}} for pace in (PACES if cuts else PACES[:1])]
    paced = cuts and known[1] is not False and not twice(settings) and str(dict(_flat(settings)).get('STREHL_GPU_FOLD', '')).strip().lower() != 'off'
    first, *more = (_foretell(stack, its, job, program, arguments, known, cuts, paced) for its in paces)
    # The sparing pace stays on offer where it takes as much, for it never takes more. Only where the full one was measured on this very stack and the
    # sparing one was not, that asks for more room, and then there is none, as on main.
    return first._replace(slower=tuple(c for c in more if c.pace != first.pace and (c.private < first.private or paced and c.private == first.private)
                                       and (c.least or 0) <= (first.least or 0)))


def _foretell(stack, settings, job, program, arguments, known, cuts, paced):
    planes, short = known
    two, pace = twice(settings), pace_of(settings)
    short_ = short is not False                                     # not known: as if it had them, for that takes more
    private, used, minutes = _table(short_, two, paced, pace)
    kind = kind_of(job, program, settings, arguments) if job and program else None
    runs, others, proven, notes, odd = [], [], True, [], []
    gap = lambda r: _table(short_, two, paced, pace)[0] - _table(short_, two, paced, dict(zip(FULL, r['kind']['how'][1:])))[0]
    held = lambda r: r['private_gb'] + min(0., gap(r))              # what this pace takes at the least, by a run at another
    if kind:
        runs = [r for r in _rows(identity(stack)[:24] + '.jsonl', odd) if r['kind'] == kind]
    if cuts and kind:
        odd.clear()
        proven = any(not r.get('ended') and _akin(r, kind) for r in _rows('*.jsonl', odd))
        mine, all_ = _rows(identity(stack)[:24] + '.jsonl'), job == 'fill' or [str(a) for a in arguments] == PLAIN
        if all_:
            runs = [r for r in mine if r['kind'] == kind or _covers(r, kind)]
        others = [r for r in mine if _elsewise(r, kind) and (r['kind'] | {'how': kind['how']} == kind or all_ and _akin(r, kind, True))]
        # What another stack of the kind took may raise the table, and never lowers it. So may this one's, of a smaller place. And what another pace took: a
        # fuller one takes more by what the table puts between the two, and a leaner one less by no more than that.
        table = private
        private = max([private, *(r['private_gb'] + gap(r) + (0 if r.get('ended') else SPREAD) for r in [
            *(r for r in _rows('*.jsonl') if r.get('short') is short and _akin(r, kind, True)), *others])])
        if private > table and not runs:
            notes.append('Another run of this program raised that figure, of another stack, of a smaller place or at another pace')
    if odd:
        notes.append(f'{len(odd)} row{"s" if len(odd) > 1 else ""} of what jobs took {"say" if len(odd) > 1 else "says"} more than this PC has at all, and {"were" if len(odd) > 1 else "was"} passed over')
    if good := [r for r in runs if not r.get('ended')]:
        most = max([*(r['private_gb'] for r in good), *(held(r) for r in others if not r.get('ended'))])
        private = max(most + SPREAD, FLOOR) if cuts else max(most, min(max(most + SPREAD, FLOOR), private))     # an older program's table is of the greediest stack
        took = sorted(r['minutes'] for r in good)
        minutes = f'{took[0]:.1f}' + (f' to {took[-1]:.1f}' if took[-1] - took[0] >= .1 else '')
    private = max([private, *(r['private_gb'] for r in runs), *map(held, others)])      # one that was ended had come so far at least
    need, spare = asked(), asked('BENCH_SPARE_GB', 0)
    room, free = asked('BENCH_ROOM_GB') or need, asked('BENCH_FREE_GB') or need
    least = None if room or spare is not None else private + LEAST
    unseen = LEAST + burst()                                        # a start at once has looked on for no half hour
    named, room = room, room or private + (unseen if spare is None else spare)
    if not good and least is not None:                              # nobody measured this stack at this pace: the greediest that was seen, as ever. A build once took 7 GB
        most = MEASURED[short_, two][0]                             # more than the one before it, and one stack says little of another
        room, least = max(room, most + unseen), max(least, most + LEAST)
    under, dares, second = [], True, []
    for has, takes, name, words_, left in ((room, private, 'BENCH_ROOM_GB', 'take', LEAST if named else 0), (free or used, used, 'BENCH_FREE_GB', 'use', 0)):
        if has < takes + left:
            name = name if asked(name) else 'BENCH_NEED_GB'
            under.append(f'{name} says {has:g} GB, and this job is expected to {words_} {takes:.0f}{f', and {left:.0f} more have to stay' if left else ''}')
            dares, second = dares and 'anyway' in os.environ[name], [*second, f"{name}='{has:g} anyway'"]
    under = ' and '.join(under) + ('. With less, programs of others fail, or the job is ended on its way' if under else '')
    if not under and spare is not None and room - private < LEAST:
        under = f'BENCH_SPARE_GB leaves {room - private:g} GB to others, and under {LEAST:g} the job is ended'
    return Cost(planes, short, two, private, room, free or used + sum(LEFT), minutes, need, least, tuple(good), kind, under, dares,
                ' and '.join(dict.fromkeys(second)), pace, (), proven, tuple(notes))


def stepped(cost, first, room, asks):
    """In words, that a job starts at the sparing pace and not at the full one, which wants `asks` GB of room, and what that costs."""
    threads, ahead, workers = (cost.pace[k] for k in FULL)
    took = [float(v) for v in re.findall(r'[\d.]+', first.minutes)]
    more = dict.fromkeys(f'{max(.1, v * LONGER):.1f}' for v in (took[0], took[-1]))
    return (f'memory is short: this PC can promise {room:.0f} GB more, and at full pace it starts with {asks:.0f}. So it works at a sparing pace, {threads} '
            f'decoder threads, {ahead} MB read ahead, {workers} worker{"" if workers == "1" else "s"}, and is expected to take {cost.private:.0f}. No pixel changes. It takes about '
            f'{" to ".join(more)} minutes longer, by what one other stack showed' + ('' if cost.proven else '. Nobody has measured this program at this pace yet'))


def words(cost):
    """What will be read, and what it takes."""
    what = f'{cost.planes} planes' if cost.planes else 'how many planes nobody wrote down'
    what += {True: ', some with a shorter exposure too', False: '', None: ', nor whether some have a shorter exposure'}[cost.short]
    both = cost.said and not (asked('BENCH_ROOM_GB') and asked('BENCH_FREE_GB'))
    took = (f'This stack took up to {max(r["private_gb"] for r in cost.runs):.1f} GB of memory and {cost.minutes} minutes when it was read like '
            f'this before ({len(cost.runs)} time{"s" if len(cost.runs) > 1 else ""})' if cost.runs else
            f'That took up to {cost.private:.0f} GB of memory and {cost.minutes} minutes where it was measured')
    return (f'{what}{", every shot twice" if cost.twice else ""}. {took}' + (
        f'. BENCH_NEED_GB asks for {cost.said:g} GB of two things at once, what this PC can promise and what is free: BENCH_ROOM_GB and '
        'BENCH_FREE_GB name one each' if both else '') + ''.join(f'. {n}' for n in cost.notes) + (f'. BEWARE: {cost.under}' if cost.under else ''))


def window_gb(size, planes):
    """GB on the disk of a window `size` wide, a little too much rather than too little. At an edge of the picture it is less. The engine
    keeps 448 of its samples round the place, each two pixels wide, and begins at a multiple of 128; 29 bytes a sample and plane were
    MEASURED on twelve windows, 28.3 to 29.7."""
    return 29.5e-9 * planes * (size / 2 + 1000) ** 2


def shots(stack):
    return sum(p.suffix.lower() in SHOTS for p in pathlib.Path(stack).iterdir())
