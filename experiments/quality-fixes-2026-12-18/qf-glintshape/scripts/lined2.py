"""Line D2 on this lane's noise (noise.py), by line6.py's own words. python lined2.py <window> <form>"""
import os, sys; W, n = sys.argv[1:]; os.environ['WIN'] = W
import numpy as np, importlib.util, replay as r, shutil; np.save(r.G / f'out/m-{n}.npy', np.load(r.G / f'm-{n}.npy'))
s = open(importlib.util.find_spec('line6').origin, encoding='utf-8').read().replace("MASK={'Q1':'m-Q1','loud':'m-Q1','Q3':'m-Q3'}", "MASK={'loud':'m-%s','%s':'m-%s'}" % (n, n, n)); sys.argv = ['line6', n, 'loud']; exec(compile(s, 'line6', 'exec'), {'__name__': '__main__'})
