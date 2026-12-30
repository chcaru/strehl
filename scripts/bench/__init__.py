"""The bench: open a photograph and make its picture; open one place of a focus stack and merge it again.

    from bench import stack, look, develop, window, fold
    S = stack('green-scarab')
    look([S, develop(S, {'shadows': 20})], at=(3100, 4700))
    w = window(stack, at=(x, y), size=800)
    a = fold(w, {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}, on='processor')

help() opens every call; README.md beside this file says how far a window is to be trusted. The work
is the engine's own (`strehl stack --keep-window`, `strehl window`); this file finds the program, turns
the picture upright and reads arrays.
"""
import collections
import contextlib
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')

from . import pins as _pins

_pins.ready()                                            # before anything that a Python might lack is loaded

import numpy as np
import psutil

from . import closed as _closed, pace as _pace, whole as _reads
from .attend import Watch as _Attended, attend
from .help import call, help, needs as _needs, which as _which
from . import given as _given
from .made import made_stack
from .rule import command as _rule_command, long as _rule_long, refusal as _rule_refusal, told as _told_of_rule
from .shelf import put, shelf, use              # from now on `bench.shelf` is the call; the module: see its page

__all__ = ['stack', 'stacks', 'stack_from', 'look', 'renders', 'field', 'develop', 'compose', 'panes', 'sheet', 'outline', 'crumbs', 'cover', 'peek', 'ask', 'offer', 'asks', 'questions',
           'window', 'refused', 'why',
            'written_by', 'along', 'lost', 'by_size', 'arms', 'drawing', 'price', 'texture', 'foreign', 'noise_in', 'seam', 'fold', 'finish', 'replay', 'blind', 'judge',
            'shelf', 'use', 'put', 'help', 'made_stack', 'studies', 'remake', 'through', 'attend', 'keep_recipe', 'run_recipe', 'clear_home',
           'first_look', 'lies_on', 'mix', 'pieces', 'stripes', 'fallen', 'nearer', 'new_edges', 'retouch', 'windows', 'sharpest']

# What the desktop renders a four-shot stack under. `window(switches=...)` adds to it.
RENDER = {
    'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off', 'STREHL_DEPTH_MAP': 'on',
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback',
    'STREHL_TONE_GROUND': 'key', 'STREHL_GROUND_REGION': 'robust', 'STREHL_PIXEL_SHIFT': 'remosaic',
    'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused', 'STREHL_RESTORE_GLINTS': 'carry',
}
# How hard to work, not what to make: no sample depends on these.
PACE = dict(_reads.FULL)                    # what a caller names stands above it: see `_own`
STAGES = ('gate', 'clamp', 'lift', 'pooled', 'haze', 'noise')
FORM = 3                                    # of a kept window on disk: the engine's own number
LEFT_OUT = 256                              # pixels at a cut edge that finish does not take: the engine's own number too


def _program(program):
    p = pathlib.Path(program or os.environ.get('BENCH_PROGRAM') or 'none given')
    if not p.is_file():
        raise FileNotFoundError(f'{p}: name the engine, program=... or BENCH_PROGRAM')
    return p


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _aloud(what):
    print('bench:', what, file=sys.stderr, flush=True)


def _environment(folder, switches):
    """This process's environment without a single STREHL_* name, then `switches`. The program's
    settings folder is an empty one under `folder`, so the owner's settings play no part."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
    for its in 'settings', 'cache':                         # the engine writes there, and either may be a link to somewhere else
        _closed.refuse(folder / its)
    env['LOCALAPPDATA'] = str(folder / 'settings')
    env['STREHL_CACHE_DIR'] = str(folder / 'cache')
    return env | switches | {'LOCALAPPDATA': env['LOCALAPPDATA']}


def _run(cmd, env, log, tell=None):
    """`tell` is asked twice a second for something to say about the log, until it gives None. Told to take a restoration from a
    file, the program must say that it did; all that it says of its restoration is printed then."""
    asked = _given.asked(env, cmd)
    _pace.clear(f'{pathlib.Path(str(cmd[0])).name} {cmd[1]}')
    with open(_closed.safe(log), 'w', encoding='utf-8') as f:
        with _pace.Started([str(c) for c in cmd], env=env, stdout=f, stderr=subprocess.STDOUT) as p:
            if isinstance(tell, _Watch):
                tell.pid = p.pid
            while (done := p.poll()) is None:
                try:
                    p.wait(.5 if tell else None)
                except subprocess.TimeoutExpired:
                    tell = tell(log)
    said = _closed.read(log).decode('utf-8', 'replace').replace('\r\n', '\n')
    if done:
        from .pace import too_old
        raise RuntimeError(f'{too_old(cmd[0], said)}{cmd[1]} ended with {done}; {log} says:\n{said[-3000:]}')
    if asked:
        for line in _given.lines(said):
            _aloud(f'the engine says {line}')
        if why := _given.refusal(asked, said, cmd[0]):
            raise RuntimeError(why)
    return said


def _warned(said):
    """What the engine warned of in its lines `said`, each once and in its own words, printed too. It writes WARNING:
    at a line's start or after the name of a step, and goes on in lines that are indented."""
    found = re.findall(r'^ *(?:\S.{0,15}?\s*: )?WARNING *: *(.*(?:\n {8,}(?!.*WARNING)\S.*)*)', said, re.M)
    out = list(dict.fromkeys(' '.join(told.split()) for told in found))
    for told in out:
        _aloud(f'the engine says WARNING: {told}')
    return out


