"""The one clean fill of the black jewel beetle's place, ready to go: nothing is typed by hand.

    python -B clean-fill.py              looks only: the flag, the room, the disk, other programs, the program's hash, the placement. It opens no shot and starts nothing
    python -B clean-fill.py --go         the same look, then the forecast, then the look again, then ONE fill, attended, for at most an hour of waiting

It refuses while the quiet flag stands, under 34 GB of room, under 45 GB of disk, while the PC's other heavy work is at work, and when the new store is there already: so it fills once and never twice.
`--go` is for the day on which the coordinator has written that it may.

BENCH_LOCKS must name the lock folder of the PC. What counts as the PC's other heavy work stands in a file outside the repository, one name a line. The environment variable FILL_BESIDE names that
file. Without either the fill is refused. A program that only lies there keeps nothing back. The look takes half a minute and asks by the bench's own rule: at work is one that is new since the look
began, one that computed for over half a second of the thirty, or some whose memory moved by half a GB. Then the bench asks the same names by the same rule until the engine starts, and wants to have
seen them rest for ten minutes. Work in that time, or in the wait for room, begins the ten minutes anew. So the engine starts ten minutes after the script at the earliest.

The engine works with three switches that change no pixel and save memory: fewer shots are decoded, read ahead and merged at one time. The bench's own half hour of looking on is off, because a figure
for the room is named. The guard of the bench still ends the job where the PC can promise less than 3 GB more, and then no window is kept.

Where the shots lie is said by no kept window: it keeps their fingerprints alone. The record of the four shot groups beside the chosen render names them, and that is read here. They count as the same
shots when their number is the window's and all lie in one folder, and when the placement has the fingerprint that the window wrote down. After the fill the fingerprints of all shots are held against
the older window's. No folder's name is printed: a label stands in its place."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(4)                                                               # this process alone, and not the engine that it starts
import argparse, contextlib, hashlib, json, os, pathlib, re, shutil, time                   # noqa: E401,E402
G = pathlib.Path('G:/strehl-work/qf-mends2')
HERE = pathlib.Path(__file__).resolve().parent
STORE = G / 'store-clean'
PROGRAM, SHA = 'G:/strehl-work/help-run/bin/strehl-main-f09ec43b3.exe', 'de6b1b86df55'
RENDER = pathlib.Path('G:/strehl-work/qf-pitcard/whole/beetle-unset')            # the chosen merge
OLDER = pathlib.Path('G:/strehl-work/tb3-window/store3/beetle')                  # the window that an older program filled: read only
AT, SIZE, DISK_GB = (4368, 3856), 800, 45                                       # the call's 800 px: the engine keeps 2592 x 2592 round them, as in the older window
ROOM_GB = 34                                                                    # the figure agreed for one whole render at a time, attended, with SPARING. This place is reckoned at 28 to 30.5
SPARING = {'STREHL_DECODE_THREADS': '3', 'STREHL_READ_AHEAD_MB': '512', 'STREHL_PYRAMID_WORKERS': '1'}      # change no pixel, and not the window's name
SWITCHES = {'STREHL_SITE_HITS': 'reject', 'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast', 'STREHL_GLINT_LAYER_RING': 'layer'}
BESIDE = os.environ.get('FILL_BESIDE', '')                                      # a file outside the repository with the names of the PC's other heavy work, one a line
OTHERS = "the PC's other heavy work"


class Labels:
    """A stream that prints a label where a line names a place or a program that is nobody's business. `known`: [(path or name, label)], the longest first."""

    def __init__(self, under, known):
        self.under, self.labels = under, [label for _, label in known]
        self.form = re.compile('|'.join(r'((?<![^\W_])' + r'[\\/]+'.join(re.escape(p) for p in re.split(r'[\\/]+', at)) + r'(?![^\W_]))' for at, _ in known) or '(?!)', re.I)

    def write(self, text):
        return self.under.write(self.form.sub(lambda m: self.labels[m.lastindex - 1], text))

    def __getattr__(self, name):
        return getattr(self.under, name)


