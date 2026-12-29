"""One real fill of a new place, attended, with no figure of memory set by hand. For whoever keeps the PC, and for nobody else.

    python -B real-fill.py --dry    ...    checks all that it is given, says the program's hash and the forecast. Starts and writes nothing
    python -B real-fill.py --trial  ...    the same call on the small made stack: proves the call and not the memory
    python -B real-fill.py          ...    the fill

    ... is: --stacks FILE --label NAME --at X Y [--size 800] --store FOLDER --program EXE --sha256 HASH [--hours 10] [--set NAME=VALUE ...]
            [--beside NAME ...] [--stop FILE] [--share]
        or --window FOLDER in the place of --stacks FILE --label NAME: a kept window of the same stack. It says where the shots lie, how many
            planes, and which place, if --at names no other. For --dry it is enough by itself, also where the shots are not at hand.

FILE is a stacks.json: {"stacks": {NAME: {"path": the shots, "map": the placement}}}, or {NAME: [the shots, the placement]}.
HASH is the program's SHA-256, or its first twelve letters and more: --dry prints it. Another program is refused.
--beside names the programs of a large build that must have rested for ten minutes. --stop is a file that is not there yet: make it, and
the wait or the fill ends.
It prints labels. FILE says where shots lie. Each such path, the folder above it, and the name of either where it stands alone come out as
labels, also in a line of the engine's, however short or common the name is: a folder called `a` makes a label of each lone `a`. One that is
called as a stack of FILE is stays that stack's label.
BENCH_LOCKS must name the lock folder of the PC. There lies this job's ticket and its locks for as long as it waits and runs, as those of
any job, and nothing after it. What the fill took is written down in the store alone; --share writes it into the lock folder, for all.
No lock may be held round this, by whoever starts it either. The last line is what the fill took."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
try:
    import memguard                                                             # of the PC that this was written on
    memguard.limit(4)
except ImportError:
    pass
import argparse, hashlib, json, os, pathlib, re                                 # noqa: E401,E402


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

    def write(self, text):
        return self.under.write(self.form.sub(lambda m: self.labels[m.lastindex - 1], text))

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


ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
for name, more in (('--stacks', {}), ('--label', {}), ('--at', {'nargs': 2, 'type': int}), ('--size', {'type': int}),
                   ('--window', {}), ('--store', {}), ('--program', {}), ('--sha256', {'default': ''}), ('--hours', {'type': float, 'default': 10.}),
                   ('--set', {'action': 'append', 'default': []}), ('--beside', {'nargs': '+', 'default': ()}), ('--stop', {})):
    ask.add_argument(name, **more | ({'required': True} if name in ('--store', '--program') else {}))
for name in ('--dry', '--trial', '--share'):
    ask.add_argument(name, action='store_true')
given = ask.parse_args()

named = [n for n in ('BENCH_NEED_GB', 'BENCH_SPARE_GB', 'BENCH_ROOM_GB', 'BENCH_FREE_GB') if os.environ.get(n)]
if named:
    sys.exit(f'{", ".join(named)}: take that away first. This is to show that no figure is needed. Nothing was started')
if not os.environ.get('BENCH_LOCKS') and not given.dry:
    sys.exit('BENCH_LOCKS must name the lock folder of this PC. Nothing was started')
program = pathlib.Path(given.program).resolve()
if not program.is_file():
    sys.exit('--program names no file. Nothing was started')
its = hashlib.sha256(program.read_bytes()).hexdigest()
asked = given.sha256.strip().lower()
if not given.dry and (len(asked) < 12 or not its.startswith(asked)):
    sys.exit(f'{program.name} has the SHA-256 {its}, and --sha256 says {asked or "nothing"}{"" if len(asked) >= 12 else ": twelve letters at the least"}. '
             'Nothing was started')
folder = placed = None
opened = None
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
if not given.trial:
    if given.window and not given.stacks:
        import bench                                                            # it reads the window alone
        its_ = bench.whole.kept(given.window)
        if not its_:
            sys.exit('--window names no kept window: the folder with window.json in it. Nothing was started')
        opened, given.label = pathlib.Path(given.window).resolve(), given.label or 'that-stack'
        if not (given.dry or its_['stack'] and its_['stack'].is_dir()):
            sys.exit(f'where the shots of that window lie nobody wrote down, or they are not there now: name them by --stacks and --label. It holds {its_["planes"]} '
                     'planes, and --dry counts by them. Nothing was started')
        if not given.at:
            try:
                w = bench.Window(opened)
            except (ValueError, OSError):
                sys.exit('that window is damaged or of another form, so its place cannot be read: name one by --at and --size. Nothing was started')
            given.size = given.size or max(w.shape)
            given.at = [v + n // 2 for v, n in zip(w.where(0, 0), w.shape[::-1])]
        known = {given.label: {'path': its_['stack'] and str(its_['stack'])}}
    elif given.stacks and given.label and given.at:
        known = json.loads(pathlib.Path(given.stacks).read_text('utf-8'))
        known = known.get('stacks', known)
    else:
        sys.exit('--stacks, --label and --at are needed, or --window. Nothing was started')
    secret = places(known)
    sys.stdout, sys.stderr = Labels(sys.stdout, secret), Labels(sys.stderr, secret)
    if given.label not in known:
        sys.exit(f'{given.label} is not in that file. It has: {", ".join(known)}')
    entry = known[given.label]
    folder, placed = (entry['path'], entry.get('map')) if isinstance(entry, dict) else entry
    folder = pathlib.Path(folder or opened)
    if opened and not folder.is_dir():
        folder = opened                                                         # --dry: its planes are counted there
    if not folder.is_dir() or placed and not pathlib.Path(placed).is_file():
        sys.exit(f'the shots of {given.label}, or its placement, are not there. Nothing was started')

store = pathlib.Path(given.store).resolve()
os.environ |= {'BENCH_STORE': str(store), 'BENCH_HOME': str(store / 'home'), 'BENCH_PROGRAM': str(program),
               'BENCH_LANE': os.environ.get('BENCH_LANE') or 'real-fill', 'PYTHONDONTWRITEBYTECODE': '1'}
if given.share:
    os.environ.pop('BENCH_MEASURED', None)
else:
    os.environ['BENCH_MEASURED'] = str(store / 'measured')
import bench                                                                    # noqa: E402
from bench import pace, render, whole                                           # noqa: E402

switches = dict(s.split('=', 1) for s in given.set)
render.marks(switches)                                                          # refuses a name or a value that the register lacks
size = 200 if given.trial else given.size or 800
said = lambda: whole.foretell(folder, bench.PACE | bench.RENDER | switches, 'fill', program, (size,))
if given.dry:
    print(f'{program.name}: SHA-256 {its}')
    if folder:
        cost = said()
        n = cost.planes or whole.shots(folder)
        print(f'{given.label}: {whole.words(cost)}.\nIt starts at once where this PC can promise {cost.room:.1f} GB. Else it looks on for {pace.WATCH_S / 60:.0f} minutes, and '
              f'{cost.least:.1f} are enough, with as much again as other programs took at the most in that time. {cost.free:.0f} must be free. Now: {pace.room()[0]:.1f} and {pace.available():.1f}.\n'
              f'The window at {given.at[0]}, {given.at[1]}, {size} wide, takes {"about" if cost.planes else "up to"} {whole.window_gb(size, n):.0f} GB of the disk'
              + ('' if cost.planes else f', if each of the {n} shots there is a plane of its own: nobody wrote down which are') + ('. The shots are not at hand: it was reckoned '
              'by the planes of the window, and whether this stack was measured before is not known' if folder == opened else '') + f'. BENCH_LOCKS is {"set" if os.environ.get("BENCH_LOCKS") else "NOT SET, and must be"}')
    sys.exit()
try:
    whole.places()                                                              # before anything is written there
except ValueError as why:
    sys.exit(f'Nothing was started: {why}')
(store / 'home').mkdir(parents=True, exist_ok=True)
if given.trial:
    m = bench.made_stack()
    folder, job = m.stack, lambda: bench.window(m.stack, at=m.places['pit'], size=size, switches=switches)
else:
    job = lambda: bench.window(folder, at=given.at, size=size, map=placed, switches=switches)
w = bench.attend(job, given.hours, beside=given.beside, stop=given.stop)
print(f'kept as {w.folder.name}, {len(w.numbers)} planes, up to {w.worst} sensor steps from the whole render')
print(f'the trace: {bench.attend.trace}')
print('the next forecast:', whole.words(said()))
print('took', json.dumps(bench.attend.last))
