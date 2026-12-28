"""python loaded.py LOG: the whole set beside four Python loops, both on the same four cores of this PC. The loops are below normal, as the engine is: at normal they left it no processor at all. The loops end with this program: one job of Windows holds them."""
import subprocess, sys, time, re, pathlib
W = 'C:/strehl-scratch/impl/wt/tb-review-wholejobs3/scripts'
sys.path.insert(0, W + '/bench'); import pace, psutil
psutil.Process().cpu_affinity([24, 25, 26, 27])
code = "import subprocess, sys\nloop = 'while 1: sum(range(100000))'\nks = [subprocess.Popen([sys.executable, '-c', loop], creationflags=0x4000) for _ in range(4)]\nprint(*[k.pid for k in ks], flush=True)\nks[0].wait()"
with pace.Started([sys.executable, '-c', code]) as load, open(sys.argv[1], 'w') as f, pace.Started([sys.executable, '-B', W + '/test-bench-whole.py'], stdout=f, stderr=subprocess.STDOUT) as p:
    t = time.time(); p.wait(); c = psutil.Process(load.pid).children(); used = [sum(k.cpu_times()[:2]) for k in c]
    print('load: seconds of processor of each loop', [round(u) for u in used], 'of', round(time.time() - t)); 
