"""A row that gets no processor must make the call speak. Here nothing is mocked but the minute: my own child is kept off the processor, by being stopped, and once more by a child of mine at normal
priority that has the one core which both may use. python -B starved.py"""
import os
import pathlib
import subprocess
import sys
import threading
import time
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(2.5)
sys.path.insert(0, os.environ.get('PROBE_BENCH', str(pathlib.Path(__file__).resolve().parents[5] / 'scripts')))
import psutil                                                                   # noqa: E402
from bench import pace                                                          # noqa: E402
said = []
pace._say = lambda line: said.append((round(time.monotonic() - began, 1), line))
pace.STILL_S = 4.
BUSY = [sys.executable, '-c', 'import time\nt = time.time()\nwhile time.time() - t < 14: pass']


def tell(what):
    print(f'== {what}: spoke {len(said)} times', *(f'\n   after {t} s: {line[:330]}' for t, line in said), flush=True)
    said.clear()


began = time.monotonic()
with pace.Started(BUSY, what='a row that is stopped', creationflags=pace.BELOW_NORMAL) as p:
    q = psutil.Process(p.pid)
    time.sleep(1)
    q.suspend()
    threading.Timer(10, q.resume).start()
    p.wait()
tell('a row of mine, stopped for 10 s')
core, began = [psutil.cpu_count() - 1], time.monotonic()
with pace.Started(BUSY, what='a row beside a busy program', creationflags=pace.BELOW_NORMAL) as p:
    psutil.Process(p.pid).cpu_affinity(core)
    hog = subprocess.Popen([sys.executable, '-c', 'import time\nt = time.time()\nwhile time.time() - t < 12: pass'])
    psutil.Process(hog.pid).cpu_affinity(core)
    p.wait()
    hog.wait()
tell('a row of mine that shares one core with a program of normal priority')
began = time.monotonic()
with pace.Started([sys.executable, '-c', 'import subprocess, sys\nsubprocess.run([sys.executable, "-c", "import time; t = time.time()\\nwhile time.time() - t < 9: pass"])'], what='a parent that waits for a child that works') as p:
    p.wait()
tell('a parent that waits while its child works')
