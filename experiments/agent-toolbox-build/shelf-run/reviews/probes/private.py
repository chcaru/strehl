"""Private words of the reviewer's own making in a kept recipe, in a run of a card and in a study: where do they come out?

    python private.py ROOM RUN_TREE        ROOM: a new folder. RUN_TREE: a copy where every program is signed, for `--run`

It uses the made beetle of scripts/test-studies.py. A word that comes out in the person's own folders is no leak: what counts is a row, the
shelf, a study's own files and what is printed.
"""
import contextlib, importlib.util, io, json, os, pathlib, shutil, subprocess, sys
if os.environ.get('MEMGUARD'):
    sys.path.insert(0, os.environ['MEMGUARD']); import memguard; memguard.limit(2.5)
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parents[5]
room, run_tree = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
room.mkdir(parents=True)
WORDS = ['2031-02-07-0412-zylvester-attic', 'Wilhelmina Quackenbush', 'zylvester', 'Quackenbush', 'orchidvault', '51.48N 7.21E', '+49 231 5550199', 'QX7Z-attic-key-0099']
here = room / WORDS[0]; here.mkdir()
os.environ.update(BENCH_SHELF=str(room / 'own'), BENCH_STORE=str(room / 'store'), BENCH_HOME=str(room / 'far/home'), STREHL_TEST_TMP=str(room / 'tests'))
for d in ('own', 'store', 'far/home', 'tests'): (room / d).mkdir(parents=True)
spec = importlib.util.spec_from_file_location('made', HERE / 'scripts/test-studies.py'); T = importlib.util.module_from_spec(spec); sys.path.insert(0, str(HERE / 'scripts')); spec.loader.exec_module(T)
import numpy as np
from importlib import import_module
S = import_module('bench.shelf')


def where(name, folder, said):
    text = {'what is printed': said} | {f.relative_to(folder).as_posix(): f.name + '\n' + f.read_bytes().decode('latin-1') for f in sorted(folder.rglob('*')) if f.is_file()}
    hits = {n: [w for w in WORDS if w.lower() in t.lower() or w.lower() in n.lower()] for n, t in text.items()}
    print(f'{name}: {len(text) - 1} files;', {n: h for n, h in hits.items() if h} or 'none of the words')


# 1. a kept recipe with a word in each field, and in a name of a field, of a file and of a table
d = here / 'kept orchidvault'; d.mkdir()
q = json.dumps
(d / f'{WORDS[3]}.py').write_text(f'"""{WORDS[1]} at {WORDS[5]}"""\nprint({WORDS[6]!r})\n', 'utf-8')
(d / 'make.py').write_text('print(1)\n'); (d / 'shots.json').write_text(q([str(here / 'one.ARW'), WORDS[7]]))
(d / 'recipe.toml').write_text('\n'.join([f'name = {q(WORDS[2])}', f'what = {q("A beetle of " + WORDS[1])}', f'bench = {q(str(here))}', f'{q(WORDS[4])} = {q(WORDS[7])}', '[[merge]]', f'name = {q(WORDS[0])}',
    '[merge.switches]', 'STREHL_PYRAMID_COARSE_EVIDENCE = "relative-contrast"', f'STREHL_{WORDS[3].upper()} = {q(WORDS[4])}',
    '[[row]]', f'name = {q("soft floor for " + WORDS[1])}', f'why = {q("a black ground, " + WORDS[5])}', f'program = {q(WORDS[3] + ".py")}', f'arguments = [{q(str(here))}]', f'reads = [{q(WORDS[0] + ".tiff")}]', f'mark = {q(WORDS[6])}']) + '\n', 'utf-8')
for n, more in enumerate(({'subject': 'weevil'}, {'subject': 'weevil', 'mark': WORDS[2]}, {'subject': WORDS[1]}, {'subject': WORDS[0]}, {'subject': 'weevil', 'mark': WORDS[7]}, {})):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try: got = S.put(d, **more)
        except Exception as why: print(type(why).__name__, why); got = None
    where(f'put, typed: {more} -> {[r["tool"] for r in got] if got else "refused or no row"}', room / 'own', out.getvalue())
    shutil.rmtree(room / 'own'); (room / 'own').mkdir()

# 2. a run of a card
light = T.beetle(); light = (light[0] + light[1]).astype(np.float32); np.save(here / 'zylvester.npy', light)
p = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(run_tree / 'scripts/shelf.py'), '--run', 'spotlight', str(here / 'zylvester.npy'), str(room / 'run'), 'spot=(400,500,80)'], capture_output=True, text=True, encoding='utf-8')
print('--run ends with', p.returncode); where('a run of a card', room / 'run', p.stdout + p.stderr)

# 3. two studies of it
bench = import_module('bench'); photo = T.tiff(here / 'zylvester.tif', light * .01, master=True)
for study in ('star-chart', 'silver-under-ink'):
    out = io.StringIO()
    with contextlib.redirect_stdout(out): got = bench.studies(study, on=bench.stack(str(photo)))
    made = room / 'made' / study; made.mkdir(parents=True)
    for f in got.files: shutil.copy2(f, made)
    where(f'{study}: what it made', made, ''); where(f'{study}: all that lies beside', got.folder, out.getvalue())
where('the page over all of them', room / 'far/home/studies', '')
