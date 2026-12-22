"""qf-closeupp0: cut a placement table to an arm's planes and re-gauge it to the arm's middle plane.
python -I basetrack.py <frames.csv> <arm dir> <out csv>"""
import json
import pathlib
import sys

import numpy as np

t = np.genfromtxt(sys.argv[1], delimiter=',', names=True)
f = json.loads((pathlib.Path(sys.argv[2]) / 'manifest.json').read_text())['focus_positions']
ix = [list(t['focus']).index(x) for x in f]
A, B = 1 + t['g'][ix] + 1j * t['rot'][ix], t['tx'][ix] + 1j * t['ty'][ix]
r = len(f) // 2
A, B = A / A[r], B - A / A[r] * B[r]
with open(sys.argv[3], 'w', newline='\n') as fh:
    fh.write('frame,focus,g,rot,tx,ty\n')
    for k in range(len(f)):
        fh.write('%d,%.0f,%.9e,%.9e,%.6f,%.6f\n' % (k, f[k], A[k].real - 1, A[k].imag, B[k].real, B[k].imag))
print(len(f), 'planes', f[0], f[-1], 'reference', f[r], 'whole scale', abs(A[-1] / A[0]) - 1)
