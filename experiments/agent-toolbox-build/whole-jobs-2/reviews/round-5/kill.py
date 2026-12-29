"""kill.py KIND: the bench is ended the hard way at many moments of a fill, and what still runs is counted ten seconds later. KIND: made, or real with BENCH_PROGRAM.
All that is started lies in one job of this probe's own, so nothing is left when it ends. It counts by the store's folder in the words of a program, and ends nothing by that."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import os, pathlib, shutil, subprocess, tempfile, time, psutil
W = pathlib.Path(os.environ.get('TREE', 'C:/strehl-scratch/impl/wt/tb-review-wholejobs4'))
sys.path.insert(0, str(W / 'scripts/bench'))
FLAG = pathlib.Path('C:/strehl-scratch/impl/locks/quiet.flag')
CHILD = r'''
import sys, os, threading, time, pathlib
sys.path.insert(0, sys.argv[1] + "/scripts")
import bench, ctypes
from bench import pace
how, ms, store = sys.argv[2], float(sys.argv[3]), pathlib.Path(sys.argv[4])
m = bench.made_stack()
def end(): ctypes.WinDLL("kernel32").TerminateProcess(ctypes.c_void_p(-1), 9)
def later():
    t = time.perf_counter()
    while time.perf_counter() - t < ms / 1e3: pass
    end()
if how == "birth":                          # counted from the call that makes the engine
    ctypes.WinDLL("kernel32").TerminateProcess.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    def hears(event, given):
        if event == "_winapi.CreateProcess" and "stack" in str(given): threading.Thread(target=later, daemon=True).start()
    sys.addaudithook(hears)
elif how == "after":                        # in the very next line after it
    real = pace._make
    def made(*a):
        out = real(*a); end(); return out
    pace._make = made
print("begins", flush=True)
w = bench.window(m.stack, at=m.places["pit"], size=200, store=store, turn=0)
print("ended by itself", flush=True)
'''
def main():
    kind = sys.argv[1]; bad = 0; rows = []
    moments = [('birth', x) for x in (0, 0, .2, .5, 1, 2, 3, 5, 8, 12, 20, 40)] + [('after', 0)] * 5 + [('outside', x) for x in (.05, .1, .2, .4, .8, 1.2, 1.6, 2, 2.5, 3, 4, 5, 6.5, 8)]
    for how, x in moments:
        while FLAG.exists(): time.sleep(20)
        store = pathlib.Path(tempfile.mkdtemp(prefix='kill-'))
        p = subprocess.Popen([sys.executable, '-B', '-c', CHILD, str(W), how, str(x), str(store)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=os.environ | {'BENCH_STORE': str(store)})
        said = p.stdout.readline()
        if how == 'outside': time.sleep(x); p.kill()
        try: said += p.communicate(timeout=120)[0]
        except subprocess.TimeoutExpired: p.kill(); said += '(had no end)'
        time.sleep(10)
        alive = []
        for q in psutil.process_iter(['pid', 'name', 'cmdline']):
            if q.pid != os.getpid() and any(str(store) in w for w in q.info['cmdline'] or ()): alive.append((q.pid, q.info['name'], q.status()))
        bad += bool(alive)
        print(how, x, '| exit', p.returncode, '| alive after ten seconds:', alive, '|', sorted(f.name[:9] for f in store.iterdir()), '|', said.strip().splitlines()[-1][:90], flush=True)
    print(bad, 'of', len(moments), 'left something alive')
if os.environ.get('IN_JOB'): main()
else:
    sys.path.insert(0, str(W / 'scripts')); from bench import pace
    with pace.Started([sys.executable, '-B', *sys.argv], env=os.environ | {'IN_JOB': '1'}) as p: sys.exit(p.wait())
