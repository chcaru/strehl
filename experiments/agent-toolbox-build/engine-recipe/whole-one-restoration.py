"""For the root: the green scarab whole, with one exposure and the sites' differences whole, and the CURE'S restoration.

    python -B whole-one-restoration.py --program EXE --dry        checks everything, renders nothing, takes no lock
    python -B whole-one-restoration.py --program EXE              the render, and then the question below
    python -B whole-one-restoration.py --ask MASTER.tiff          the question alone, of a master that is there

After `qf-scarabglints/whole-on.py`: the same switches, and STREHL_RESTORE_FROM. The question is that lane's first gate, `lie` in
`mix-whole.py`: at three kept windows, does 99 % of the px lie within 0.0005 of the window's own fold? Without the switch it was
0.000629, 0.000948 and 0.000663, and the master was refused.

EXE is a strehl of this branch. An older one would ignore the switch in silence: its bytes are searched for the name, and `render.fold`
counts only a run whose log says that the file was taken. WHOEVER STARTS THIS SETS LOCALAPPDATA AND TEMP to a scratch folder: it sets neither.
BENCH_LOCKS must name the PC's lock folder; BENCH_NEED_GB must not be set; no lock may be held round it. The restoration's record is of a
window that an older build filled, so it does not say its stack, and the engine would refuse it: the copy that is handed in says that it is
of the stack that `stacks.json` calls green-scarab, on this script's word and because the window lies beside that list. It prints labels, switches and fingerprints, never
where the shots lie; `run.json` and `render.log` beside the master do hold that, so they stay on this disk."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(2.5)
import argparse, hashlib, json, os, pathlib                                     # noqa: E401,E402
import numpy as np                                                              # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
G = pathlib.Path(os.environ.get('ENGINE_RECIPE_OUT', 'G:/strehl-work/tb-engine-recipe-whole'))
CURE = pathlib.Path('G:/strehl-work/qf-pitcard/whole/scarab-cure3')
FOLDS, KEPT = pathlib.Path('G:/strehl-work/qf-scarabglints/out'), pathlib.Path('G:/strehl-work/tb3-window/store3')      # read only
WINDOWS = {'scarab-1': 'scarab', 'scarab-2': '300be2a2eb35247acef07706', 'scarab-3': '0d51e8906c6fe35784abf9c0'}
LABEL, MAP, LINE, FROM = 'green-scarab', '99f1f078922988c7', 5e-4, 'STREHL_RESTORE_FROM'
# The finishing record of the window scarab-3. Its kernels give the cure's master there to within 0.000001 of white (README.md, part 4).
RECORD, RECORD_IS = HERE / 'green-scarab.finish.json', 'a829879a97a0c63cb0193852238683fc1007d97b3506a2355c7a4b77fdb7c142'
sha = lambda p: hashlib.file_digest(open(p, 'rb'), 'sha256').hexdigest()


def ask(master):
    """`lie` of `mix-whole.py`, by the same px and the same line. True where the master is the one that the windows foretold."""
    import tifffile
    m, well = tifffile.memmap(master, mode='r'), True
    for name, key in WINDOWS.items():
        x, y, w, h = (2 * v for v in json.loads((KEPT / key / 'window.json').read_text('utf-8'))['rect'])
        left, top = (256 if x else 0), (256 if y else 0)                        # what the lane cut from the window before it kept the fold
        there = np.rot90(np.array(m[y + top:y + h - 256, x + left:x + w - 256]), 1)
        fold = np.load(FOLDS / f'both2-{name}.npy', mmap_mode='r')
        if there.shape != fold.shape:
            raise SystemExit(f'{name}: the fold is {fold.shape} and the master there {there.shape}: another window than this script was written for')
        cut = np.s_[256:-256, 256:-256]
        d = np.abs(there[cut] - fold[cut])[::3, ::3]
        off = float(np.quantile(d, .99)); well &= off <= LINE
        print(f'{name}: 99 % within {off:.6f}, the middle {np.median(d):.6f}, the most {d.max():.4f}: {"holds" if off <= LINE else "OVER THE LINE"}', flush=True)
    print('the gate', 'HOLDS: this master is the windows\' own merge' if well else 'REFUSES this master')
    return well


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--program', type=pathlib.Path); p.add_argument('--dry', action='store_true'); p.add_argument('--ask', type=pathlib.Path)
    a = p.parse_args()
    if a.ask:
        raise SystemExit(0 if ask(a.ask) else 1)
    if not a.program or not a.program.is_file() or FROM.encode() not in a.program.read_bytes():
        raise SystemExit(f'--program must name a strehl that knows {FROM}: nothing was rendered')
    os.environ |= {'BENCH_HOME': str(G / 'home'), 'BENCH_STORE': str(G / 'store'), 'BENCH_LANE': 'tb-engine-recipe', 'PYTHONDONTWRITEBYTECODE': '1'}
    sys.path.insert(0, str(HERE.parents[2] / 'scripts/bench'))
    import render
    text = RECORD.read_bytes().replace(b'\r\n', b'\n')                          # Git may have turned its line ends
    if hashlib.sha256(text).hexdigest() != RECORD_IS:
        raise SystemExit('the restoration is another one: nothing was rendered')
    given = G / f'restoration-{RECORD_IS[:16]}-named.json'                      # by its hash, for the bench knows a render by a switch's words
    theirs = json.loads((CURE / 'run.json').read_text('utf-8'))['set']
    switches = {k: v for k, v in theirs.items() if k != 'STREHL_PYRAMID_PITS'} | {
        'STREHL_PYRAMID_ONE_EXPOSURE': 'on', 'STREHL_SITE_LIFT_DETAIL': 'whole', FROM: str(given)}
    if theirs.get('STREHL_PYRAMID_PITS') != 'two-reads' or len(switches) != len(theirs) + 2:
        raise SystemExit('the cure is not what this script was written for: nothing was rendered')
    stack, placed = json.loads(pathlib.Path('G:/strehl-work/tb3-window/stacks.json').read_text('utf-8'))[LABEL]
    if not sha(placed).startswith(MAP):
        raise SystemExit('the placement map is another one: nothing was rendered')
    render.marks(switches)                                                      # refuses a switch or a value that the register does not know
    print('program', sha(a.program), '| placement', MAP, '| this sets', switches, flush=True)
    if a.dry:
        print('locks:', os.environ.get('BENCH_LOCKS') or 'BENCH_LOCKS IS NOT SET', '| BENCH_NEED_GB:', os.environ.get('BENCH_NEED_GB') or 'not set, right',
              '| the shots are there:', pathlib.Path(stack).is_dir(), '| the windows are there:', all((FOLDS / f'both2-{n}.npy').is_file() for n in WINDOWS),
              '| it will land under', G / 'whole' / LABEL)
        return
    if not os.environ.get('BENCH_LOCKS') or os.environ.get('BENCH_NEED_GB'):
        raise SystemExit('set BENCH_LOCKS to the lock folder, and leave BENCH_NEED_GB unset: nothing was rendered')
    home = G / 'home/stacks.json'; home.parent.mkdir(parents=True, exist_ok=True); given.write_text(json.dumps(json.loads(text) | {'files': render.identity(stack)}), 'utf-8')
    home.write_text(json.dumps({'stacks': {LABEL: {'path': stack, 'map': placed}}, 'closed': []}), 'utf-8')      # on this disk only
    r = render.fold(LABEL, program=str(a.program), switches=switches, out=G / 'whole')
    print('exit', r['exit'], r['stopped'] or 'not stopped', '| the capture is unchanged:', r['capture_unchanged'], '| master', r['master'], '| in', r['folder'])
    if r['exit'] or r['stopped'] or not r['master']:
        raise SystemExit('IT FAILED: its folder keeps the log')
    raise SystemExit(0 if ask(pathlib.Path(r['folder']) / 'master.tiff') else 1)


if __name__ == '__main__':
    main()
