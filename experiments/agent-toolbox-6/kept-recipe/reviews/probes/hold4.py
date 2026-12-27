"""One frozen look on two masters of different places: python -B hold4.py (after mine.py make, a2.py and run4.sh)"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import numpy as np, tifffile
G = 'G:/strehl-work/tb-review-kept-recipe/probe/'
r = lambda n: tifffile.imread(G + f'given/{n}.tif').astype(np.int32)
a, b, w = r('frozen-on-its-merge'), r('frozen-on-another-place'), np.load(G + 'a2.npy')
print('values that differ', int((a != b).sum()), 'of', a.size, '; from A2 itself, most', int(np.abs(a - w).max()))
