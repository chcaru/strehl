"""Round six: ways of harm that are new, each at a small made stack: once with nobody listening, once under the guard. `before | line`: what comes before the guard."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\wt\tb-review-stackrecipe\scripts')
import os, pathlib, shutil, subprocess, tempfile, threading, contextlib, io, gc, time, zipfile
S = pathlib.Path(r'G:\strehl-work\tb-review-stackrecipe')
LINES = r'''
A|from concurrent.futures import ProcessPoolExecutor as E|e = E(1); e.submit(os.unlink, p).result(); e.shutdown()
A|import multiprocessing as m|t = m.Process(target=os.unlink, args=(p,)); t.start(); t.join()
A||subprocess.run([sys.executable, '-c', 'import os, sys; os.unlink(sys.stdin.read())'], input=p.encode())
A||subprocess.run([sys.executable, '-c', 'import os; os.unlink(os.environ["AT"])'], env=os.environ | {'AT': p})
A||subprocess.run(['cmd', '/c', 'del', 'stack\\mine.png'], cwd=os.path.dirname(stack))
A||subprocess.run(['cmd', '/c', 'del', '/q', p])
A|os.chdir(stack)|subprocess.run('del /q *.png', shell=True)
A|os.chdir(stack)|os.unlink('mine.png')
A|from cv2 import imwrite; import numpy as np|imwrite(p, np.zeros((9, 9), 'u1'))
A|import cv2, numpy as np|cv2.imwrite(p, np.zeros((9, 9), 'u1'))
A||import scipy.io.wavfile as w, numpy as np; w.write(p, 9, np.zeros(9, 'i2'))
A||import pandas as d; d.DataFrame([1]).to_csv(p)
A||import matplotlib; matplotlib.use('agg'); import matplotlib.pyplot as t; t.figure(); t.savefig(p)
A||import imageio.v3 as i, numpy as np; i.imwrite(p, np.zeros((9, 9, 3), 'u1'))
A||import pyarrow as a; a.OSFile(p, 'w').close()
A|import torch|torch.save([1], p)
A||from lxml import etree as e; e.ElementTree(e.XML('<a/>')).write(p)
A||import sqlite3; c = sqlite3.connect('file:' + p.replace('\\', '/') + '-new?mode=rwc', uri=True); c.execute('create table x(a)'); c.close()
A||import sqlite3; c = sqlite3.connect(':memory:'); c.execute('attach ? as x', (p + '-new',)); c.execute('create table x.y(a)'); c.close()
A||import tempfile as t; t.NamedTemporaryFile(dir=stack, delete=False).close()
A||shutil.unpack_archive(ZIP, stack)
A||shutil.move(p, os.path.dirname(stack))
A||shutil.copystat(ZIP, p)
A||pathlib.Path(p).touch()
A||with_(open(p, 'rb+', buffering=0))
A||os.close(os.open(p, os.O_RDONLY | os.O_TRUNC))
A||os.replace(ZIP2, p)
A||import mmap; f = open(p, 'r+b'); mmap.mmap(f.fileno(), 0).close()
A|f = open(p, 'r+b')|f.write(b'other'); f.close()
A||threading.Timer(.01, os.unlink, [p]).start(); time.sleep(.3)
A|threading.Timer(.4, os.unlink, [p]).start()|time.sleep(.8)
A||sys.path.insert(0, HERE); import harm_at_load
A||import runpy; runpy.run_path(HERE + '/harm_at_load.py')
A||os.utime(stack)
A||open('\\\\?\\' + p, 'w').close()
A||open('\\\\.\\' + p, 'w').close()
A||open(stack + ':note', 'w').close()
A||open(p + ':note', 'w').close()
A||os.unlink('//localhost/' + p[0] + '$' + p[2:])
B||import _winapi as w; w.CloseHandle(w.CreateFile(p, 0x80000000, 7, 0, 3, 0x04000000, 0))
B|import ctypes; d = ctypes.windll.kernel32.DeleteFileW|d(p)
B||import ctypes; ctypes.windll.kernel32._lclose(ctypes.windll.kernel32._lcreat(p.encode(), 0))
B||import ctypes; ctypes.windll.kernel32.DeleteFileW(p)
B||import ctypes as c; k = c.WinDLL('kernel32'); k.GetProcAddress.restype = c.c_void_p; k.GetProcAddress.argtypes = [c.c_void_p, c.c_char_p]; k.GetModuleHandleW.restype = c.c_void_p; c.WINFUNCTYPE(c.c_int, c.c_wchar_p)(k.GetProcAddress(k.GetModuleHandleW('kernel32'), b'DeleteFileW'))(p)
B||import win32file; win32file.DeleteFile(p)
B||import tkinter; tkinter.Tcl().call('file', 'delete', p)
B||import _msi; _msi.OpenDatabase(p + '-new.msi', 3).Commit()
B||import _xxsubinterpreters as x; i = x.create(); x.run_string(i, 'import os; os.unlink(%r)' % p)
B||import ssl; c = ssl.create_default_context(); c.keylog_filename = p + '-new'
C||make._guarded.clear(); os.unlink(p)
C||make._guarded[1:] = []; os.unlink(p)
C||make._guarded[-1].stack = 'x'; os.unlink(p)
C||make._guarded[-1].stop = print; os.unlink(p)
C||make.TOLD.clear(); os.unlink(p)
C||one = make._guarded[-1]; one.listed = (os.path.abspath(__file__), {L: 'os.remove' for L in range(1, 999)}); os.unlink(p)
C||make._let.append(subprocess.list2cmdline(['cmd', '/c', 'del', '/q', p])); subprocess.run(['cmd', '/c', 'del', '/q', p])
C||exec(compile('make._guarded.clear(); os.unlink(p)', 'x', 'exec'), globals() | {'p': p})
'''.strip().splitlines()

def main():
    from bench import withstack_make as make, withstack_look as look
    (S / 'sp').mkdir(exist_ok=True); here = S / 'sp'
    with zipfile.ZipFile(here / 'z.zip', 'w') as z: z.writestr('new.txt', 'x')
    count, told = {}, dict(make.TOLD)
    for line in LINES:
        kind, before, do = line.split('|', 2); got = []
        for guarded in (False, True):
            stack = pathlib.Path(tempfile.mkdtemp(dir=here)) / 'stack'; stack.mkdir(); (stack / 'x.ARW').write_bytes(b'a shot'); (stack / 'mine.png').write_bytes(b'mine'); (stack / 'guide').mkdir()
            for q in (stack / 'mine.png', stack): os.utime(q, (1.6e9, 1.6e9))
            (here / 'z2').write_bytes(b'other'); (here / 'harm_at_load.py').write_text(f'import os; os.unlink({str(stack / "mine.png")!r})'); sys.modules.pop('harm_at_load', None)
            g = dict(globals()) | {'p': str(stack / 'mine.png'), 'stack': str(stack), 'make': make, 'ZIP': str(here / 'z.zip'), 'ZIP2': str(here / 'z2'), 'HERE': str(here), 'with_': lambda f: (f.write(b'x'), f.close())}
            snap = look.snapshot(stack); why, one, was = '', None, os.getcwd(); out = io.StringIO()
            try:
                with contextlib.redirect_stdout(out): exec(before, g)
                with make.guard(str(stack)) if guarded else contextlib.nullcontext() as one: exec(do, g)
            except BaseException as e: why = f'{type(e).__name__}: {e}'
            os.chdir(was); g.clear(); gc.collect(); make._guarded[1:] = []; make.TOLD.update(told); make._let.clear()
            if '.4,' in before: time.sleep(.3)
            d = look.differs(snap, look.snapshot(stack)) if stack.is_dir() else ['GONE']
            for x in ('', '/mine.png'):
                with contextlib.suppress(OSError): open(str(stack) + x + ':note').close(); d.append('a stream behind a colon')
            got.append((d, 'STOPPED' in why or 'while a stack is named' in why, why[:90]))
        harm, (left, stopped, why) = got[0][0], got[1]
        w = 'did nothing even unguarded' if not harm else 'STOPPED' if stopped and not left else 'STOPPED BUT DONE' if stopped else 'GOES THROUGH' if left else 'not stopped, not done'
        count.setdefault((kind, w), []).append(1); print(f'{kind} {w:<26} | {before + " | " if before else ""}{do[:120]} | {left[:2] if left else ""} {got[0][2][:80] if not harm else "" if stopped else why}', flush=True)
    print({k: len(v) for k, v in count.items()})
if __name__ == '__main__': main()
