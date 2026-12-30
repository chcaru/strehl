"""h5.py: a fill that lays exact black over light below black, and one that lays black over light above it; is it held?"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-near3-read/scripts')
import numpy as np, bench
T = sys.modules['bench.through']
for name, was, now in (('all colours below black, filled with 0', (-.002,) * 3, (0,) * 3), ('one colour above', (-.002, .01, -.002), (0,) * 3), ('filled a hair over 0', (-.002,) * 3, (1e-6,) * 3), ('red alone below, cut', (-.002, .1, .1), (0, .1, .1))):
    print(name, '->', 'held' if T._laid_there(np.float32([[was]]), np.float32([[now]]))[0, 0] else 'NOT held')
