"""ground.py: Strehl's own Develop on A2's master, ground black and ground as shot, cut to the place where the ground eats the body's
edge (4060,6090) and to one far from it (2085,1138, haze on the ground). Writes G:/.../look/ground-*.png"""
import os, sys
sys.path.insert(0, 'scripts')
from bench import *
from bench import render
S = stack('G:/strehl-work/qf-c27/masters/green-scarab/ring-floor-hits/master.tiff')
for n, s in (('black', {'exposure': 0.5, 'ground': 'black'}), ('as-shot', {'exposure': 0.5, 'ground': 'as shot'})):
    for q, f in (('edge', (3800, 5850, 600, 500)), ('far', (1885, 938, 400, 400))):
        o = 'G:/strehl-work/qf-scarabfaults/look/ground-%s-%s.png' % (n, q)
        if os.path.exists(o): continue
        with render.held('scarabfaults develop ' + n, need=10): print(develop(S, s, out=o, frame=f).said if n else '', o, flush=True)
