"""One real fill of a new place, attended, with no figure of memory set by hand. For whoever keeps the PC, and for nobody else.

    python -B real-fill.py --dry    ...    checks all that it is given and says the forecast. Starts nothing, takes no lock
    python -B real-fill.py --trial  ...    the same call on the small made stack: proves the call and not the memory
    python -B real-fill.py          ...    the fill

    ... is: --stacks FILE --label NAME --at X Y [--size 800] --store FOLDER --program EXE [--hours 10] [--set NAME=VALUE ...]

FILE is a stacks.json: {"stacks": {NAME: {"path": the shots, "map": the placement}}}, or {NAME: [the shots, the placement]}.
BENCH_LOCKS must name the lock folder of the PC. No lock may be held round this, by whoever starts it either. The last line is what
the fill took. It prints labels and never where the shots lie."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(4)
import argparse, json, os, pathlib                                              # noqa: E401,E402

ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
for name, more in (('--stacks', {}), ('--label', {}), ('--at', {'nargs': 2, 'type': int}), ('--size', {'type': int, 'default': 800}),
                   ('--store', {}), ('--program', {}), ('--hours', {'type': float, 'default': 10.}), ('--set', {'action': 'append', 'default': []})):
    ask.add_argument(name, **more | ({'required': True} if name in ('--store', '--program') else {}))
ask.add_argument('--dry', action='store_true')
ask.add_argument('--trial', action='store_true')
given = ask.parse_args()

named = [n for n in ('BENCH_NEED_GB', 'BENCH_SPARE_GB', 'BENCH_ROOM_GB', 'BENCH_FREE_GB') if os.environ.get(n)]
if named:
    sys.exit(f'{", ".join(named)}: take that away first. This is to show that no figure is needed. Nothing was started')
if not os.environ.get('BENCH_LOCKS') and not given.dry:
    sys.exit('BENCH_LOCKS must name the lock folder of this PC. Nothing was started')
store = pathlib.Path(given.store).resolve()
store.mkdir(parents=True, exist_ok=True)
os.environ |= {'BENCH_STORE': str(store), 'BENCH_HOME': str(store / 'home'), 'BENCH_PROGRAM': str(pathlib.Path(given.program).resolve()),
               'BENCH_LANE': os.environ.get('BENCH_LANE') or 'real-fill', 'PYTHONDONTWRITEBYTECODE': '1'}
(store / 'home').mkdir(exist_ok=True)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
import bench                                                                    # noqa: E402
from bench import pace, render, whole                                           # noqa: E402

switches = dict(s.split('=', 1) for s in given.set)
render.marks(switches)                                                          # refuses a name or a value that the register lacks
if given.trial:
    m = bench.made_stack()
    job, folder = (lambda: bench.window(m.stack, at=m.places['pit'], size=200, switches=switches)), m.stack
else:
    if not (given.stacks and given.label and given.at):
        sys.exit('--stacks, --label and --at are needed. Nothing was started')
    known = json.loads(pathlib.Path(given.stacks).read_text('utf-8'))
    known = known.get('stacks', known)
    if given.label not in known:
        sys.exit(f'{given.label} is not in that file. It has: {", ".join(known)}')
    entry = known[given.label]
    folder, placed = (entry['path'], entry.get('map')) if isinstance(entry, dict) else entry
    if not pathlib.Path(folder).is_dir() or placed and not pathlib.Path(placed).is_file():
        sys.exit(f'the shots of {given.label}, or its placement, are not there. Nothing was started')
    job = lambda: bench.window(folder, at=given.at, size=given.size, map=placed, switches=switches)
said = lambda: whole.foretell(folder, bench.RENDER | switches, 'fill', os.environ['BENCH_PROGRAM'])
if given.dry:
    cost = said()
    print(f'{given.label or "the made stack"}: {whole.words(cost)}.\nIt starts at once where this PC can promise {cost.room:.1f} GB, and where it was steady for '
          f'{pace.WATCH_S / 60:.0f} minutes with {cost.least:.1f}. {cost.free:.0f} must be free. Now: {pace.room()[0]:.1f} and {pace.available():.1f}.\nThe window takes about '
          f'{whole.window_gb(given.size, cost.planes or whole.shots(folder)):.0f} GB of the disk. BENCH_LOCKS is {"set" if os.environ.get("BENCH_LOCKS") else "NOT SET, and must be"}')
    sys.exit()
w = bench.attend(job, given.hours)
print(f'kept as {w.folder.name}, {len(w.numbers)} planes, up to {w.worst} sensor steps from the whole render')
print('the next forecast:', whole.words(said()))
print('took', json.dumps(bench.attend.last))
