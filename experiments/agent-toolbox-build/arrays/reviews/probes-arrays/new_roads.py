"""The roads that came with main a24c540c0, walked with a stack from arrays: a page pulled apart, its layered file, a study kept beside its photograph, a tool run from its card, rows out of a photograph.

    python new_roads.py SCRIPTS SHOTS STORE       BENCH_PROGRAM, BENCH_HISTORY, BENCH_HOME and BENCH_SHELF set; SHOTS: the folder of made_stack"""
import importlib.util
import json
import os
import pathlib
import shutil
import sys
import tempfile

import numpy as np

scripts, shots, store = sys.argv[1:4]
sys.path.insert(0, scripts)
import bench as b                                                       # noqa: E402

SAYS = "not a camera's"
store = pathlib.Path(store)
store.mkdir(exist_ok=True)
out = pathlib.Path(tempfile.mkdtemp(prefix='new-', dir=store))


def road(name, f):
    try:
        said = f()
    except Exception as e:
        print(f'  ENDED    {name}: {type(e).__name__}: {" ".join(str(e).split())[:300]}', flush=True)
        return
    said = said if isinstance(said, dict) else {'': said}
    for part, words in said.items():
        words = words if isinstance(words, str) else repr(words)
        low = words.lower()
        k = low.find(SAYS)
        print(f'  {"has it " if k >= 0 else "LOST   "}  {name}{", " + part if part else ""}: {" ".join(words[max(0, k - 60) if k >= 0 else 0:][:170].split())}', flush=True)


road_file = pathlib.Path(scripts).parent / 'experiments/agent-toolbox-build/arrays/roads.py'
spec = importlib.util.spec_from_file_location('roads', road_file)
kept, sys.argv = sys.argv, ['roads.py']
roads = importlib.util.module_from_spec(spec)
spec.loader.exec_module(roads)
sys.argv = kept
w = roads.on_black(b)
S = b.stack(w.folder)
C = b.stack('made')


def page(of, what, name, **k):
    with b.compose(of, name, page=(90, 90)) as c:
        c.pane('disc', what, box=(5, 5, 60, 60))
        c.pane('a word', 'glints', on='disc', at=(300, 300), source='seen')
    return c


def layered(c, file):
    f = c.write(file)
    p = b.panes(f)
    return {'the bytes of the file': pathlib.Path(f).read_bytes().decode('latin-1'), 'what panes prints': repr(p), 'the page itself': repr(c), 'its layer': repr(p['disc'])}


road('a page, a .psd', lambda: layered(page(S, S, 'one'), out / 'one.psd'))




def steps():
    c = b.compose(S, 'steps', S.steps())
    f = c.write(out / 'steps.psd')
    return {'the bytes of the file': pathlib.Path(f).read_bytes().decode('latin-1'), 'what panes prints': repr(b.panes(f)), 'the page itself': repr(c)}


road('a page of its steps, S.steps()', steps)
finished = b.develop(S, {'exposure': .2}, out=out / 'whole.tiff').file
alone = out / 'alone'
alone.mkdir()
shutil.copyfile(finished, alone / 'whole.tiff')
road("a camera's page with the finished file of the stack in a pane, a .psd", lambda: layered(page(C, str(finished), 'three'), out / 'three.psd'))
road("a camera's page with the same file without its record", lambda: repr(page(C, str(alone / 'whole.tiff'), 'four')))

made = {}


def study():
    made['it'] = m = b.studies('silver-under-ink', on=S)
    f = pathlib.Path(m.folder)
    return {'its print': repr(m), 'made.json': (f / 'made.json').read_text('utf-8'), 'version.json': (f / 'version.json').read_text('utf-8')}


road('a study', study)
beside = importlib.import_module('bench.beside')
road('a study, the page over all of them', lambda: beside.view().read_text('utf-8'))
road('a study made again from its own folder', lambda: (pathlib.Path(beside.again(made['it'].folder, out / 'again').folder) / 'made.json').read_text('utf-8'))
road("a camera's study, which must not have it", lambda: (pathlib.Path(b.studies('silver-under-ink', on=C).folder) / 'made.json').read_text('utf-8'))


def tool(name, start, to, **k):
    folder = out / to
    b.use(name, quiet=True).on(start, folder, **k)
    return {'record.json': (folder / 'record.json').read_text('utf-8')}


road('a tool from its card, split on the folder of the stack', lambda: tool('split', w.folder, 'split'))
road('a tool from its card, a line of a merge', lambda: tool('haze', w.folder, 'haze'))
road('a tool from its card, on the finished file', lambda: tool('split', finished, 'split-file'))
def rows():
    before = {f for f in pathlib.Path(os.environ['BENCH_SHELF']).rglob('*')}
    said = str(b.put(S))
    return {'its answer': said, 'written': str(sorted(str(f.name) for f in pathlib.Path(os.environ['BENCH_SHELF']).rglob('*') if f not in before))}


road('rows out of the photograph, put(S)', rows)
road('an offer', lambda: repr(b.offer(S, [b.develop(S, {}, name='plain-one'), b.develop(S, {'exposure': .5}, name='bright-one')], 'Which?')))
