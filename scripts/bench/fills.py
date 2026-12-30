"""One attended fill of one new place, by one call from a script of a lane. For whoever keeps the PC, and on his word alone.

    import sys; sys.path.insert(0, 'scripts')
    from bench import fills
    fills.fill('clean', folder, at=(x, y), program=exe, sha256=its_hash, like=an_older_window, record=a_render_of_it, switches={...}, go=sys.argv[1:])

Without a word behind the script it looks only: it opens no shot, starts nothing and writes nothing. With --go it looks, and then
fills once, in this very process. It asks the PC for the least room, and for what its other heavy work is; the script knows neither.
No line that it prints names a place of shots or a program of that other work: they come out as labels."""
import collections
import contextlib
import json
import os
import pathlib
import re
import shutil
import sys

from . import pace, whole
from .attend import attend
from .closed import folder as folder_, safe, sha

FIGURES = 'BENCH_NEED_GB', 'BENCH_SPARE_GB', 'BENCH_ROOM_GB', 'BENCH_FREE_GB'


class Refused(RuntimeError):
    """No fill was started. The words say each reason."""


class Failed(RuntimeError):
    """The fill was started, or waited for, and there is no window. The words say why, without the name of a place."""


def letters(text):
    """The form of a text in which each letter may be written as itself or by its number, as in JSON, Python and Rust: `ä` is also `\\u00e4`,
    `\\xe4` and `\\u{e4}`, large or small, and what lies beyond four digits is two numbers in JSON."""
    def one(c):
        out = [re.escape(c)]
        for x in sorted({c, c.lower(), c.upper()}):
            if len(x) > 1:                                                      # `ß` is SS in capitals
                out.append(letters(x))
                continue
            n, two = ord(x), x.encode('utf-16-be').hex()
            out.append(rf'\\+(?:u|x)(?:0*{n:x}(?![0-9a-f])|{n:04x}|{n:08x}|\{{0*{n:x}\}})' + (rf'|\\+x{n:02x}' if n < 256 else rf'|\\+u{two[:4]}\\+u{two[4:]}' if n > 65535 else ''))
        return f'(?:{"|".join(out)})'
    return ''.join(map(one, text))


class Labels:
    """A stream that never says where something lies: the places come out as labels, however a program wrote them. `places`: [(path or name,
    label)]. The longest that fits counts, and what became a label is not looked at again."""

    def __init__(self, under, places):
        self.under, self.labels = under, [label for _, label in places]
        self.form = re.compile('|'.join(r'((?:[\\/]+[?.][\\/]+)?(?<![^\W_])' + r'[\\/]+'.join(
            letters(part) for part in re.split(r'[\\/]+', at)) + r'(?![^\W_]))' for at, _ in places) or '(?!)', re.I)

    def of(self, text):
        return self.form.sub(lambda m: self.labels[m.lastindex - 1], str(text))

    def write(self, text):
        return self.under.write(self.of(text))

    def __getattr__(self, name):
        return getattr(self.under, name)


def places(known):
    """What a file of stacks says of where shots lie: each path as it stands there and as Windows knows it, the folder above it, and their names.
    A folder that is called like one of the stacks says no more than that label does: its lone name comes out as the label, and so does the
    label itself."""
    out = {name.lower(): (name, name) for name in known if name}
    for name, entry in known.items():
        its = (entry.get('path'), entry.get('map')) if isinstance(entry, dict) else entry
        for at, what in zip(its, ('shots', 'placement')):
            for p in (pathlib.Path(at), pathlib.Path(at).resolve()) if at else ():
                for place, label in ((p, f'<the {what} of {name}>'), (p.parent, f'<the folder above the {what} of {name}>')):
                    for text in (str(place).rstrip('\\/'), place.name):
                        if place.name:                                          # a drive alone says nothing
                            out.setdefault(text.lower(), (text, label))
    return sorted(out.values(), key=lambda its: -len(its[0]))


def _shots(record):
    """(the folder of the shots, how many groups) by the record that a render laid beside its picture. The folder is not opened."""
    record = pathlib.Path(record)
    file = next(iter(sorted(record.glob('*.four-shot-groups.json'))), None) if record.is_dir() else record
    try:
        its = json.loads(file.read_text('utf-8'))
        folders = {str(pathlib.Path(g['member1']).parent) for g in its['groups']} | {str(pathlib.Path(its['capture']))}
    except (AttributeError, OSError, ValueError, LookupError, TypeError):
        raise Refused('record= is no record of the four-shot groups of a render, nor a folder with one') from None
    if len(folders) != 1:
        raise Refused('the record of the groups names more than one folder')
    return pathlib.Path(folders.pop()), len(its['groups'])


