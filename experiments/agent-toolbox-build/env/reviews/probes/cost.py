import subprocess, sys, statistics as s, pathlib
root = pathlib.Path(sys.argv[1])
one = "import sys,time; sys.path.insert(0,'scripts/bench'); import importlib.util,os,re,shutil; t=time.perf_counter(); import pins; a=time.perf_counter(); pins.ready(); b=time.perf_counter(); print((a-t)*1e3,(b-a)*1e3)"
whole = "import sys,time; sys.path.insert(0,'scripts'); t=time.perf_counter(); import bench; print((time.perf_counter()-t)*1e3)"
r = [[*map(float, subprocess.run([sys.executable,'-c',c],cwd=root,capture_output=True,text=True,check=True).stdout.split())] for c in [one,whole]*10]
for n, v in (('load', [x[0] for x in r[::2]]), ('ready', [x[1] for x in r[::2]]), ('import bench', [x[0] for x in r[1::2]])): print(n, 'median %.2f ms, %.2f to %.2f' % (s.median(v), min(v), max(v)))
