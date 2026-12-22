"""Review of qf-closeupp0: a second failing input. The survey's own placements, and from plane K on the subject has been
knocked: turned by R mrad and moved by (X, Y) plane px, once, between two planes.
python -I knock.py <base csv> <out json> K R X Y [out frames csv]"""
import json, sys
import numpy as np
t = np.genfromtxt(sys.argv[1], delimiter=',', names=True)
K, R, X, Y = int(sys.argv[3]), *map(float, sys.argv[4:7])
a, b = 1 + t['g'] + 1j * t['rot'], t['tx'] + 1j * t['ty']
q = np.exp(1j * R * 1e-3)
w = np.arange(len(a)) >= K
a2 = np.where(w, a * q, a); b2 = np.where(w, b + X + 1j * Y, b)
json.dump(dict(reference=len(a) // 2, g=(a2.real - 1).tolist(), rot=a2.imag.tolist(), tx=b2.real.tolist(), ty=b2.imag.tolist()), open(sys.argv[2], 'w'))
if len(sys.argv) > 7:
    np.savetxt(sys.argv[7], np.c_[t['focus'], a2.real - 1, a2.imag, b2.real, b2.imag], delimiter=',', header='focus,g,rot,tx,ty', comments='', fmt=['%.0f', '%.9e', '%.9e', '%.5f', '%.5f'])
