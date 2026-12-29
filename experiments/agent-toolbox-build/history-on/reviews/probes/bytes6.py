"""Round five, (c): the programs of b2729493e and of 460cbf1a9, each merged with main: which bytes differ, and what are they?"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import numpy as np, struct
B = 'G:/strehl-work/tb-review-history-on/bin5/'
for n in ('strehl', 'strehl-history', 'strehl-ui'):
    a, b = (open(f'{B}{k}/{n}.exe', 'rb').read() for k in ('head', '460cbf1a9')); x, y = np.frombuffer(a, 'u1'), np.frombuffer(b, 'u1'); print(n, len(a), len(b), end=' '); 
    if len(a) != len(b): print('LENGTHS'); continue
    i = np.flatnonzero(x != y); g = np.split(i, np.flatnonzero(np.diff(i) > 16) + 1) if len(i) else []; print(len(i), 'bytes differ in', len(g), 'places')
    pe = struct.unpack_from('<I', a, 60)[0]
    for q in g[:12]:
        s, t = max(q[0] - 12, 0), q[-1] + 12; print('   at', q[0], '(the head of the file)' if q[0] < pe + 400 else '', a[s:t][:60], '|', b[s:t][:60])
