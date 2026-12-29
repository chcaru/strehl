"""The one clean fill of the black jewel beetle's place, ready to go: nothing is typed by hand.

    python -B clean-fill.py              looks only: the flag, the room, the disk, other programs, the program's hash, the placement. It opens no shot and starts nothing
    python -B clean-fill.py --go         the same look, then the dry run, then the look again, then ONE fill, attended

It refuses while the quiet flag stands, under 45 GB of room, under 45 GB of disk, beside the PC's other heavy work, and when the new store is there already: so it fills once and never twice.
`--go` is for the day on which the coordinator has written that it may.

What counts as the PC's other heavy work stands in a file outside the repository, one name a line. The environment variable FILL_BESIDE names that file, and without it `--go` is refused.

Where the shots lie is said by no kept window: it keeps their fingerprints alone. The record of the four shot groups beside the chosen render names them, and that is read here. They count as the same
shots when their number is the window's and all lie in one folder, and when the placement has the fingerprint that the window wrote down. After the fill the fingerprints of all shots are held against
the older window's. No folder's name is printed: real-fill.py makes labels of them, and the list that it reads is removed at the end."""
import argparse, hashlib, json, os, pathlib, re, shutil, subprocess, sys                 # noqa: E401
sys.stdout.reconfigure(line_buffering=True)
G = pathlib.Path('G:/strehl-work/qf-mends2')
HERE = pathlib.Path(__file__).resolve().parent
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
STORE = G / 'store-clean'
PROGRAM, SHA = 'G:/strehl-work/help-run/bin/strehl-main-f09ec43b3.exe', 'de6b1b86df55'
RENDER = pathlib.Path('G:/strehl-work/qf-pitcard/whole/beetle-unset')            # the chosen merge
OLDER = pathlib.Path('G:/strehl-work/tb3-window/store3/beetle')                  # the window that an older program filled: read only
AT, SIZE, ROOM_GB, DISK_GB = (4368, 3856), 800, 45, 45                          # the call's 800 px: the engine keeps 2592 x 2592 round them, as in the older window
SWITCHES = 'STREHL_SITE_HITS=reject', 'STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast', 'STREHL_GLINT_LAYER_RING=layer'
BESIDE = os.environ.get('FILL_BESIDE', '')                                      # a file outside the repository with the names of the PC's other heavy work, one a line


def sha(file):
    return hashlib.sha256(pathlib.Path(file).read_bytes()).hexdigest()


def others():
    """The names of the PC's other heavy work, or none where the file is not given, not there or empty."""
    file = pathlib.Path(BESIDE)
    names = file.read_text('utf-8').split('\n') if BESIDE and file.is_file() else []
    return sorted({n.strip().lower().removesuffix('.exe') for n in names} - {''})


def refused():
    """Every reason not to start now."""
    out = []
    if (LOCKS / 'quiet.flag').exists():
        out.append('the quiet flag stands')
    said = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', 'C:/strehl-scratch/impl/root/mem.ps1'], capture_output=True, text=True).stdout
    room = float((re.search(r'room_gb=([\d.]+)', said) or [0, '0'])[1])
    if room < ROOM_GB:
        out.append(f'{room:.1f} GB of room, and {ROOM_GB} are asked')
    if (free := shutil.disk_usage(G).free / 1e9) < DISK_GB:
        out.append(f'{free:.0f} GB of disk, and {DISK_GB} are asked')
    runs = {line.split('","')[0].strip('"').lower().removesuffix('.exe') for line in subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout.splitlines()}
    if not (names := others()):
        out.append("FILL_BESIDE names no file with the PC's other heavy work")
    if some := runs & set(names):
        out.append(f"the PC's other heavy work runs, {len(some)} of {len(names)} names")
    if STORE.exists():
        out.append('the new store is there already: one fill was started, and there is no second')
    if not sha(PROGRAM).startswith(SHA):
        out.append('the kept program is another one')
    print(f'the look: {room:.1f} GB of room, {free:.0f} GB of disk, ' + ('refused: ' + '; '.join(out) if out else 'nothing speaks against it'))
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
bad = refused()
folder, about = shots()
if bad or not go:
    sys.exit(f'Nothing was started{": " + "; ".join(bad) if bad else ". With --go it fills"}')
private = G / 'tmp' / 'clean-fill-stacks.json'
env = {**os.environ, 'BENCH_LOCKS': str(LOCKS), 'BENCH_LANE': 'qf-mends2', 'OPENBLAS_NUM_THREADS': '4', 'OMP_NUM_THREADS': '4', 'PYTHONDONTWRITEBYTECODE': '1',
       **{n: str(G / 'appdata') for n in ('LOCALAPPDATA', 'APPDATA')}, **{n: str(G / 'tmp') for n in ('TEMP', 'TMP')}}
call = [sys.executable, '-B', '-u', str(HERE.parents[1] / 'agent-toolbox-build/whole-jobs-2/real-fill.py')]
rest = ['--stacks', str(private), '--label', 'the-black-jewel-beetle', '--at', *map(str, AT), '--size', str(SIZE), '--store', str(STORE), '--program', PROGRAM, '--sha256', SHA, '--hours', '1',
        '--stop', str(G / 'tmp/clean-fill-stop'), '--beside', *others(), *(x for s in SWITCHES for x in ('--set', s))]
try:
    private.write_text(json.dumps({'stacks': {'the-black-jewel-beetle': {'path': folder, 'map': str(OLDER / 'map.txt')}}}), 'utf-8')
    dry = subprocess.run([*call, '--dry', *rest], env=env)
    if dry.returncode or refused():
        sys.exit(f'the dry run ended with {dry.returncode}, or the second look refused. No fill was started')
    run = subprocess.Popen([*call, *rest], env=env)
    (G / 'tmp/clean-fill.pid').write_text(str(run.pid))                          # the one number by which this fill may be stopped
    print('the fill runs as process', run.pid)
    if run.wait():
        sys.exit(f'the fill ended with {run.returncode}. It is not tried again')
finally:
    private.unlink(missing_ok=True)
made = [p for p in STORE.rglob('window.json')]
for p in made:
    new = json.loads(p.read_text('utf-8'))
    print(json.dumps({'window': p.parent.relative_to(G).as_posix(), 'the same shots as in the older window': new['stack'] == about['stack'], 'planes': len(new['frames']), 'rect': new['rect'],
                      'the same rect': new['rect'] == about['rect'], 'the program': new['build'].startswith(SHA), 'switches': {n: v for n, v in new['switches'].items() if n in ' '.join(SWITCHES)}}))
if len(made) != 1:
    sys.exit(f'{len(made)} windows lie in the new store, and one was to be there')