def _older(like, at, size, turn):
    """(what a kept window says of itself, its placement, its middle, its size)."""
    from . import Window
    about = whole.kept(like)
    if not about:
        raise Refused('like= names no kept window: the folder with window.json in it')
    try:
        w = Window(like, turn=turn)
        its, side = tuple(int(v + n // 2) for v, n in zip(w.where(0, 0), w.shape[::-1])), int(max(w.shape))
    except (ValueError, OSError, LookupError):
        raise Refused('the older window is damaged or of another form') from None
    if at is not None and (tuple(at), size or side) != (its, side):
        raise Refused(f'the older window is of another place: {side} px at {its[0]}, {its[1]}')
    placed, its_map = w.folder / 'map.txt', w.about.get('map_sha256')
    if placed.is_file() and its_map and sha(placed) != its_map:
        raise Refused('the placement beside the older window is not the one that it was filled with')
    return w.about, placed if placed.is_file() else None, its, side


@contextlib.contextmanager
def _surroundings(**now):
    """The variables of this process while the fill runs: without a switch of the engine that the shell had. Afterwards all is as it was."""
    was = dict(os.environ)
    try:
        for name in [n for n in os.environ if n.upper().startswith('STREHL_') and n != 'STREHL_TEST_TMP']:
            del os.environ[name]
        os.environ.update({k: str(v) for k, v in now.items()})
        yield
    finally:
        os.environ.clear()
        os.environ.update(was)


def _against(costs, its, disk):
    """Every reason not to start now. Where the caller would wait, what a wait cures is none."""
    names, busy = pace.at_work() if not its.wait else (0, 0)                    # first, for it takes half a minute, and the rest shall be fresh
    out, locks, asks = [], pathlib.Path(os.environ.get('BENCH_LOCKS') or '?'), min(pace._least(c) for c in costs)
    room, at = pace.room()[0], next(p for p in (its.store, *its.store.parents) if p.exists())
    free = shutil.disk_usage(at).free / 1e9
    if len(its.sha256) < 12 or not sha(its.program).startswith(its.sha256):
        out.append('the program is another one than the hash says' if len(its.sha256) >= 12 else 'the hash of the program is wanted, twelve letters at the least')
    if not locks.is_dir():
        out.append('BENCH_LOCKS names no lock folder')
    if not its.wait:
        if (locks / 'quiet.flag').exists():
            out.append('the quiet flag stands')
        if locks.is_dir() and pace.wholes(locks, lambda text: None):
            out.append('another whole job is on this PC')
        if not names:
            out.append("nobody wrote down what this PC's other heavy work is: beside.txt in the lock folder")
        if busy:
            out.append(f"this PC's other heavy work is at work, {busy} of {names} names")
        if room < asks:
            out.append(f'{room:.1f} GB of room, and {asks:.0f} are asked')
    if costs[-1].under:
        out.append(costs[-1].under)
    if free < disk:
        out.append(f'{free:.0f} GB of disk, and {disk:.0f} are asked')
    if its.new and its.store.exists():
        out.append(f'{its.store.name} is there already: it is filled once, and never twice')
    print(f'the look: {room:.1f} GB of room, and {asks:.0f} are the least; {free:.0f} GB of disk, and {disk:.0f} are needed; '
          + ('refused: ' + '; '.join(out) if out else 'nothing speaks against it'), flush=True)
    return out


def fill(name, folder, *, program, sha256, at=None, size=None, like=None, record=None, stack=None, map=None, switches=None, go=(), hours=1,
         room_gb=None, heed=None, stop=None, turn=1, store=None, new=True, wait=False, beside=(), hide=()):
    """Look whether one place may be filled now, and with `go` fill it, once and attended. Gives the window, or None where it only looked.

    `name`: a word for this fill. The window comes into `folder`/store-<name>, or into `store`. With `new` a store that is there refuses.
    `program`, `sha256`: the engine and its hash, or the first twelve letters and more. `like`: an older window of the same place: it gives the placement,
    and `at` and `size` where they are not named, and the new one is held against it. `record`: the render, or its file, that says where the shots lie; or `stack`
    names their folder; or the older window's own note does. `go`: the words behind the script. None, and it looks; ['--go'], and it fills;
    any other refuses. `hours`: the longest wait. `wait`: do not refuse for what a wait cures: room, the flag, others at work. `room_gb`: a figure
    that somebody vouches for. It switches off the looking on, so name none without need. `heed`: a function that gets all that the engine has said, and gives words to end the fill, or ''.
    `stop`: a file that ends it; without one, `stop` in the store. `beside`: more names of programs that must rest. `hide`: [(path or name, label)] more.
    """
    words = [go] if go and isinstance(go, str) else list(go) if isinstance(go, (list, tuple)) else ['--go'] if go is True else [repr(go)] if go else []
    if words not in ([], ['--go']):
        raise Refused(f'{" ".join(str(w) for w in words)}: --go is the one word that starts a fill. Nothing was started')
    secret, wrong = [*hide], None
    try:
        secret += [(n, "<this PC's other heavy work>") for n in whole.beside()]
        about = groups = None
        if left_over := [n for n in FIGURES if os.environ.get(n)]:
            raise Refused(f'{", ".join(left_over)}: take that away first. The bench knows its figures, and one that is left over stands above them')
        if like:
            about, placed, at, size = _older(like, at, size, turn)
            map = map or placed
        if at is None:
            raise Refused('at= is needed, or like= an older window of the place')
        if record:
            stack, groups = _shots(record)
        stack = stack or like and whole.kept(like)['stack']
        if not stack:
            raise Refused('where the shots lie nobody wrote down: name record= or stack=')
        secret = sorted({text.lower(): (text, label) for text, label in [*places({name: {'path': str(stack)}}), *secret] if text != label}.values(), key=lambda its: -len(its[0]))
        if groups is not None and about and groups != len(about.get('stack', ())):
            raise Refused(f'{groups} groups of shots in the record, and {len(about.get("stack", ()))} in the older window')
        named, store = store, pathlib.Path(store or pathlib.Path(folder) / f'store-{name}').resolve()
        whole.apart(store if named else folder, 'the store' if named else 'the folder for the fill')      # so nothing is laid beside shots either
        with contextlib.redirect_stdout(Labels(sys.stdout, secret)), contextlib.redirect_stderr(Labels(sys.stderr, secret)), _surroundings(
                BENCH_STORE=store, BENCH_HOME=store / 'home', BENCH_MEASURED=store / 'measured', BENCH_PROGRAM=program, BENCH_LANE=os.environ.get('BENCH_LANE') or 'fills',
                PYTHONDONTWRITEBYTECODE='1', **{n: store / 'home/tmp' for n in ('TEMP', 'TMP')}, **{n: store / 'home/appdata' for n in ('LOCALAPPDATA', 'APPDATA')},
                **({'BENCH_ROOM_GB': f'{room_gb:g}'} if room_gb else {})):
            its = _Ask(pathlib.Path(stack), at, size or 800, map, dict(switches or {}), pathlib.Path(program).resolve(), sha256.strip().lower(), store, turn, new, wait)
            return _fill(its, like, about, words, hours, heed, stop, beside)
    except (Refused, ValueError, MemoryError) as why:
        wrong = Refused, f'{str(why).rstrip(".")}. Nothing was started' if 'Nothing was started' not in str(why) else str(why)
    except Failed as why:
        wrong = Failed, str(why)
    except Exception as why:
        wrong = Failed, f'{type(why).__name__}: {why}'
    raise wrong[0](Labels(None, secret).of(wrong[1])) from None


_Ask = collections.namedtuple('_Ask', 'stack at size map switches program sha256 store turn new wait')


def _fill(its, like, about, go, hours, heed, stop, beside):
    from . import RENDER, render, window
    try:
        render.marks(its.switches)                                              # refuses a name or a value that the register lacks
    except render.Refused as why:
        raise Refused(str(why)) from None
    if not its.program.is_file():
        raise Refused('there is no such program')
    if not its.stack.is_dir() or its.map and not pathlib.Path(its.map).is_file():
        raise Refused('the shots, or the placement, are not there')
    said = lambda: whole.foretell(its.stack, RENDER | its.switches, 'fill', its.program, (its.size,))      # names and sizes of the shots, and the journal: no shot is opened
    cost, had = said(), set(its.store.rglob('window.json'))
    planes = cost.planes or like and whole.kept(like)['planes'] or whole.shots(its.stack)
    print(f'the forecast: {whole.words(cost)}', flush=True)
    bad = _against(pace.Steady(cost).costs, its, whole.window_gb(its.size, planes) + 3)
    print(f'it asks: {its.size} px at {its.at[0]}, {its.at[1]}, program {its.sha256[:12]}' + ''.join(f', {k}={v}' for k, v in its.switches.items())
          + f'; every shot is read {"twice" if cost.twice else "once"}')
    if bad:
        raise Refused('; '.join(bad))
    if not go:
        print('Nothing was started. With --go it fills')
        return None
    for name in ('tmp', 'appdata'):
        folder_(its.store / 'home' / name).mkdir(parents=True, exist_ok=True)
    safe(its.store / 'home/pid').write_text(str(os.getpid()))                   # the one number by which this fill may be stopped
    print('the fill runs in process', os.getpid(), flush=True)
    try:
        w = attend(lambda: window(its.stack, at=its.at, size=its.size, map=its.map, store=its.store, switches=its.switches, turn=its.turn, program=its.program), hours,
                   beside=beside, stop=stop or its.store / 'stop', heed=heed)
    except Exception as why:                                                    # from here on nobody says that nothing was started
        raise Failed(f'{type(why).__name__}: {why}') from None
    finally:
        print('what it took:', json.dumps(attend.last), flush=True)
    now = w.about
    print(f'kept as {w.folder.name}, {len(w.numbers)} planes, up to {w.worst} sensor steps from the whole render\nthe trace: {attend.trace}')
    print('the program:', 'the one that was asked' if str(now.get('build')).startswith(its.sha256[:12]) else 'NOT THE ONE THAT WAS ASKED')
    if about:
        for what, key in (('shots', 'stack'), ('place', 'rect')):
            print(f'the {what}: {"those" if what == "shots" else "that"} of the older window' if now.get(key) == about.get(key) else f'the {what}: NOT AS IN THE OLDER WINDOW')
    print('the next forecast:', whole.words(said()), flush=True)
    if (many := len(made := set(its.store.rglob('window.json')) - had)) > 1 or its.new and not made or made and w.folder / 'window.json' not in made:
        raise Failed(f'{many} new windows lie in {its.store.name}, and the one that was asked for was to be there')
    return w