@call
def window(stack, at=None, size=None, *, store=None, map=None, switches=None, turn=None, program=None, again=False):
    """Opens one place of a stack: every plane there, its noise, and what the merge made of it.

    When: This place looks painted, or too soft. Did the shots hold more than the picture shows?
    Changes: nothing of the photograph, and nothing beside the capture. It keeps a folder in the store; delete
        that, and the next call makes it again. A store inside a capture folder, or in what Strehl's desktop
        keeps, is refused. It never asks.
    Group: See
    Asked as: why does it look like this, painted, flat, waxy, smeared, plastic, plasticky, patch, halo, artefact,
        fault, dirty, collar, soft, which plane, which frame, which frames saw it, walk through the planes,
        open a kept window, a window that is kept already, a window folder on disk, window without the capture,
        through focus, placement, grain or noise, how much is real and how much is noise, speckle, texture
        lost, sharp in one plane, inspect, open a place, look closely, dark pit
    Arguments:
        stack (a folder of shots, or of a kept window): the capture, with the journal that the rig wrote beside it.
            Or the folder of a window that was kept before, the one with window.json in it: it is only read, no
            shot is needed, nothing is rendered, and what you fold goes into your store.
        at (x, y in pixels): the middle of the place, in the full-size picture standing upright. A kept window
            opens at its own place without it.
        size (pixels): the side of the square that you will judge, 800 without it. More is kept round it.
        store (a folder): where windows are kept and found again. Without one, BENCH_STORE.
        map (a warp map file): places the planes as an earlier render did; without one the engine places
            them itself.
        switches (engine switches, {name: value}): added to what the desktop renders with. Names of STREHL_ alone;
            one that has the engine write a file must name a new one, outside every capture.
        turn (quarter turns to the left): stands the file upright. 1 for a camera on its side, 0 for one
            held level; without it 1. A window does not remember it: say it again when you open one by its folder. A stack from
            arrays stands as its arrays do, 0.
        program (a built strehl): the engine. Without one, BENCH_PROGRAM.
        again (True or False): renders the stack once more though the window is kept, as when its finish.json is lost.
    Example:
        import numpy
        m = made_stack()                                 # a small beetle that a program drew
        x, y = m.places['pit']                           # a pit beside a bright mirror
        w = window(m.stack, at=(x, y), size=200, store=m.store)
        print(w)           # with what was refused on the way
        print(w.worst)     # sensor steps from the whole render. None here: so small a stack is kept whole
        k = w.numbers.index(m.sharp['pit'])              # the plane that is sharp there
        numpy.hstack([w.planes[k - 3], w.planes[k], w.planes[k + 3], w.whole])
    Gives: a window: .planes[k], .noise, .variance[k], .whole, .numbers, .worst, .where(i, j), .wide, .inner, .refused,
        .warnings, .why(x, y). help(w) says what each is.
        .warnings lists what the engine warned of in the fill, in its own words; they are printed too, each time the
        window is opened, and None says that nobody wrote them down.
        .refused lists what the engine refused in the fill, in sentences, such as groups of four shots; each time
        the window is opened they are printed too. There stands as well that no crop is covered by every plane, which the
        engine only warns of: at such an edge fewer planes were merged. An empty list says that none was seen; None, that nobody
        wrote it down, as for a window that was filled without this call. help('refused') says what is looked for.
        Light is in sensor steps above black, in the camera's own colours.
        Grain or noise? What is real stands at the same spot in planes[k] and planes[k + 1], where both are
        sharp: two shots do not share their noise. The root of variance[k] is how far noise alone strays.
    Costs: A NEW PLACE READS THE WHOLE STACK ONCE, as a whole render does, on the graphics card. It says so before it
        starts, with what it expects. The most that was seen, for 131 to 182 planes of 60 million pixels: about 34 GB of
        memory for a capture with shorter exposures too, 24 without them, 40 and 30 where STREHL_PYRAMID_PITS=two-reads
        has every shot read twice; one to four minutes. A place inside a window that is kept costs none of that: open the
        folder of the window. Ask for one place that is large enough, not for two.
        The window then lies on disk: about 30 bytes, times the planes, times (size / 2 + 1000) squared. For 131 planes
        that is 8 GB at size 800, for 182 it is 11, 17 at 1600 and 21 at 2000; less at an edge of the picture. Nobody deletes them: w.folder is
        where this one lies. A fill does not begin where the disk has less room than that and 3 GB more.
        The same call finds it again at once. A new build of the program, or any other switch,
        even one the engine does not know, is a new render and a new folder. If its files
        changed on disk it is refused, and the next call fills it again; one that you opened by its own folder is refused
        only, for the shots are not at hand: it never renders, and waits for nothing.
        A fill looks at the disk and at the memory first. What this very stack took before in a fill of this size by this program counts, but
        never less than 24 GB; else the figures above. This PC must be able to promise that to programs and 15 GB more, for the others that
        run. Or it looks on for half an hour: then 3 GB more are enough, and as much again as other programs took and gave back at the most in
        that time. So short of room it works at a sparing pace, with fewer shots in memory at once, and says so: no pixel changes, it takes
        about a seventh longer and 32 GB for 34. Only a program with the memory cuts of 2026-12-26 does. A pace that you name in switches= stays yours.
        And 19 to 32 GB must be free now. BENCH_ROOM_GB names another figure for what
        must be promised, BENCH_FREE_GB for what must be free, BENCH_SPARE_GB for the 15 and the 3; BENCH_NEED_GB still names both at once.
        A figure under what the job is expected to take, and 3 GB, is refused, but as BENCH_ROOM_GB='20 anyway'.
        Whoever keeps this PC may have written three things in the lock folder: the least room for any whole job (floor.txt), what must rest first
        (beside.txt), and another figure for the 12 GB of a burst that nobody saw (burst.txt).
        A PC that never has so much is refused at once. At its end one line says what it took: attend(job) gives up the wait after some
        hours, and hands you that line's figures. A fill is ended, in words, when
        this PC can promise less than 3 GB more, when less than 10 GB are free, or after 15 minutes. It looks twice a second, so beside a
        large build of something else, which leaps higher than in the half hour before, a program may still fail: open no new place then.
        Where BENCH_LOCKS names the lock folder of this PC, it waits until it has the PC to itself: one such job at a time,
        and no small one beside it. The wait has no end of its own. Two of you who ask for the same place at the same time get one fill, if
        the store, the program, the size, the switches, the map and the turn are the same too. Without that name it takes no lock
        and says so: it waits for another job that reads a whole stack, for two of them never run at once on this PC, then looks at the
        memory, for half an hour where that may help, and refuses where it is too short. With that name, inside your
        own `with render.held('what'):`, it refuses, for that is a small job's turn: open the window before it, or use
        `with render.whole('what', the folder of the shots):`. Where you hold a lock by hand, or the
        program that started yours holds one, it refuses at once: give that lock back before the call. See python scripts/bench queue. A window that is kept needs none of this,
        and shots of less than 1 GB in all, as the made stack's, are a small job that asks for 2 GB and says nothing.
    Cannot: say why a whole place looks as it does: why(w, x, y) tells one pixel, and fold leaves one part out after
        another. Warn of a switch that the engine does not know: it is passed on, does nothing, and .refused
        does not name it. The names stand in crates/strehl-cli/src/switches.toml. A place
        nearer to the picture's edge than half its size is refused: move it, or make it smaller. A stack of one
        shot a plane needs switches={'STREHL_PIXEL_SHIFT': 'off'}.
    Near: fold, why, along, lost, refused, look, attend
    """
    if (pathlib.Path(stack) / 'window.json').is_file():
        given = [k + '=' for k, v in (('map', map), ('switches', switches), ('again', again)) if v]
        if given:
            raise ValueError(f'{stack} is a window that is kept already, and {", ".join(given)} would need a new fill: name '
                             'the folder of the shots for that. fold(w, w.recipe | {name: value}) merges a kept window under one more switch')
        if at is None and size:
            raise ValueError('size= is a square round a place: give at=(x, y) too, or neither for all that this window shows')
        return _from_disk(pathlib.Path(stack).resolve(), at, size, store, turn, program)
    size, turn = size or 800, 1 if turn is None else turn
    if at is None:
        raise TypeError("window: missing 'at'. Say x, y of the place, in the full-size picture standing upright. Only the "
                        'folder of a kept window opens without it. Its page: help(window), or python scripts/bench window')
    program, store = _needs(program, store)
    stack = pathlib.Path(stack).resolve()
    x, y = (int(round(v)) for v in at)
    place = [x - size // 2, y - size // 2, size, size]
    if min(place) < 0:
        raise ValueError(f'a window of {size} round {x}, {y} reaches outside the picture')
    _where(store, switches)
    given, switches = switches, RENDER | (switches or {})
    files = [(p.name, p.stat().st_size, p.stat().st_mtime_ns)
             for p in sorted(stack.iterdir()) if p.is_file()]
    def held():                                             # by what they hold, not by their paths
        return [_closed.sha(program), _closed.sha(map) if map else None, _reads.named(switches)]
    try:
        (build, placed, names), shots_were = held(), _reads.shots_as_they_are(stack)
    except PermissionError as why:
        raise RuntimeError(f'{why.filename or program} cannot be read now: {why}. The window may be kept already, so nothing was filled. Call again') from None
    own = _own(switches)                                    # how hard to work changes no pixel, so it makes no other window
    asked = json.dumps([build, str(stack), files, place, turn, {k: v for k, v in switches.items() if k not in PACE}, placed] + ([names] if names else []))
    note = store / 'asked' / (_sha(asked.encode())[:24] + '.json')
    def kept_one():
        known = None if again else _noted(note)
        if known and (store / known['kept']).is_dir():
            try:
                return _placed(Window(store / known['kept'], program, store, turn), place, note, opened=True)
            except Damaged as why:
                _aloud(f'the kept window is damaged and is filled again: {why}')
        return None
    if w := kept_one():
        return w
    shots, what = sum(f[1] for f in files), f'a window at {x}, {y}'
    def fill(disk, watch=None):
        if (held(), _reads.shots_as_they_are(stack)) != ([build, placed, names], shots_were):       # else a new build's window lies under the old one's name
            raise RuntimeError('the program, the map, a shot or a file that a switch names was changed while this call waited. '
                               'Nothing was filled. Call again')
        _where(store, given)                                # the wait may have been long
        taken = _pace.chosen()                              # of this fill, or of the whole job that it is a part of
        return _fill(stack, program, store, place, turn, map, switches | PACE | (taken.pace if taken else {}) | own, disk, note, watch)
    if shots <= HEAVY:
        need = _reads.asked() or 2.
        _pace.look_first(need)
        with _pace.held(what, need, 'BENCH_NEED_GB'):       # its first fold, which measures it, comes in the same turn
            return kept_one() or fill(min(shots, 10e9 * max(1, (size / 800) ** 2)))
    cost = _reads.foretell(stack, switches | own, 'fill', program, (size,))
    disk = _reads.window_gb(size, cost.planes or _reads.shots(stack)) * 1e9
    room = disk + 3e9                                       # beside it lie the picture and its master for that long
    _aloud(f'this place is new, so the whole stack is read once: {_reads.words(cost)}. The window will lie in {store}, about '
           f'{disk / 1e9:.0f} GB')
    _disk_for(store, room)                                  # before it stops everybody else, and again when its turn has come
    began = _changed(note)
    with _pace.whole(what, cost, 'BENCH_ROOM_GB or BENCH_FREE_GB', ready=lambda: _changed(note) != began) as turned:
        if turned:
            if w := kept_one():
                return w
            with _Watch(what, _aloud, stack, _reads.kind_of('fill', program, switches | (_pace.chosen() or cost).pace | own, (size,))) as watch:
                return fill(room, watch)
    with _pace.held(what, 2., 'BENCH_NEED_GB'):             # somebody else kept it while this one waited
        w = kept_one()
    return w or window(stack, at, size, store=store, map=map, switches=switches, turn=turn, program=program, again=again)


HEAVY = _reads.HEAVY


def _own(switches):
    """The pace that a caller named, by a switch or by a figure of his own in PACE."""
    return {k: v for k, v in PACE.items() if v != _reads.FULL[k]} | {k: str(v) for k, v in switches.items() if k in PACE}


def _where(store, switches=None):
    """Refuse a store that lies among shots or holds a folder of them, and a switch that would have the engine write there."""
    _reads.apart(store, 'store=')
    _closed.refuse(pathlib.Path(store) / 'asked')           # it may be a link to somewhere else
    _closed.switches(switches)


def _changed(file):
    try:
        return file.stat().st_mtime_ns
    except OSError:
        return None


class _Watch(_Attended):
    """Looks at a fill while it runs, as `tell` of `_run`: what it took, and an end to it before the PC runs short."""

    pid = None                                              # of the engine: `_run` says it

    def __call__(self, log):
        its, self.log = [], log
        with contextlib.suppress(psutil.Error):
            p = psutil.Process(self.pid)
            its = [p, *p.children(recursive=True)]
        if why := super().__call__(its):                    # it keeps everybody else from the PC
            raise RuntimeError(f'the fill was ended: {why}. No window is kept. See what else runs, and call again')
        return self


def _disk_for(store, need):
    free = shutil.disk_usage(store).free
    if free < need:
        raise OSError(f'{store} has too little room: {free / 1e9:.1f} GB are free, and this place may take {need / 1e9:.1f}. '
                      'Nothing was started. Delete windows that nobody needs, or name another store')


def _fill(stack, program, store, place, turn, map, switches, need, note, watch=None):
    _disk_for(store, need)
    halves = set(store.glob('*.part-*'))                 # of others, who fill now
    work = pathlib.Path(tempfile.mkdtemp(prefix='fill-', dir=store))
    log = store / f'{work.name}.log'                    # one of its own: two fills at once would read each other's
    try:
        paths = {}
        if map:
            shutil.copyfile(map, work / 'map.txt')
            paths = {'STREHL_WARPMAP': str(work / 'map.txt')}
        said = _run([program, 'stack', stack, '--merge', 'pyramid', '--srgb',
                     '--out', work / 'photo.tiff', '--linear-master', work / 'master.tiff',
                     '--keep-window', ','.join(str(v) for v in place + [turn % 4]),
                     '--window-store', store],
                    _environment(work, switches | paths), log, *([watch] if watch else []))
        line = next(s for s in said.splitlines() if s.startswith('kept window     : '))
        kept = pathlib.Path(line.split(': ', 1)[1].rsplit(' (', 1)[0])
        try:
            record = work / 'photo.four-shot-groups.json'
            groups = json.loads(_closed.read(record))['groups'] if record.is_file() else []
            _write(kept / 'fill.json', {'refused': _refused(said, groups), 'warnings': _warned(said), 'stack': str(stack), 'short': _reads.planes_of(stack)[1]}
                   | ({'took': watch.seen()} if watch else {}))
            _write(note, {'kept': kept.name, 'stack': str(stack), 'place': place})
        except (OSError, MemoryError, _closed.Closed) as why:
            raise RuntimeError(f'the window is filled and lies whole in {kept}, but the note that finds it again could not be written: '
                               f'{type(why).__name__}: {why}. Nothing of it was deleted. window({str(kept)!r}) opens it, and fills nothing') from None
        for old in sorted(store.glob('*/window.json')):
            form = _form(old)
            if form is not None and form != FORM:
                _aloud(_left_over(old.parent, form))
    except BaseException as why:
        with contextlib.suppress(OSError, MemoryError):     # what it cannot see stays, and the first error is the one that is told
            for half in set(store.glob('*.part-*')) - halves:       # an engine that was ended by force takes its half window not away
                pid = half.name.rsplit('-', 1)[1]
                if pid.isdigit() and not psutil.pid_exists(int(pid)):
                    _closed.discard(half)
        if not isinstance(why, RuntimeError):
            raise
        raise RuntimeError(str(why).replace(str(log), str(store / 'last-fill.log'))) from None
    finally:
        _closed.discard(work)
        with contextlib.suppress(OSError):              # somebody reads the last one now, or an ended engine still holds this one
            if _closed.may(log) and _closed.may(store / 'last-fill.log'):
                _closed.patiently(lambda: log.replace(store / 'last-fill.log'))
    return _placed(Window(kept, program, store, turn), place, note)


def _from_disk(folder, at, size, store, turn, program):
    """A window that lies in a folder of its own, whoever filled it. The folder is read; folds go to `store`."""
    size = size or 800
    store, program = store or os.environ.get('BENCH_STORE'), program or os.environ.get('BENCH_PROGRAM')
    if not store or not pathlib.Path(store).is_dir():
        raise FileNotFoundError(f'the folder for what you fold ({store or "none given"}): store=... or BENCH_STORE')
    _where(store)
    turn = _arrays.turn_of(folder, turn)
    w = Window(folder, program, store, turn)
    shots = _reads.kept(folder).get('stack')
    if at is not None:
        x, y = (int(round(v)) for v in at)
        place, picture = [x - size // 2, y - size // 2, size, size], w._size[::-1] if w.turn % 2 else w._size
        a, b, wide, high = _upright(w._rect, w._size, w.turn)
        if not (a <= place[0] and b <= place[1] and x - size // 2 + size <= a + wide and y - size // 2 + size <= b + high):
            raise ValueError(f'{size} pixels round {x}, {y} are not all in this window. It keeps x {a} to {a + wide} and '
                             f'y {b} to {b + high}: move the place, or give a smaller size=')
        w = Window(folder, program, store, turn, list(_upright(place, picture, -w.turn)))
    w.stack = shots
    for told in (*(w.refused or ()), *(f'in the fill the engine said WARNING: {t}' for t in w.warnings or ())):
        _aloud(told)
    if program and pathlib.Path(program).is_file() and not _closed.sha(program).startswith(w.build[:12]):
        _aloud(f"another build filled this window: fold, finish and why want filled_by='{w.build[:12]}', for a look only")
    return w


def _write(path, what):
    from .photograph import write
    write(path, what)


def _noted(note):
    """What a note says of a window; None where there is none, or one that was cut short: then the place is filled again. One that cannot
    be read now is no such note: the window that it names may be there, and to fill it once more takes the PC for half an hour."""
    try:
        known = json.loads(_closed.read(note))
        return known if {'kept', 'stack'} <= set(known) else None
    except (FileNotFoundError, NotADirectoryError, ValueError, TypeError):
        return None
    except OSError as why:
        raise RuntimeError(f'the note of this window, {note}, cannot be read now: {why}. The window may be kept already, so nothing was filled. '
                           'Call again. To have the place filled anew, delete that note') from None


def _form(file):
    """The form of the window whose list is `file`; None where nobody can read it."""
    try:
        return json.loads(file.read_bytes()).get('form', 1)
    except (OSError, ValueError, AttributeError):
        return None


def _left_over(folder, form):
    size = sum(f.stat().st_size for f in folder.iterdir() if f.is_file()) / 1e9
    return (f'{folder} is a window of {"an older" if form < FORM else "a newer"} form, {form}, and this bench '
            f'reads form {FORM}. window(...) fills a new one and leaves this: it still lies there with '
            f'{size:.1f} GB. Delete it if nobody needs it')


@call
def refused(w):
    """Lists what the engine refused, or did another way than asked, when a window was filled.

    When: May I trust this window? Did something go wrong on the way that nobody told me?
    Changes: nothing. It never asks.
    Group: Beside the calls
    Asked as: may I trust it, warnings, errors, went wrong, silently, fell back, fallback, groups refused, group of four
        shots, planes not placed, unplaced, lost card, processor instead of card, not applied, log
    Arguments:
        w (a window): what `window` gave.
    Example:
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['pit'], size=200, store=m.store)
        print(refused(w))                                # one here: too little is sharp to restore the picture
        w.whole
    Gives: a list of sentences, the same as w.refused. An empty list: none of the things below was seen. None: nobody
        wrote it down, as for a window that was filled without `window`.
        It looks for: groups of four shots refused, and what became of them; planes that could not be placed,
        or were not laid on each other; no crop that every plane covers; short exposures given up, or standing
        as one shot; the card lost on the way; a merge on the processor; any step that says NOT APPLIED. The
        restoration may be such a step: it comes after the merge, so the window's own light is the same without it.
        It does not speak of the small merge that comes first, to measure the lens's colour.
        print(w) and why(w, x, y) tell the same sentences, and `window` prints them whenever it opens the window.
    Costs: nothing: it was read when the window was opened.
    Cannot: know what the check of a capture found, such as planes that moved or steps of the light; nor how far
        off the planes are placed; nor what a step after the merge did, unless it says NOT APPLIED; nor that a
        switch has a name which the engine does not know. last-fill.log in the store is all that the engine said in the last fill.
    Near: window, why, fold
    """
    return w.refused


def _refused(said, groups):
    """What the engine refused while it filled a window, or did another way than asked: sentences, out of
    its log and its record of the four-shot groups. A fill first merges some of the planes to measure the
    lens's colour, and says the same lines of that pass: only what it says of the merge itself counts."""
    out = []
    lens = [m.start() for m in re.finditer(r'^CA refinement\s*: (?:measured|NOT APPLIED|REUSED|KEPT)', said,
                                           re.M)]
    whole, said = said, said[lens[-1]:] if lens else said

    def last(pattern):                                  # a pass that was begun again says its lines again
        return (list(re.finditer(pattern, said, re.M)) or [None])[-1]

    poor = [g for g in groups if g['reason'] or g['verdict'] != 'assembled']
    if poor:
        ways = collections.Counter('folded as one shot' if g['verdict'] == 'one shot' else
                                   'rebuilt from where the shots landed' if g['verdict'] == 'rebuilt' else
                                   g['verdict'] for g in poor)
        out.append(f'{len(poor)} of {len(groups)} four-shot groups were refused and '
                   + ', '.join(f'{n} {way}' for way, n in ways.items())
                   + f'; the first because: {poor[0]["reason"] or "not told"}')
    laid = last(r'^alignment\s*: (?:ON .*?(\d+) placed / (\d+) refused|((?:REFUSED|OFF|off)\b.*))')
    if not laid:
        out.append('whether every plane was placed is not known: the engine did not say')
    elif laid[3]:
        refused = re.search(r'^alignment\s*: (REFUSED\b.*)', whole, re.M)          # said once, with its reason
        out.append(f'the planes were not laid on each other: {(refused or laid)[1 if refused else 3]}')
    else:
        if int(laid[2]):
            out.append(f'{laid[2]} of {int(laid[1]) + int(laid[2])} planes could not be placed and are not '
                       'in the merge')
        # "held-out err : NOT MEASURED" stands in every render that solves on what is in focus: no refusal.
        if last(r'this solve could not certify itself'):
            out.append('how well the planes were placed is not known: the solve could not certify itself')
        cover = last(r'^\s*coverage\s*: WARNING -- (.*)')
        if cover:
            out.append(f'no crop is covered by every plane: {cover[1]}')
    card = last(r'^gpu fold\s*: (.*)')
    if not card:
        out.append('whether the card folded is not known: the engine did not say')
    elif not card[1].startswith('ON'):
        out.append(f'the card did not fold, the processor did: {card[1]}')
    elif last(r'again on the CPU fold'):
        out.append('the card was lost on the way, and the pass was begun again on the processor')
    short = last(r'^highlights\s*: \d+ planes fused \(.*?(\d+) with a demoted highlight group'
                 r'.*?(\d+) the base exposure alone')
    if short and int(short[1]):
        out.append(f'at {short[1]} planes the short exposures of a group stood as one shot, its first')
    if short and int(short[2]):
        out.append(f'at {short[2]} planes the short exposures were given up, and what is burnt out there stays so')
    # A step that was asked for and not done says so in these words. The second line of a report has no name.
    name = None
    for line in said.splitlines():
        named = re.match(r'(\S.{0,15}?)\s*: ', line)
        name = named[1] if named else name
        if 'NOT APPLIED' in line and name:
            words = line.split('NOT APPLIED', 1)[1].strip(' -')
            told = f'{name} was not applied: {words or "no reason given"}'
            out += [told] if told not in out else []
    return out


def _placed(w, place, note, opened=False):
    """`w` at an upright place: two places near each other share what was kept. How far its fold is
    from the whole render there is measured once and written in the note. A window that is the whole
    picture has nothing cut off, so an even fold says nothing about windows: `worst` is None then."""
    size = w._size[::-1] if w.turn % 2 else w._size
    w._place = list(_upright(place, size, -w.turn))
    w._note = note
    known = _noted(note)
    w.stack = pathlib.Path(known['stack'])
    if 'worst' not in known:
        known['worst'] = float(np.abs(fold(w).light - w.whole).max())
        _write(note, known)
    w.worst = known['worst']
    if w.worst <= 1 and w.is_whole:
        w.worst = None
    for told in w.refused or ():
        _aloud(told)
    if opened:                                                      # a fill has just printed them
        for told in w.warnings or ():
            _aloud(f'in the fill the engine said WARNING: {told}')
    if w.worst is not None and not w.worst <= 1:
        _aloud(f'this window is up to {w.worst:.1f} DN from the whole render at the place')
    return w


class Damaged(ValueError):
    """A kept window that is not as it was kept. `window` fills it again."""


class NotTold(ValueError):
    """A question about the clamp that a fold cannot answer."""


class Window:
    """A place of a stack, opened. Rows and columns [i, j] of every array are the place's, upright. `numbers`
    says which plane of the stack planes[k] is; `sizes` the sizes of detail that the merge works in, in
    pixels; `recipe` the engine switches it was filled under; `worst` the largest distance between its merge
    and the whole render's, in sensor steps (DN), None where nobody measured it or where `is_whole`: what was
    kept is then the whole picture, nothing was cut off, and a distance of 0 would prove nothing. `refused`
    lists what the engine refused in the fill, None where nobody wrote it down; `warnings` what it warned of.
    `marks` is empty for a camera's stack, and says so where the planes came from arrays. `stack` is the folder of its shots, None where nobody wrote it down. `build` is the program that filled it, `program` the one that folds it, `turn` the quarter turns
    that stand it upright, `folder` and `store` where it lies, `frames` and `about` the engine's own notes."""

    _note = None                    # the store's note that finds this window
    _told = _told_for = None        # the fold that `why` reads, and what was asked for
    stack = None                    # the folder of its shots: `window` finds it

    def __init__(self, folder, program=None, store=None, turn=1, place=None):
        self.folder = pathlib.Path(folder)
        self.program, self.turn = program, turn % 4
        self.store = pathlib.Path(store or self.folder.parent)
        self.about = self._list()
        self._rect = [2 * v for v in self.about['rect']]            # lying, master pixels
        self._size = [2 * v for v in self.about['grid']]
        self._place = place or self.about['place']                  # lying, master pixels
        self.frames = self.about['frames']
        self.numbers = [f['plane'] for f in self.frames]
        self.sizes = [2 << k for k in range(len(self.about['thresholds']) + 1)]
        self.recipe = dict(self.about['recipe'])
        self.build = self.about['build']                            # that filled it
        self.worst = None                                           # DN; `window` measures it
        self.is_whole = self._rect == [0, 0, *self._size]           # nothing was cut off
        # What the engine refused on the way, in sentences. None: nobody has written it down.
        fill = self.folder / 'fill.json'
        fill = json.loads(fill.read_text()) if fill.is_file() else {}
        self.refused, self.warnings = fill.get('refused'), fill.get('warnings')
        self.marks = _arrays.marks(self)

    def __repr__(self):
        h, w = self.shape
        trust = (f'Up to {self.worst:.2f} DN from the whole render there' if self.worst is not None else
                 'What was kept is the whole picture: nothing was cut off, which shows nothing about windows' if self.is_whole
                 else 'Not compared with the whole render')
        lines = [f'{len(self.frames)} planes at {self.where(0, 0)}, {w} x {h} pixels. {trust}.']
        return '\n'.join(lines + (_arrays.told(self) if self.marks else self._told_of_the_fill()))

    def _told_of_the_fill(self):
        warned = [f'In the fill the engine warned: {told}' for told in self.warnings or ()]
        if self.refused is None:
            return ['What the engine refused when this window was filled is not known.'] + warned
        return ([f'In the fill, {told}.' for told in self.refused] or [
            "Nothing that help('refused') looks for was seen in the fill."]) + warned

    @property
    def wide(self):
        """The same window with its border: everything that was kept. A cut edge spoils what lies
        near it, the more the brighter the picture beyond the cut. Trust a place 896 px from a cut
        edge to 0.13 DN; at 384 px it can be 9 DN off. The picture's own edge is no cut."""
        w = Window(self.folder, self.program, self.store, self.turn, self._rect)
        w._note, w.stack = self._note, self.stack
        return w

    @property
    def inner(self):
        """All that `finish` takes of what was kept: the window with its border, less 256 px at each cut edge. The picture's own edge is no cut."""
        w, (x, y, a, b), (W, H) = self.wide, self._rect, self._size
        left, top, right, low = LEFT_OUT * bool(x), LEFT_OUT * bool(y), LEFT_OUT * (x + a < W), LEFT_OUT * (y + b < H)
        if min(a - left - right, b - top - low) < 2:
            raise ValueError(f'nothing is left of this window {LEFT_OUT} px from its cut edges: {a} x {b} px were kept')
        w._place = [x + left, y + top, a - left - right, b - top - low]
        return w

    @property
    def shape(self):
        """Rows and columns of the place, upright."""
        w, h = self._place[2:]
        return (w, h) if self.turn % 2 else (h, w)

    def where(self, i, j):
        """The address (x, y) of row i, column j in the full-size upright picture."""
        x, y, w, h = _upright(self._place, self._size, self.turn)
        return int(x + j), int(y + i)

    @property
    def planes(self):
        """planes[k]: placed plane k as the merge takes it, float32 [i, j, red green blue], DN."""
        return _Lazy(len(self.frames), lambda k: self._stand(_picture(self, self._read(k)[:-1])), self)

    @property
    def variance(self):
        """variance[k]: the noise variance the merge reckons with there, DN squared, [i, j]."""
        return _Lazy(len(self.frames), lambda k: self._stand(_spread(self._read(k)[-1])), self)

    def _both(self, k):
        """planes[k] and variance[k], read once."""
        data = self._read(k)
        return self._stand(_picture(self, data[:-1])), self._stand(_spread(data[-1]))

    @property
    def noise(self):
        """[plane, size of detail]: the share of a pixel's noise power left at each size, as
        measured for that plane; NaN where white noise stands in."""
        n = len(self.about['thresholds'])
        return np.array([(f['beta'] + [np.nan] * n)[:n] for f in self.frames], np.float32)

    @property
    def whole(self):
        """The whole render's merge there, before the glint layer and the restoration."""
        _, _, w, h = self.about['rect']
        data = (self.folder / 'whole.f32').read_bytes()
        self._same(data, self.about['whole_sha256'], 'whole.f32')
        flat = np.frombuffer(data, '<f4').reshape(-1, h, w)
        return self._stand(_picture(self, flat))

    def why(self, x, y, recipe=None, *, filled_by=None):
        """Why the merge made the pixel at (x, y) of the upright picture what it is, in words: the same as
        why(w, x, y, recipe), whose page is help('why')."""
        from .why import why
        return why(self, x, y, recipe, filled_by=filled_by)

    def _list(self):
        """window.json, if it is as it was kept and planes.bin is as long as it says."""
        form = _form(self.folder / 'window.json')
        if form is not None and form != FORM:
            raise Damaged(_left_over(self.folder, form))
        try:
            text = (self.folder / 'window.json').read_bytes()
            kept_as = (self.folder / 'window.sha256').read_text().strip()
            long = (self.folder / 'planes.bin').stat().st_size
        except FileNotFoundError as why:
            raise Damaged(f'{self.folder} is no whole window: {why.filename} is missing') from None
        self._same(text, kept_as, 'window.json')
        about = json.loads(text)
        _arrays.sound(about, self.folder)
        n = about['rect'][2] * about['rect'][3]
        ends = {f['plane']: f['blocks'][-1][0] + _packed(n, f['blocks'][-1][1]) for f in about['frames']}
        if long > max(ends.values()):
            raise Damaged(f'{self.folder / "planes.bin"} is longer than what was kept: it holds {long} bytes and '
                          f'should hold {max(ends.values())}')
        lost = [plane for plane, end in ends.items() if end > long]
        if lost:
            raise Damaged(f'{self.folder / "planes.bin"} holds {long} bytes and should hold '
                          f'{max(ends.values())}: {len(lost)} of {len(ends)} planes are cut off, from '
                          f'plane {lost[0]} on')
        return about

    def _read(self, k):
        _, _, w, h = self.about['rect']
        n, out = w * h, []
        with open(self.folder / 'planes.bin', 'rb') as f:
            for at, listed, sha in self.frames[k]['blocks']:
                f.seek(at)
                data = f.read(_packed(n, listed))
                self._same(data, sha, f'plane {self.numbers[k]}')
                if listed > n:
                    p = np.frombuffer(data, '<f4')
                else:
                    p = np.frombuffer(data, '<u2', n).astype(np.float32)
                    places = np.frombuffer(data, '<u4', listed, 2 * n)
                    p[places] = np.frombuffer(data, '<f4', listed, 2 * n + 4 * listed)
                out.append(p.reshape(h, w))
        return np.array(out)

    def _same(self, data, sha, what):
        if _sha(data) != sha:
            again = _arrays.again(self) or ('The same call of window(...) fills it again' if self._note else
                     'It was opened by its folder, so nothing fills it again: window(the folder of the shots, at=...) does')
            self._forget()
            raise Damaged(f'{what} is not as it was kept: {self.folder} has changed on disk. {again}')

    def _forget(self):
        """Take this window's note away, so that `window` asks the engine, which looks at every plane
        and fills a damaged one again."""
        if self._note and _closed.may(self._note):
            self._note.unlink(missing_ok=True)

    def _stand(self, a, corner=(0, 0)):
        """`a`, over the kept rectangle from `corner` on, lying: the place of it, upright."""
        x, y = (self._place[q] - self._rect[q] - corner[q] for q in (0, 1))
        w, h = self._place[2:]
        if x < 0 or y < 0:
            raise ValueError('the place reaches past what was folded')
        return np.rot90(a[y:y + h, x:x + w], self.turn)


def _packed(n, listed):
    """The bytes of a block of `n` samples, `listed` of them kept apart; more than n: all as floats."""
    return 4 * n if listed > n else 2 * n + 8 * listed


class _Lazy:
    def __init__(self, n, get, window):
        self._n, self._get, self.window = n, get, window

    def __len__(self):
        return self._n

    def __getitem__(self, k):
        return self._get(range(self._n)[k])


def _upright(rect, size, turn):
    """A rectangle (x, y, w, h) of the lying file as it lies in the picture turned upright."""
    (x, y, w, h), (width, height) = rect, size
    return [(x, y, w, h), (y, width - x - w, h, w), (width - x - w, height - y - h, w, h),
            (height - y - h, x, h, w)][turn % 4]


def _spread(a):
    """A sample of the merge's grid over the 2 x 2 pixels it stands for."""
    return a.repeat(2, 0).repeat(2, 1)


def _picture(w, planes):
    """Merged or placed site planes as one picture: colour, or for a stack of single shots the
    mosaic, which has one colour a pixel and so no third axis."""
    sites, (n, h, wide) = w.about['sites'], planes.shape
    if n == 4:
        out = np.empty((2 * h, 2 * wide), np.float32)
        for p, (dx, dy, _) in zip(planes, sites):
            out[dy::2, dx::2] = p
        return out
    out = np.empty((2 * h, 2 * wide, 3), np.float32)
    for p, (dx, dy, c) in zip(planes, sites):
        out[dy::2, dx::2, c] = p
    return out


class Folded:
    """One fold of a window. `light`: the merge there, before the glint layer and the restoration,
    [i, j, red green blue]. `chosen[k]`: 1 where size k chooses planes, 0 where it averages all;
    None without the gate.
    From the processor also `winner[k]`, the plane of the stack with the most weight at size k (-1:
    none had any), and `sure[k]`, its share of the weight. `w.sizes[k]` is size k in pixels. After
    on='both', `equal` says whether card and processor gave the same bits. `same_build` is False
    where another build filled the window: for a look only. `about` has the rest, `said` the
    program's own lines, `warnings` what it warned of. `numbers` lists the planes of the stack that were merged.
    Of a merge with `inside=`: `near`, a row for each place with its planes and `.cut`, the sides at which something goes on past its edge; `laid`, the mask that was used; `before`, the light it was laid into;
    `spared`, the small lights of another depth that kept the light from before; `dimmed`, those that stand lower now, each with x, y, colour, before, after, plane, shot
    (how high it stands there) and sure; `others`, how many more fell that no plane shows; `taken`, how many squares of 16 px lost drawing where you named the planes.
    `rule` is the mark of a rule, None without one:
    its text, its arrays by their hashes, the placebo, and under 'did' what it did, in shares of 1.

    What the merge's last step, the clamp, did: `written_by`, `moved` and `clamped_to`. A value under
    every plane or over every plane is no fault by itself, and who wrote it proves none: in 800 x 800
    pixels of a beetle the lower clamp wrote half of all values, and the sum lay 46 DN under every plane
    at the median. Look at `moved` too, and compare with skin that is good."""

    WRITERS = ('the weights', 'the average of all', 'the lower clamp', 'the upper clamp')
    _plain = _writers = _to = None
    _twice = False                          # STREHL_PYRAMID_PITS=two-reads
    _hull = 'input-range'                   # STREHL_HULL: where the merge clamps
    numbers = _of = rule = None
    near = laid = before = _whose = None        # of a merge with inside=: near.py
    spared = dimmed = _took = ()                # what inside= gave back, and what it dimmed
    others = taken = 0
    _how = _filled = ''

    @property
    def _merged(self):
        """What was merged and how, in words: for a print and for the foot of a sheet."""
        return self._whose or ('merge of ' + (f'planes {_spans(self.numbers)} alone, {len(self.numbers)} of the {self._of} that the window holds'
                if len(self.numbers) < self._of else f'all {self._of} planes') + self._how)

    @property
    def _source(self):
        return self._merged + self._filled

    def __repr__(self):
        h, w = self.light.shape[:2]
        lines = [f'A {self._source}: {w} x {h} pixels, before the glint layer, the restoration and the tone.']
        lines += [] if self.same_build else ['For a look only: another build filled the window.']
        return '\n'.join(lines + list(self._took) + _told_of_rule(self.rule) + [f'WARNING: {t}' for t in self.warnings])

    def _open(self):
        """The same fold without its clamp. The first asking folds; then it is kept."""
        if self.near:
            raise NotTold('what the clamp did is not known of a merge that was laid together with inside=: ask it of the whole merge')
        if self._plain is None:
            raise NotTold('what the clamp did is known of a whole merge, and this one was folded with a part left out')
        if self._twice:
            raise NotTold('what the clamp did is not known under STREHL_PYRAMID_PITS=two-reads: the engine folds no two reads without '
                          'their clamp. Ask it of the same merge without that switch')
        if self._hull != 'input-range':
            raise NotTold('what the clamp did is known where it is the last step of the merge, on the finished '
                          f'sum. Under STREHL_HULL={self._hull} it is not: fold without that switch and ask again')
        if callable(self._plain):
            self._plain = self._plain()
        return self._plain

    @property
    def written_by(self):
        """Who wrote each value of `light`, [i, j, colour]: 0 the weights, 1 the average of all planes
        (no size of detail chose), 2 the lower clamp, which writes the darkest plane's value, 3 the upper
        clamp, the brightest's. The first asking folds once more, without the clamp. Refused where
        STREHL_HULL puts the clamp elsewhere."""
        if self._writers is None:
            from .why import written
            self._writers = written(self, self._open())
        return self._writers

    @property
    def moved(self):
        """How far the clamp moved each value of `light`, in DN, [i, j, colour]: over 0 where it lifted a
        sum that lay under every plane, under 0 where it lowered one, 0 where it did nothing."""
        return self.light - self._open().light

    @property
    def clamped_to(self):
        """The plane of the stack whose value the clamp wrote, [i, j, colour]: the darkest there, or the
        brightest; the first where several hold it, -1 where no clamp acted. The first asking reads every plane.
        Not told of a merge by a rule: it lets other planes set the bounds, and which they were is not kept."""
        if self.rule:
            raise NotTold('which plane the clamp went by is not known of a merge by a rule: the darkest of all planes may '
                          'be one that the rule did not let set the bound')
        if self._to is None:
            from .why import clamped_to
            self.written_by
            self._to = clamped_to(self, self._planes, self._numbers)
        return self._to


@call
def fold(w, recipe=None, *, planes=None, inside=None, into=None, finished=None, without=None, rule=None, fields=None, placebo=None, minutes=None,
         on='card', camera=None, filled_by=None, leave_out=None):
    """Merges an opened place again: other switches, a part left out, or a rule of yours in it.

    When: The shots hold it and the picture does not. Which part of the merge spoiled it, and what mends it?
    Changes: nothing. It is a try: neither the window, the photograph nor any file is touched. It never asks.
    Group: Change the merge
    Asked as: merge again, another merge, leave out planes, leave planes out, merge without some planes, only the planes near the sharp one,
        without the planes far from the sharp one, try a switch, what if, which part of the merge did it, clamp, haze,
        veil, grey film, milky glow, exclude the back planes, front planes, dirty collar round a dark pit, bright edge, gate, flat fill, leave out,
        cause, test a setting, grain back, stack again, which plane won, winner, only some planes, only these
        frames, front half of the frames, a range of planes, leave out the far planes, near planes only, do the planes
        far away spoil it, two wings overlap, only the front one, soft, placement or merge, my own
        rule, wgsl, shader, bounds, placebo
    Arguments:
        w (a window): what `window` gave.
        recipe (engine switches, {name: value}): the whole list. One that is not named stands at the engine's
            default. Without a recipe, the list the window was filled under, `w.recipe`; to add one to that,
            `w.recipe | {name: value}`.
        planes (numbers of planes, as w.numbers has them): merges these alone, as range(90, 116) for 90 to 115.
            Without it, all.
        inside (a place, a list, a mask, or what lost gave): mends a place. There the light is a merge of the planes that are sharp there alone, laid
            into the whole one. (x, y, r): r pixels to each side, 4 to 200. No plane is typed: it finds the few that hold the drawing. With a plane,
            (x, y, r, 140), that is the sharp one. lost(w, at='grid') finds places: found.only(0, 3) gives those that you looked at. A mask is 0 to 1 over the window's place. With planes= those are taken.
        into (a merge, or light over the place): with inside=, what the places are laid into, in the place of today's whole merge.
        finished (a finished picture): with inside=, the picture that was finished from that merge: what through gave, or a finished file or array as large as the photograph. One that was cut wants the address of its first px too, (file, (x, y)). Then what is given back is judged by its steps.
        without (the name of a part): left out of this merge. 'clamp': no place may end darker than its
            darkest plane or brighter than its brightest. 'gate': where nothing is sharp, all planes are
            averaged. 'haze': blurred light of other planes veils no dark skin (if the recipe has it on).
            At one place of a real beetle it brought back the grain of about half of the flat blocks, and not
            that of the pit that was looked at.
            'pooled': sharpness judged over a neighbourhood (left out only with on='processor', and then 'lift'
            is out too). 'lift': the four sites of a colour laid on one point. 'noise': each plane's own noise.
        rule (lines of WGSL, or a file that holds them): `fn bounds(h: Here) -> vec2f` says of each plane at each
            pixel whether the last clamp may go by it: the first number for the lowest value that the merge may take there, the
            second for the highest, 1 yes and 0 no. h.plane is the plane's number in the stack, h.x and h.y the
            place in the upright picture. Where it lets no plane, all planes count, as without a rule. It has no
            loop, and a text that is wrong is refused with its line before any plane is read. On the card only.
            Beside planes= it is shown those planes alone, each under its own number in the stack.
        fields (arrays, {name: array}): what the rule reads, by field(NAME, h), the name in capitals. Each has a
            number for every pixel of the place, or of w.wide; beyond it, its edge holds.
        placebo (planes): shows the rule each plane under the number of the kept plane so many on, 24 say. What mends the place
            as well then is not the right planes' doing. It counts round the planes that are merged: among 26, 30 on is 4 on.
        minutes (a number): the most that a merge with a rule may take, from the rule's trial on, waits for other programs with
            it. 20 unless you say another, 180 at most. Then it ends with an error, and there is no merge.
        on ('card', 'processor' or 'both'): where it is merged. Only the processor names the winner.
        camera (a name and an ISO): of a window that an older build filled, as in 'ILCE-7CR:100'. Only two switches need it,
            and say so: STREHL_PYRAMID_PITS and STREHL_PYRAMID_ONE_EXPOSURE. A window that knows its camera refuses it.
        filled_by (a build's name): folds a window that another build filled, for a look only.
        leave_out (a check's name): for the checks of the bench itself.
    Example:
        import numpy
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['pit'], size=200, store=m.store)
        a = fold(w)                                      # the merge as it was
        b = fold(w, without='clamp')                     # and without its last clamp
        c = fold(w, w.recipe | {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'})    # the haze switch on
        k = m.sharp['pit']                               # the plane that is sharp there
        d = fold(w, planes=range(k - 2, k + 3))          # and that one with two to each side, no others
        print(d)
        near = numpy.full(w.shape, k)                    # a rule: only planes within 3 of it set the darkest value
        e = fold(w, rule='''fn bounds(h: Here) -> vec2f {
            return vec2f(step(abs(h.plane - field(NEAR, h)), 3.0), 1.0);
        }''', fields={'near': near})
        print(e)                                         # its mark, and how much it did
        f = fold(w, inside=(*m.places['pit'], 30))       # a place of 30 px to each side, of the planes that are sharp there
        print(f, f.near[0].planes)
        print([abs(v.light - a.light).max() for v in (b, c, d, e)])       # how much each did, sensor steps
        numpy.hstack([a.light, b.light, c.light, d.light, e.light])
    Gives: a merge: .light, .chosen[s], and from the processor .winner[s] and .sure[s], for each size of detail
        w.sizes[s]. help(a) says what each is. It is the merge itself, before the glint layer, the
        restoration and the tone, so compare merges with each other, not with a finished picture;
        finish(w, recipe) carries one on to the picture.
        What its last clamp did: .written_by, .moved and .clamped_to, see help('written_by').
        .numbers lists the planes that were merged, and print(a) names them. With planes= it is the engine's own fold of
        a copy of the window that holds these planes alone. Does the merge lose what the shots hold? Fold the planes
        round the sharp one: if the drawing is back, planes far away spoiled it; drawing(w, a) counts it. Each plane
        keeps its place, its noise and the limits of the noise gate as the whole stack measured them, so this is no
        render of a stack that was shot with fewer planes.
        Two switches bind others, and the engine refuses with the reason. STREHL_PYRAMID_PITS=two-reads, which mends flat pit
        floors, wants four shots a plane, the haze switch STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast
        beside it at its own finest size (not STREHL_PYRAMID_COARSE_EVIDENCE_FINEST=1), and the site lift, the gate and the
        clamp as they stand by default. It is refused beside STREHL_PYRAMID_ONE_EXPOSURE, STREHL_PYRAMID_MEAN_COARSE or
        STREHL_PYRAMID_COARSE_EVIDENCE_CONTRAST, and in a very small place. Its merge has no .winner,
        which would be the first read's, and no .written_by, .moved or .clamped_to.
        STREHL_HULL=per-level, a clamp at each size, wants on='processor' and no haze switch. It turns the site lift off
        by itself, so hold it against a merge with STREHL_SITE_LIFT=off, not against today's.
        A bare patch where the sharp plane has skin: look at the .light of without='clamp' there. A sum far under every
        plane, or under 0, says that something bright beside it took too much away, and that the clamp only filled
        the hole with the darkest plane. The haze switch is the first cure to try.
        One torn glint, or a hair that is gone: a = fold(w, inside=(x, y, r)). It takes the two neighbouring planes that share the most drawing there, where 10
        planes away less than half of it is left, and each plane beside them that holds 0.9 of it, three planes to nine. .near says which, for each place: .planes, .best, and
        .sure, False where nothing stands out as sharp: then name the plane. .laid is the mask that was used: its edge, 2 px wide, runs inside r, by up to 12
        px, where the two merges differ least. So take r some 12 px larger than what is torn. Where two depths stand in one place, what is drawn more strongly wins and the other
        is blurred: a circle about a hair blurs the body beside it. Name small places along the hair, a list of (x, y, r, plane), or give a mask.
        What the merge held of another depth and the mend took is given back, where no planes were named: drawing in squares of 16 px, and small lights one by one, at their own size, each
        colour by itself. .laid is 0 there. A small light is given back only where its own shot holds it: where the mend made the light itself, 3 x 3 px of it, darker by a fifth than it was, and than
        that shot, in steps of the finished picture; or where it is a speck of one to three px across, two planes in a row hold it, and under half of its height is left. It is not given back where only what
        lies round it got brighter, where the old merge had it much brighter than the shot, and where one plane alone has it, as a hit on the sensor. finished= gives the steps. Without it they
        are taken as .87 of the root of light, from the finishes of two beetles: that gives back too much over 120 steps, and too little under 60. The print says which of the two it was, what was
        given back, .spared, and what stands lower all the same, .dimmed, each with its place, its colour, both heights in
        steps of the root of the light, and the plane that has it sharp. Read that line: a light in doubt may be a speck. With planes= nothing is given back, and .dimmed and .taken say
        what fell.
        Only px inside the places move; past them the merge stands to the bit. But every place of a list is worked out anew at each run, and px of a place that you did not touch can move: the places
        share their merges, so one more place may shift the planes of another by one, .near says which; finished=, given or left out, changes what comes back; and so does the bench. The bench before
        this rule gave back every light that a plane shows and that lost a fifth of its height over what lies round it, also where only that got brighter. To add a place and keep the others as they
        are, fold it alone into the mended merge: fold(w, inside=(x, y, r), into=a).
        A place of lost(w, at='grid') may end up to 16 px past its r, where the thing in it ends; one that you typed ends inside r. .near[k].cut names the sides at which something
        goes on past the edge, as 'left 21 %' of the light there. Look at it beside the plane. seam(a, a.laid, fold(w, planes=a.near[0].planes)) looks for a
        step at the edge; finish(w, light=a) carries it on, and through(...) into a finished picture. A merge of few planes
        has more grain.
        WHAT IT IS: a tool of one photograph's recipe, and no merge for everybody. It steps outside two rules of the engine, for this place only. The print, .marks of
        finish(w, light=a), and what develop writes beside its file say so: for this photograph only, not timed, not cleared.
        .warnings lists what the engine warned of in this merge, in its own words, and they are printed too.
        .rule is the mark of a rule: a merge by a rule is not timed and not cleared, and is for one photograph.
    Costs: seconds, on the graphics card or on many cores. Nothing is kept. With planes= the copy lies in w.store while
        it is folded: 26 planes of a wide window took 2 GB there.
        For a real stack it takes some 3.4 GB of memory. With inside= the engine took 2.2 GB on a kept window of 1,002 x 900 cells, as the whole fold of it
        did; Python beside it .7 to 1 GB, for the whole fold .3. It is one more fold for each set of planes. A rule takes more of the card's memory: 192 bytes for each 2 x 2
        pixels that were kept, 0.3 GB for a place of 800, and 4 bytes a pixel for each array.
        It takes no lock. On a PC with a lock folder, set BENCH_LOCKS to that and BENCH_HOME to one of your own, and put
        the call under `with render.held('what'):`, after `from bench import render`. That waits for its turn, and for
        27 GB of free memory; `need=` names another figure. Without BENCH_LOCKS it waits for nothing. Start no program
        inside a hold that takes one too, and wait there for no thread of your own that does. Where no other lock is
        free, or too little memory, it waits for you, and if you wait for it, neither ever goes on.
    Cannot: merge the whole stack: `strehl stack` does, see docs/proposals/agent-toolbox-4/tonight.md. A
        switch that acts before the merge needs a new window(switches=...). One that acts after it goes to
        finish(w, recipe), or it needs a whole render. The refusal says which. Nor carry a merge by a rule on to
        the finished picture: finish(w, light=e) does, and each file that develop makes of that names the rule. A
        rule only moves the clamp: how the planes are weighed it cannot change. The switch for the join of a long
        and a short exposure (STREHL_PYRAMID_ONE_EXPOSURE) works beside a rule, but nobody has looked at a picture
        made with both: look at yours before you trust it.
    Not yet:
        haze: fold(w, w.recipe | {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}).
        strikes: fill a new window with switches={'STREHL_SITE_HITS': 'reject'}.
        vote, give, share, weights, sum: replay(w, vote=...) merges in numpy with a function of yours, and refuses where
            it is not the engine's merge.
        mask: inside=m does it, with your mask m, 0 to 1 over the place.
        stop: read w.planes and write the merge in numpy.
        engine: give window(program=...) your own build; the window is then filled again.
        again, surfaces, mix, placement, noise, why: nothing stands in for it.
    Near: lost, arms, window, drawing, price, finish, replay, by_size, why, develop, through
    """
    chosen = _chosen_planes(w, planes)
    if inside is not None:
        if rule is not None or fields or placebo is not None or leave_out:
            raise ValueError('inside= lays a merge of a few planes into the whole one, and rule=, fields=, placebo= and leave_out= speak of one merge: '
                             'fold with the rule first, and give that as into=')
        from .near import folded
        return folded(w, recipe, inside, planes, into, dict(without=without, on=on, camera=camera, filled_by=filled_by), finished=_finished(w, finished))
    if finished is not None:
        raise ValueError('finished= tells by which steps a mend gives light back: it goes with inside=(x, y, r)')
    if into is not None:
        raise ValueError('into= is the merge that places are laid into: say which, inside=(x, y, r)')
    asked = w.recipe if recipe is None else recipe
    hull, haze = asked.get('STREHL_HULL', 'input-range').strip(), asked.get('STREHL_PYRAMID_COARSE_EVIDENCE', '').strip()
    if hull == 'per-level' and haze.startswith('relative') and without not in ('haze', 'clamp'):
        raise ValueError(f'STREHL_HULL=per-level and the haze switch, STREHL_PYRAMID_COARSE_EVIDENCE={haze}, do not go together: the engine '
                         'stops at it. Take one of them out of the recipe')
    _where(w.store)
    out = pathlib.Path(tempfile.mkdtemp(prefix='fold-', dir=w.store))
    try:
        folder = w.folder if planes is None else _copy_of(w, chosen, out / 'planes')
        cmd = [_program(w.program), 'window', folder, '--on', on, '--out', out / 'fold']
        cmd += ['--as-filled'] if recipe is None else []
        for name, value in (recipe or {}).items():
            cmd += ['--set', f'{name}={value}']
        # The engine names the winner of the first read, and refuses where the picture is the second's.
        twice = asked.get('STREHL_PYRAMID_PITS', '').strip() == 'two-reads'
        cmd += ['--winner'] if on != 'card' and not twice else []
        cmd += ['--camera', camera] if camera else []
        cmd += ['--without', without] if without else []
        cmd += ['--filled-by', filled_by] if filled_by else []
        cmd += ['--leave-out', leave_out] if leave_out else []
        cmd += _rule_command(w, rule, fields, placebo, minutes, out / 'rule')
        try:
            said = _run(cmd, _environment(w.store, {}), out / 'log.txt', *([_rule_long] if rule is not None else []))
        except RuntimeError as why:
            if 'Fill the window again' in str(why):                 # the engine found it damaged
                w._forget()
            against = rule and _rule_refusal(str(why))
            if against:
                raise ValueError(against) from None
            raise RuntimeError(_which(str(why))) from None
        a = _folded(w, out / 'fold', on, said)
        kept = w.planes
        a._planes = kept if planes is None else _Lazy(len(chosen), lambda k: kept[chosen[k]], w)
        a._numbers = a.numbers = [w.numbers[k] for k in chosen]
        a._of = len(w.numbers)
        # Only what differs from the fill: the whole recipe is in .about.
        a._how = _other(w, recipe) + f', without the {without}' * bool(without) + f', {leave_out} left out' * bool(leave_out)
        if a.rule:                                                  # its text's hash stands in .rule: a foot takes no such figures
            a._how += f', by a rule of its own ({" and ".join(a.rule["functions"])}' + (
                f', a placebo {a.rule["placebo"]} planes on' if a.rule['placebo'] is not None else '') + '), not timed, not cleared'
        a._filled, a._place_of = _filled_with(w), _whose(w)
        a._hull, a._twice = hull, twice
        if not without and not leave_out:
            a._plain = lambda: fold(w, recipe, planes=planes, without='clamp', on='processor' if on == 'processor' else 'card', camera=camera,
                                    filled_by=filled_by)
        return a
    finally:
        _closed.discard(out)


def _whose(w):
    """Which shots a window is of, and which place of them; None for one that does not say."""
    about = getattr(w, 'about', None)
    return (_sha(json.dumps(about['stack']).encode()), tuple(w._size), w.turn, tuple(w._place)) if about and 'stack' in about else None


def _same_place(w, a):
    """Refuse light that remembers another window, for two places opened at one size have one shape."""
    its, mine = getattr(a, '_place_of', None), _whose(w)            # as it was then: a window may be turned later
    if its and mine and its[0] != mine[0] and _arrays.MARK in w.about:
        raise ValueError('this light is of another stack: of other arrays, or of the same ones under another white=, black=, placement= or mosaic=. There it has another '
                         'measure or lies elsewhere. Fold this stack: fold(w)')
    if its and mine and (its[:3] != mine[:3] or its[3] not in (mine[3], tuple(w._rect))):
        x, y, wide, high = _upright(its[3], its[1], its[2])
        h, across = w.shape
        raise ValueError('this light is of another window, ' + ('at another place' if its[:3] == mine[:3] else 'of other shots or turned otherwise')
                         + f': it begins at {(int(x), int(y))} and is {int(wide)} x {int(high)} px. The one here begins at {w.where(0, 0)} and is {across} x {h}: fold that place of it')


def _no_path(value):
    return 'a file' if re.search(r'[\\/]', str(value)) else value        # these words may leave the house on the foot of a sheet


def _filled_with(w):
    """In words, the switches that somebody filled a window with, of its merge or not. What changes no pixel, and what the bench
    itself sets, is left out."""
    given = (getattr(w, 'about', None) or {}).get('switches') or {}
    its = _arrays.marks(w) if given or getattr(w, 'about', None) else []
    if its:
        return f', of {", ".join(its)}'
    known = _closed._register()
    names = {k for k in {*given, *RENDER} if given.get(k) != RENDER.get(k) and known.get(k, {}).get('stage') != 'machine'} if given else set()
    said = {k: given.get(k, 'not set') for k in names - {*PACE, 'STREHL_CACHE_DIR', 'STREHL_WARPMAP'}}
    said |= w.recipe
    return f', in a window filled under {", ".join(f"{k}={_no_path(said[k])}" for k in sorted(said))}' if said else ''


def _other(w, recipe, named=False):
    """In words, the switches of a recipe that differ from those the window was filled under; `named`: of those it names."""
    now = w.recipe if recipe is None else recipe
    return ''.join(f', {k}={_no_path(now.get(k, "as the engine has it"))}' for k in sorted({*now} if named else {*now, *w.recipe}) if now.get(k) != w.recipe.get(k))


def _finished(w, what):
    """A finished picture as `fallen` reads one, that covers the place of a window; None for none."""
    if what is None:
        return None
    from .fallen import _Picture
    a = _Picture(*what[:1], w, what[1]) if isinstance(what, tuple) else _Picture(what, w, None)       # an array with the address of its first px
    (x, y), (h, wide), (x0, y0) = w.where(0, 0), w.shape, a.corner
    size, its = tuple(w._size[::-1] if w.turn % 2 else w._size), a.a.shape[1::-1]
    if not a.light and not isinstance(what, tuple) and not hasattr(what, 'codes') and its != size:       # a finish cuts its file round the animal
        raise ValueError(f'finished= is {its[0]} x {its[1]} px and the photograph {size[0]} x {size[1]}: it was cut, and nobody knows where it begins. Give the address of its first px too, '
                         'finished=(the file, (x, y)), or what through gave, which knows its own')
    if a.light or x < x0 or y < y0 or x + wide > x0 + its[0] or y + h > y0 + its[1]:
        raise ValueError(f'finished= is a finished picture that covers the place of this window, {wide} x {h} px from {(x, y)} on: what through gave, or a whole finished file')
    return a


def _chosen_planes(w, planes):
    """Which of the window's planes these numbers of the stack are, in the window's order; all without any."""
    if planes is None:
        return list(range(len(w.numbers)))
    asked = {planes} if isinstance(planes, (int, np.integer)) else set(planes)
    lacks = sorted(asked - set(w.numbers), key=str)
    if lacks or not asked:
        raise ValueError((f'planes=: {", ".join(map(str, lacks[:5]))}{" and more" if len(lacks) > 5 else ""} not in this '
                          'window.' if lacks else 'planes= names none.')
                         + f' It holds {_spans(w.numbers)}, by the numbers of the stack: range(90, 116) is 90 to 115')
    return [k for k, n in enumerate(w.numbers) if n in asked]


def _spans(numbers):
    """Numbers in words: 3 to 7, 9."""
    runs = []
    for n in numbers:
        if runs and n == runs[-1][1] + 1:
            runs[-1][1] = n
        else:
            runs.append([n, n])
    return ', '.join(f'{a} to {b}' if b > a else str(a) for a, b in runs)


def _copy_of(w, chosen, to):
    """A window on disk that holds only these planes of `w`, byte for byte, for the engine to fold. `w` is only read."""
    to.mkdir()
    about = json.loads((w.folder / 'window.json').read_bytes())
    n, at = about['rect'][2] * about['rect'][3], 0
    about['frames'] = [about['frames'][k] for k in chosen]
    with open(w.folder / 'planes.bin', 'rb') as kept, open(to / 'planes.bin', 'wb') as out:
        for frame in about['frames']:
            for block in frame['blocks']:
                kept.seek(block[0])
                block[0] = at
                at += out.write(kept.read(_packed(n, block[1])))
    text = json.dumps(about).encode()
    (to / 'window.json').write_bytes(text)
    (to / 'window.sha256').write_text(_sha(text))
    shutil.copyfile(w.folder / 'whole.f32', to / 'whole.f32')
    return to


def _folded(w, d, on, said):
    a = Folded()
    a.about, a.said, a.warnings = json.loads((d / 'fold.json').read_text()), said, _warned(said)
    a.same_build, a.rule = a.about['same_build'], a.about.get('rule')
    if not a.same_build:
        _aloud(f'for a look only: another build filled this window, {w.build}')
    wide, high = a.about['size']
    corner = [2 * p - q for p, q in zip(a.about['at'], w._rect)]
    short = [w._place[q] + w._place[q + 2] - w._rect[q] - corner[q] - 2 * n
             for q, n in ((0, wide), (1, high))]
    if max(short) > 0:
        raise ValueError('the place reaches past what was folded')

    def level(name, k, kind):
        lw, lh = a.about['levels'][k]
        v = np.fromfile(d / name.format(k), kind).reshape(lh, lw)
        # Sample s of level k lies on sample s * 2**k of the merge's grid.
        row, col = (np.minimum((np.arange(n) + (1 << k >> 1)) >> k, m - 1)
                    for n, m in ((high, lh), (wide, lw)))
        return w._stand(_spread(v[np.ix_(row, col)]), corner)

    first = 'processor' if on == 'processor' else 'card'
    flat = np.fromfile(d / f'light-{first}.f32', '<f4').reshape(-1, high, wide)
    a.light = w._stand(_picture(w, flat), corner)
    a.chosen = [level(f'chosen-{first}-{{}}.f32', k, '<f4') if judged else None
                for k, judged in enumerate(a.about[first]['judged'])]
    if on != 'card' and (d / 'winner-0.i32').is_file():
        every = range(len(a.about['levels']))
        a.winner = [level('winner-{}.i32', k, '<i4') for k in every]
        a.sure = [level('share-{}.f32', k, '<f4') for k in every]
    if on == 'both':
        a.equal = a.about['differ']['values'] == 0
    return a


# Below, for these files take _program, _environment and _upright from here. As with the shelf, bench.look is the call.
from .photograph import stack, stacks                                           # noqa: E402
from . import arrays as _arrays                                                  # noqa: E402
from .arrays import stack_from                                                   # noqa: E402
from .look import look                                                          # noqa: E402
from .renders import renders                                                    # noqa: E402
from .finish import finish                                                      # noqa: E402
from .arms import arms                                                        # noqa: E402
from .field import field                                                        # noqa: E402
from .develop import develop                                                    # noqa: E402
from .sheet import sheet                                                      # noqa: E402
from .outline import outline                                                  # noqa: E402
from .crumbs import crumbs                                                    # noqa: E402
from .cover import cover                                                      # noqa: E402
from .compose import compose                                                    # noqa: E402
from .panes import panes                                                        # noqa: E402
from .remake import remake                                                    # noqa: E402
from .through import through                                                  # noqa: E402
from .withstack import clear_home, keep_recipe, run_recipe                                # noqa: E402
from .offer import asks, offer
from .ask import ask
from .questions import questions
from .peek import peek                                                  # noqa: E402
from .along import along                                  # noqa: E402
from .blind import blind                                  # noqa: E402
from .judge import judge                                  # noqa: E402
from .by_size import by_size                              # noqa: E402
from .drawing import drawing                              # noqa: E402
from .price import price                                  # noqa: E402
from .lost import lost                                    # noqa: E402
from .measure import foreign, noise_in, seam, texture      # noqa: E402
from .replay import replay                                # noqa: E402
from .why import why, written_by                          # noqa: E402
from .first_look import first_look                        # noqa: E402
from .lies_on import lies_on                              # noqa: E402
from .mix import mix                                      # noqa: E402
from .pieces import pieces                                # noqa: E402
from .stripes import stripes                              # noqa: E402
from .fallen import fallen                                # noqa: E402
from .nearer import nearer                                # noqa: E402
from .edges import new_edges                              # noqa: E402
from .retouch import retouch                              # noqa: E402
from .windows import windows                              # noqa: E402
from .sharpest import sharpest                            # noqa: E402
from .studies import studies                              # noqa: E402  `bench.studies` too: the module is sys.modules['bench.studies']
