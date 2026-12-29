"""Round five: changes that the source test does not see. It reads the source and the test's own reader; nothing planted is run."""
import importlib.util, os, sys
from pathlib import Path
TREE = Path(os.environ.get('TREE_OF', r'C:\strehl-scratch\impl\wt\tb-review-stackrecipe\scripts'))
s = importlib.util.spec_from_file_location('t', TREE / 'test-bench-withstack.py'); T = importlib.util.module_from_spec(s); s.loader.exec_module(T)
LINES = """getattr(os, 'unlink')(p)|getattr(os, 'unl' + 'ink')(p)|from os import unlink as u; u(p)|from os import unlink; unlink(p)|import os as o; o.unlink(p)|from shutil import rmtree as r; r(p)|import shutil as sh; sh.rmtree(p)
f = p.unlink; f()|list(map(os.unlink, [p]))|[*map(pathlib.Path.unlink, [p])]|import functools; functools.partial(open, p, 'w')()|import atexit; atexit.register(os.unlink, p)|threading.Thread(target=os.unlink, args=(p,)).start()
os.system('del ' + p)|os.popen('del ' + p)|subprocess.run(['cmd', '/c', 'del', p])|subprocess.Popen(['x'])|import asyncio; asyncio.create_subprocess_exec('cmd', p)|__import__('os').unlink(p)|import importlib; importlib.import_module('os').unlink(p)
open(p, 'w' if a else 'r')|open(p, *['w'])|open(p, **{'mode': 'w'})|import io; io.open(p, 'w')|import codecs; codecs.open(p, 'w')|import gzip; gzip.open(p, 'wb')|own = pathlib.Path(p); own.open('wb')|mine = p; mine.open('wb')|open(p, 'rb', opener=lambda x, f: os.open(x, 1))
zipfile.ZipFile(p, 'w')|import sqlite3; sqlite3.connect(p)|tifffile.TiffWriter(p)|import tarfile; tarfile.TarFile(p, 'w')|import logging; logging.FileHandler(p)|from logging import FileHandler; FileHandler(p)|import shelve; shelve.open(p)|import dbm; dbm.open(p, 'c')
Image.fromarray(a).save(p)|import cv2; cv2.imwrite(p, a)|import cv2; cv2.FileStorage(p, 1)|import h5py; h5py.File(p, 'w')|import cProfile; cProfile.run('1', p)|import tracemalloc; tracemalloc.take_snapshot().dump(p)|import faulthandler; faulthandler.enable(p)
from .photograph import write_it; write_it(p)|render.fold(p, out=p)|render.watched([a], {}, p)|render.note(p)|loosen.take(p)|q = lay; q.lay(p, q)|lay._lay(p)|vars(os)['unlink'](p)|os.__dict__['unlink'](p)|ctypes.windll.kernel32['DeleteFileW'](p)|ctypes.WinDLL('kernel32').SetFileAttributesW(p, 1)""".replace('\n', '|').split('|')
for name, own in (('withstack.py', ''), ('withstack_make.py', 'Own')):
    text, slip = (TREE / 'bench' / name).read_text('utf-8'), []
    base = len(T.Case.hands(text, own=own)) if hasattr(T.Case, 'hands') else None
    cls = next(c for c in vars(T).values() if isinstance(c, type) and hasattr(c, 'hands')); base = len(cls.hands(text, own=own))
    for line in LINES:
        if len(cls.hands(text + f'\n\ndef planted(p, q, a, b, m, mode):\n    {line}\n', own=own)) == base: slip.append(line)
    print(f'{name}: {len(LINES)} lines, {len(LINES) - len(slip)} seen, {len(slip)} not:'); print('\n'.join('    ' + x for x in slip))
# the same in the class Own itself: only a few words are looked for there
print('and a line in another file of the bench (render.py, closed.py, photograph.py), called from here: no test reads those files')
