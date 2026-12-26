"""No rule: the same bytes as another program, for a window fold, a fill, a finish and a whole render, card and processor.

    BENCH_HOME=<a folder of your own> python -B off.py <their strehl> <my strehl> [<kept windows' folder>]

Prints a line for each comparison and ends with 1 if any differs. The last ones are a control: the haze switch on in one of
the two, which must differ. Kept windows are read only; what is folded is removed again. It takes the PC's lock where
BENCH_LOCKS names it.
"""
import hashlib
import os
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
import bench                                                          # noqa: E402
from bench import pace                                                # noqa: E402

HOME = pathlib.Path(os.environ['BENCH_HOME'])
HAZE = 'STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast'
theirs, mine, *kept = (pathlib.Path(a).resolve() for a in sys.argv[1:])
wrong = 0


def sha(file):
    h = hashlib.sha256()
    with open(file, 'rb') as f:
        while block := f.read(1 << 24):
            h.update(block)
    return h.hexdigest()


def run(program, words, more, out):
    env = bench._environment(HOME, bench.RENDER | bench.PACE | more)
    said = ''
    try:
        pace.run([program, *words], env, out / 'log.txt')
    except RuntimeError as why:                     # what a program refuses, both must refuse in the same words
        said = str(why).strip().splitlines()[-1]
    return said, {p.name: sha(p) for p in sorted(out.rglob('*')) if p.suffix in ('.f32', '.tiff', '.bin')}


def held(what, words, more=None, control=None):
    """Both programs over `words`, in which OUT is a folder of each one's own; `control` is added to mine alone."""
    global wrong
    got = []
    for program, extra in ((theirs, []), (mine, control or [])):
        out = pathlib.Path(tempfile.mkdtemp(prefix='off-', dir=HOME))
        try:
            got.append(run(program, [str(a).replace('OUT', str(out)) for a in (*words, *extra)], more or {}, out))
        finally:
            shutil.rmtree(out)
    (said, files), (said_too, mine_too) = got
    same = bool(files) and files == mine_too and said == said_too
    wrong += same == bool(control)
    print(f'{what:<52} {len(files)} files, {"the same" if same else "ANOTHER"}'
          f'{" (a control: it must be another)" if control else ""}  {next(iter(mine_too.values()), "")[:12]}  {said_too}',
          flush=True)


made = bench.made_stack()
x, y = made.places['pit']
place = f'{x - 150},{y - 150},300,300,1'
store = HOME / 'store'
store.mkdir(exist_ok=True)
with pace.held('s3 off bytes, made stack', 20):
    for fold in ('auto', 'off'):
        where = 'card' if fold == 'auto' else 'processor'
        whole = ('stack', made.stack, '--merge', 'pyramid', '--srgb', '--out', 'OUT/photo.tiff', '--linear-master', 'OUT/m.tiff')
        held(f'made stack, whole render and fill, {where}', (*whole, '--keep-window', place, '--window-store', 'OUT/store'),
             {'STREHL_GPU_FOLD': fold})
    # A window of each one's fill, so that both read the same files.
    for whose, program in (('their', theirs), ('my', mine)):
        w = bench.window(made.stack, at=(x, y), size=300, store=store, program=program)
        for on in ('card', 'processor'):
            held(f'made window of {whose} fill, fold and finish, {on}',
                 ('window', w.folder, '--as-filled', '--on', on, '--filled-by', w.build, '--finish', '--out', 'OUT/f'))
for folder in sorted(p for p in kept[0].glob('*') if (p / 'window.json').is_file()) if kept else []:
    build = bench.Window(folder, mine, store).build
    with pace.held(f's3 off bytes, {folder.name}', 20):
        for sets in ([], ['--set', HAZE]):
            held(f'{folder.name}, fold, {"haze switch" if sets else "defaults"}, both',
                 ('window', folder, '--on', 'both', '--filled-by', build, *sets, '--out', 'OUT/f'))
        held(f'{folder.name}, fold, card', ('window', folder, '--filled-by', build, '--out', 'OUT/f'), control=['--set', HAZE])
print('ALL AS THEY SHOULD BE' if not wrong else f'{wrong} WRONG')
sys.exit(bool(wrong))