def hide(known):
    known = sorted({(str(at).rstrip('\\/'), label) for at, label in known if str(at)}, key=lambda its: -len(its[0]))
    sys.stdout, sys.stderr = Labels(sys.__stdout__, known), Labels(sys.__stderr__, known)


def sha(file):
    return hashlib.sha256(pathlib.Path(file).read_bytes()).hexdigest()


def others():
    """The names of the PC's other heavy work, or none where the file is not given, not there or empty."""
    file = pathlib.Path(BESIDE)
    names = file.read_text('utf-8').split('\n') if BESIDE and file.is_file() else []
    return sorted({n.strip().lower().removesuffix('.exe') for n in names} - {''})


def work(names):
    """(how many of these names are there, whether one of them is at work), by the bench's own rule and over its own time between two looks."""
    look = pace.Idle(names)
    look.works()
    began = look.since
    time.sleep(pace.IDLE_LOOK_S + .5)
    look.works()
    there = set()
    for p in psutil.process_iter():
        with contextlib.suppress(psutil.Error):
            there.add(p.name().lower().removesuffix('.exe'))
    return len(there & set(names)), look.since != began


def refused():
    """Every reason not to start now."""
    names = others()
    there, busy = work(names) if names else (0, False)                          # first, for it takes half a minute, and the rest shall be fresh
    out, locks = [], os.environ.get('BENCH_LOCKS')
    if not locks or not pathlib.Path(locks).is_dir():
        out.append('BENCH_LOCKS names no lock folder')
    elif (pathlib.Path(locks) / 'quiet.flag').exists():
        out.append('the quiet flag stands')
    if named := [n for n in ('BENCH_NEED_GB', 'BENCH_SPARE_GB', 'BENCH_FREE_GB') if os.environ.get(n)]:
        out.append(f'{", ".join(named)} is set: take that away first')
    room = pace.room()[0]                                                       # what the bench itself will ask
    if room < ROOM_GB:
        out.append(f'{room:.1f} GB of room, and {ROOM_GB} are asked')
    if (free := shutil.disk_usage(G).free / 1e9) < DISK_GB:
        out.append(f'{free:.0f} GB of disk, and {DISK_GB} are asked')
    if not names:
        out.append(f'FILL_BESIDE names no file with {OTHERS}')
    if busy:
        out.append(f'{OTHERS} is at work, {there} of {len(names)} names are there')
    if STORE.exists():
        out.append('the new store is there already: one fill was started, and there is no second')
    if not sha(PROGRAM).startswith(SHA):
        out.append('the kept program is another one')
    rest = f'{there} of {len(names)} names of {OTHERS} {"is" if there == 1 else "are"} there and at rest, ' if there and not busy else ''
    print(f'the look: {room:.1f} GB of room, {free:.0f} GB of disk, {rest}' + ('refused: ' + '; '.join(out) if out else 'nothing speaks against it'), flush=True)
    return out


