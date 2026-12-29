"""No call of the round may write in a folder of shots or in the library: each `save`, `sheet`, `files` and the store itself aimed at made ones. python -B readonly.py"""
import contextlib
import hashlib
import importlib
import io
import os
import pathlib
import sys
import tempfile
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(2.5)
sys.path.insert(0, os.environ.get('PROBE_BENCH', str(pathlib.Path(__file__).resolve().parents[5] / 'scripts')))
T = importlib.import_module('test-bench-near')
import bench                                                                    # noqa: E402
from unittest import mock                                                       # noqa: E402
np, HAIR = T.np, T.HAIR
top = pathlib.Path(tempfile.mkdtemp(dir=os.environ['TEMP']))
shots = top / 'made-shots'
(shots / 'deeper').mkdir(parents=True)
for k in range(12):
    (shots / f'DSC{k:05d}.ARW').write_bytes(b'II*\0' + bytes([k]) * 999)
(shots / 'deeper' / 'note.txt').write_text('x')
library = pathlib.Path(os.environ['LOCALAPPDATA']) / 'strehl' / 'made-library'
library.mkdir(parents=True, exist_ok=True)
(library / 'one.json').write_text('{}')
look = lambda: {str(p): (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest()) for f in (shots, library) for p in f.rglob('*') if p.is_file()}
before = look()
F = T.ThroughAFinish
F.setUpClass()
C = T.Speck
C.setUpClass()
w, true, broken = C.w, C.true, C('high').broken()
fell, near_, sharp_, grid = bench.fallen(broken, true, shots=w), bench.nearer(broken, true, (*HAIR, 34), shots=w), bench.sharpest(w), bench.lost(w, at='grid', master=broken)
got = T.quiet(F.t.lay, (F.w, 20, (150, 260, 24)), bare=True)
for name, there in (('shots', shots), ('deeper in shots', shots / 'deeper'), ('a new folder in shots', shots / 'new'), ('library', library)):
    for what, call in (('fallen.save', lambda f: fell.save(f / 'a.png')), ('nearer.save', lambda f: near_.save(f / 'a.json')), ('sharpest.save', lambda f: sharp_.save(f / 'b.png')), ('lost.sheet', lambda f: grid.sheet(f / 'c.png')),
                       ('lost.save', lambda f: grid.save(f / 'd.png')), ('through.files', lambda f: got.files(f)), ('through.save', lambda f: got.save(f / 'e.png'))):
        try:
            call(there)
            print(f'{what} into {name}: WROTE')
        except Exception as why:
            print(f'{what} into {name}: refused, {type(why).__name__}: {str(why)[:90]!r}'.replace(str(top), 'TOP'))
G = importlib.import_module('bench.grid')
for name, there in (('shots', shots), ('library', library)):
    with mock.patch.dict(os.environ, {'BENCH_STORE': str(there)}), mock.patch.object(G, 'LARGE', 0):
        try:
            bench.lost(bench.Window(w.folder, w.program, w.store, w.turn), at='grid', master=broken)
            print(f'lost with BENCH_STORE = {name}: gave an answer')
        except Exception as why:
            print(f'lost with BENCH_STORE = {name}: refused, {type(why).__name__}: {str(why)[:100]!r}')
after = look()
print('nothing changed in shots and library:', before == after, '; new files:', sorted(set(after) - set(before)))
C.tearDownClass()
F.tearDownClass()
import shutil                                                                   # noqa: E402
shutil.rmtree(top)
shutil.rmtree(library.parent)
