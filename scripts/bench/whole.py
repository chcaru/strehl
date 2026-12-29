"""What a job that reads a whole stack will take: memory, time, and room for the window that it keeps. No call lives here.

A new window and a whole render have the engine read every shot once. `foretell` says beforehand what that takes, from what
the capture's own journal says and from what was MEASURED: of this stack, if such a job has read it before on this PC, else of
others. `pace.whole` waits for it, one such job at a time. `attend.Watch` measures it, and `learn` writes it down.
"""
import collections
import contextlib
import hashlib
import json
import os
import pathlib
import re

try:
    from . import closed
except ImportError:                                 # beside render.py, run as a script
    import closed

# The most that was MEASURED on 2026-12-24 and 26: 131 to 182 planes of four shots of 60 million pixels, on one PC with a card.
# One run each, so another may take more. The count of planes made no difference that could be seen.
# (planes with a shorter exposure too, every shot read twice): (GB of its own, GB of it in use at once, minutes)
MEASURED = {(False, False): (24., 8., '1 to 2'), (True, False): (34., 16., '1.5 to 3'),
            (False, True): (30., 13., '2 to 3'), (True, True): (40., 21., '2 to 4')}
LEFT = 10., 1.                              # GB of free memory under which a job is ended, and what is asked over that
# GB that the PC can still promise to others when the job has all of its own: BENCH_SPARE_GB names another figure. On a PC that has
# not been watched, the first. On one that was watched for half an hour, the second: under that the job is ended in any case.
# The first covers a leap of 8 GB that nobody has seen, and leaves 3 all the same. The second has as much more as others moved.
SPARE, LEAST = 11., 3.
FLOOR = 24.                                 # GB: the least that any whole stack took. A measured run may lower a forecast to that, never under
SPREAD = 2.                                 # GB between runs of one stack, MEASURED up to 1.8: experiments/agent-toolbox-build/whole-jobs-2
HEAVY = 1e9                                 # bytes of shots. A stack of less is a small job, as the made stack is
SHOTS = ('.arw', '.straw')

# How to work, not what to make, and it moves the memory. Other switches made no difference that could be seen, but for a second read.
HOW = ('STREHL_GPU_FOLD', 'STREHL_DECODE_THREADS', 'STREHL_READ_AHEAD_MB', 'STREHL_PYRAMID_WORKERS')

Cost = collections.namedtuple('Cost', 'planes short twice private room free minutes said least runs kind under dares second',
                              defaults=(None, (), None, '', True, ''))
Cost.__doc__ = """`planes` of the stack, None if nobody wrote it down; `short`: do some have a shorter exposure too, None if not known;
`twice`: is every shot read twice. `private`: GB of memory that the job makes its own at the peak. It starts when the PC can still
promise `room` GB and `free` GB are free. `minutes` in words. `said`: what BENCH_NEED_GB says, or None. `least`: the room that is
enough where nothing else took memory while it waited; None where somebody named the figure. `runs`: what was measured of this very
stack and kind of job. `kind`: the kind, None if nobody can say. `under`: in words, where a figure that somebody named is under the forecast; `dares`: he wrote
`anyway` behind it, and `second` is how that is written."""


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
    with contextlib.suppress(FileNotFoundError, NotADirectoryError):
        for its in os.scandir(real):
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


def measured(stack, kind):
    """The runs of this stack and kind that were written down: [{'private_gb', 'minutes', 'ended', ...}]."""
    name, out = identity(stack)[:24] + '.jsonl', []
    for folder in _folders():
        with contextlib.suppress(OSError):
            for row in (folder / name).read_text('utf-8', errors='replace').splitlines():
                with contextlib.suppress(ValueError, KeyError, TypeError):      # a row cut short is none
                    run = json.loads(row)
                    if run['kind'] == kind and 0 < float(run['private_gb']) < 1e4 and float(run['minutes']) >= 0:
                        out.append(run)
    return out


def learn(stack, kind, run):
    """Write down what a run took, for the next forecast. The file names the stack by its fingerprint, never by its folder. The folder is
    looked at once more: hours may have gone since the job began. Among shots nothing is written, and the figures are lost."""
    if folders := _folders():
        with contextlib.suppress(OSError, MemoryError, closed.Closed):
            apart(folders[0], 'the folder of the measured runs').mkdir(parents=True, exist_ok=True)
            with open(closed.safe(folders[0] / (identity(stack)[:24] + '.jsonl')), 'a', encoding='utf-8') as f:
                f.write(json.dumps({'kind': kind} | run) + '\n')


def foretell(stack, settings=None, job=None, program=None, arguments=()):
    """What a job will take. With `job`, 'fill' or 'render', its `program` and `arguments`, from what this very stack took before, if it did."""
    places()
    planes, short = planes_of(stack)
    two = twice(settings or {})
    private, used, minutes = MEASURED[short is not False, two]      # not known: as if it had them, for that takes more
    kind = kind_of(job, program, settings, arguments) if job and program else None
    runs = measured(stack, kind) if kind else []
    if good := [r for r in runs if not r.get('ended')]:
        most = max(r['private_gb'] for r in good)
        private = max(most, min(max(most + SPREAD, FLOOR), private))        # the table is of the greediest stack: no more than that, unless this is
        took = sorted(r['minutes'] for r in good)
        minutes = f'{took[0]:.1f}' + (f' to {took[-1]:.1f}' if took[-1] - took[0] >= .1 else '')
    private = max([private, *(r['private_gb'] for r in runs)])      # one that was ended had come so far at least
    need, spare = asked(), asked('BENCH_SPARE_GB', 0)
    room, free = asked('BENCH_ROOM_GB') or need, asked('BENCH_FREE_GB') or need
    least = None if room or spare is not None else private + LEAST
    room = room or private + (SPARE if spare is None else spare)
    under, dares, second = [], True, []
    for has, takes, name, words_ in ((room, private, 'BENCH_ROOM_GB', 'take'), (free or used, used, 'BENCH_FREE_GB', 'use')):
        if has < takes:
            name = name if asked(name) else 'BENCH_NEED_GB'
            under.append(f'{name} says {has:g} GB, and this job is expected to {words_} {takes:.0f}')
            dares, second = dares and 'anyway' in os.environ[name], [*second, f"{name}='{has:g} anyway'"]
    under = ' and '.join(under) + ('. With less, programs of others fail, or the job is ended on its way' if under else '')
    if not under and spare is not None and room - private < LEAST:
        under = f'BENCH_SPARE_GB leaves {room - private:g} GB to others, and under {LEAST:g} the job is ended'
    return Cost(planes, short, two, private, room, free or used + sum(LEFT), minutes, need, least, tuple(good), kind, under, dares,
                ' and '.join(dict.fromkeys(second)))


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
        'BENCH_FREE_GB name one each' if both else '') + (f'. BEWARE: {cost.under}' if cost.under else ''))


def window_gb(size, planes):
    """GB on the disk of a window `size` wide, a little too much rather than too little. At an edge of the picture it is less. The engine
    keeps 448 of its samples round the place, each two pixels wide, and begins at a multiple of 128; 29 bytes a sample and plane were
    MEASURED on twelve windows, 28.3 to 29.7."""
    return 29.5e-9 * planes * (size / 2 + 1000) ** 2


def shots(stack):
    return sum(p.suffix.lower() in SHOTS for p in pathlib.Path(stack).iterdir())
