"""One real fill of a new place, attended, with no figure of memory set by hand. For whoever keeps the PC, and for nobody else.

    python -B real-fill.py --dry    ...    checks all that it is given, says the program's hash and the forecast. Starts and writes nothing
    python -B real-fill.py --trial  ...    the same call on the small made stack: proves the call and not the memory
    python -B real-fill.py          ...    the fill

    ... is: --stacks FILE --label NAME --at X Y [--size 800] --store FOLDER --program EXE --sha256 HASH [--hours 10] [--set NAME=VALUE ...]
            [--beside NAME ...] [--stop FILE] [--share]

FILE is a stacks.json: {"stacks": {NAME: {"path": the shots, "map": the placement}}}, or {NAME: [the shots, the placement]}.
HASH is the program's SHA-256, or its first twelve letters and more: --dry prints it. Another program is refused.
--beside names the programs of a large build that must have rested for ten minutes. --stop is a file that is not there yet: make it, and
the wait or the fill ends.
It prints labels. Where the shots, the placement or their folder would stand in a line, also in one of the engine's, it says so instead.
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


class Labels:
    """A stream that never says where something lies: the names of the folders come out as labels, however a program wrote them."""

    def __init__(self, under, secret):
        self.under, self.secret = under, [(re.compile(r'(?:[\\/]+[?.][\\/]+)?' + r'[\\/]+'.join(
            re.escape(part) for part in re.split(r'[\\/]+', str(at).rstrip('\\/'))), re.I), label) for at, label in secret]

    def write(self, text):
        for form, label in self.secret:
            text = form.sub(lambda _: label, text)
        return self.under.write(text)

    def __getattr__(self, name):
        return getattr(self.under, name)


ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
for name, more in (('--stacks', {}), ('--label', {}), ('--at', {'nargs': 2, 'type': int}), ('--size', {'type': int, 'default': 800}),
                   ('--store', {}), ('--program', {}), ('--sha256', {'default': ''}), ('--hours', {'type': float, 'default': 10.}),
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
if not given.trial:
    if not (given.stacks and given.label and given.at):
        sys.exit('--stacks, --label and --at are needed. Nothing was started')
    known = json.loads(pathlib.Path(given.stacks).read_text('utf-8'))
    known = known.get('stacks', known)
    if given.label not in known:
        sys.exit(f'{given.label} is not in that file. It has: {", ".join(known)}')
    entry = known[given.label]
    folder, placed = (entry['path'], entry.get('map')) if isinstance(entry, dict) else entry
    folder = pathlib.Path(folder)
    secret = [(at, f'<the {what} of {given.label}>') for at, what in ((folder, 'shots'), (folder.resolve(), 'shots'), (placed, 'placement'),
                                                                     (placed and pathlib.Path(placed).resolve(), 'placement')) if at]
    if len(folder.name) > 8:
        secret.append((folder.name, f'<the shots of {given.label}>'))           # and its name alone
    sys.stdout, sys.stderr = Labels(sys.stdout, secret), Labels(sys.stderr, secret)
    if not folder.is_dir() or placed and not pathlib.Path(placed).is_file():
        sys.exit(f'the shots of {given.label}, or its placement, are not there. Nothing was started')

store = pathlib.Path(given.store).resolve()
os.environ |= {'BENCH_STORE': str(store), 'BENCH_HOME': str(store / 'home'), 'BENCH_PROGRAM': str(program),
               'BENCH_LANE': os.environ.get('BENCH_LANE') or 'real-fill', 'PYTHONDONTWRITEBYTECODE': '1'}
if given.share:
    os.environ.pop('BENCH_MEASURED', None)
else:
    os.environ['BENCH_MEASURED'] = str(store / 'measured')
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
import bench                                                                    # noqa: E402
from bench import pace, render, whole                                           # noqa: E402

switches = dict(s.split('=', 1) for s in given.set)
render.marks(switches)                                                          # refuses a name or a value that the register lacks
size = 200 if given.trial else given.size
said = lambda: whole.foretell(folder, bench.PACE | bench.RENDER | switches, 'fill', program, (size,))
if given.dry:
    print(f'{program.name}: SHA-256 {its}')
    if folder:
        cost = said()
        print(f'{given.label}: {whole.words(cost)}.\nIt starts at once where this PC can promise {cost.room:.1f} GB. Else it looks on for {pace.WATCH_S / 60:.0f} minutes, and '
              f'{cost.least:.1f} are enough, with as much again as other programs took at the most in that time. {cost.free:.0f} must be free. Now: {pace.room()[0]:.1f} and {pace.available():.1f}.\n'
              f'The window takes about {whole.window_gb(size, cost.planes or whole.shots(folder)):.0f} GB of the disk. BENCH_LOCKS is {"set" if os.environ.get("BENCH_LOCKS") else "NOT SET, and must be"}')
    sys.exit()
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