def shots():
    """The folder of the shots by the chosen render's own record, and why it is the window's. The folder is not opened here."""
    about, groups = json.loads((OLDER / 'window.json').read_text('utf-8')), json.loads((RENDER / 'result.four-shot-groups.json').read_text('utf-8'))
    folders = {str(pathlib.PureWindowsPath(g['member1']).parent) for g in groups['groups']}
    if len(folders) != 1 or folders != {str(pathlib.PureWindowsPath(groups['capture']))}:
        sys.exit('the record of the groups names more than one folder. Nothing was started')
    if len(groups['groups']) != len(about['stack']):
        sys.exit(f'{len(groups["groups"])} groups in the render and {len(about["stack"])} in the window. Nothing was started')
    if sha(OLDER / 'map.txt') != about['map_sha256']:
        sys.exit('the placement beside the window is not the one that it was filled with. Nothing was started')
    x, y, wide, high = about['place']                                            # as it lies: this call's place, turned
    if (wide, high) != (SIZE, SIZE) or (y + high // 2, 9504 - x - wide // 2) != AT:
        sys.exit('the older window is of another place than this call. Nothing was started')
    print(f'the shots: {len(groups["groups"])} groups in one folder, as many as in the window; the placement has the fingerprint that the window wrote down')
    return folders.pop(), about


ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ask.add_argument('--go', action='store_true')
go = ask.parse_args().go
for name in [n for n in os.environ if n.startswith('STREHL_')]:                 # the engine gets what stands here, and nothing that the shell had
    del os.environ[name]
os.environ |= {'BENCH_STORE': str(STORE), 'BENCH_HOME': str(STORE / 'home'), 'BENCH_MEASURED': str(STORE / 'measured'), 'BENCH_PROGRAM': PROGRAM, 'BENCH_LANE': 'qf-mends2',
               'BENCH_ROOM_GB': str(ROOM_GB), 'PYTHONDONTWRITEBYTECODE': '1', **{n: str(G / 'appdata') for n in ('LOCALAPPDATA', 'APPDATA')}, **{n: str(G / 'tmp') for n in ('TEMP', 'TMP')}}
sys.path.insert(0, str(HERE.parents[2] / 'scripts'))                            # this tree's own bench
sys.dont_write_bytecode = True
import psutil                                                                   # noqa: E402
import bench                                                                    # noqa: E402
from bench import pace, render, whole                                           # noqa: E402
bench.PACE.update(SPARING)
hide([(n, f'<{OTHERS}>') for n in others()])
render.marks(SWITCHES)                                                          # refuses a name or a value that the register lacks
bad = refused()
folder, about = shots()
at = pathlib.Path(folder)
hide([(n, f'<{OTHERS}>') for n in others()] + [(p, label) for q, label in ((at, '<the shots>'), (at.parent, '<the folder above the shots>')) for p in (q, q.name)])
print(f'it asks: a place of {SIZE} px at {AT[0]}, {AT[1]}; {ROOM_GB} GB of room; ' + ', '.join(f'{k}={v}' for k, v in (bench.PACE | SWITCHES).items()) + f'; program {SHA}')
if bad or not go:
    sys.exit(f'Nothing was started{": " + "; ".join(bad) if bad else ". With --go it fills"}')

cost = whole.foretell(folder, bench.PACE | bench.RENDER | SWITCHES, 'fill', PROGRAM, (SIZE,))      # the first look into the folder of the shots: names and the journal
print(f'the forecast: {whole.words(cost)}. It asks for {cost.room:.1f} GB of room and {cost.free:.0f} GB free, and {pace.available():.1f} are free now', flush=True)
if cost.under or cost.room != ROOM_GB or refused():
    sys.exit('the bench expects more than the figure that was agreed, or the second look refused. No fill was started')
(STORE / 'home').mkdir(parents=True)
(G / 'tmp/clean-fill.pid').write_text(str(os.getpid()))                          # the one number by which this fill may be stopped
print('the fill runs in process', os.getpid(), flush=True)
try:
    w = bench.attend(lambda: bench.window(folder, at=AT, size=SIZE, map=str(OLDER / 'map.txt'), store=str(STORE), switches=SWITCHES, program=PROGRAM), 1,
                     beside=others(), stop=G / 'tmp/clean-fill-stop')
finally:
    print('WHAT IT TOOK:', json.dumps(bench.attend.last), flush=True)               # private_gb is the peak of the engine's memory. Three more fills wait for this line
    (G / 'tmp/clean-fill-took.json').write_text(json.dumps(bench.attend.last), 'utf-8')
new = json.loads((w.folder / 'window.json').read_text('utf-8'))
print(json.dumps({'window': w.folder.relative_to(G).as_posix(), 'the same shots as in the older window': new['stack'] == about['stack'], 'planes': len(new['frames']), 'rect': new['rect'],
                  'the same rect': new['rect'] == about['rect'], 'the program': new['build'].startswith(SHA), 'switches': {n: new['switches'].get(n) for n in SPARING | SWITCHES}}))
if len(made := list(STORE.rglob('window.json'))) != 1:
    sys.exit(f'{len(made)} windows lie in the new store, and one was to be there')
