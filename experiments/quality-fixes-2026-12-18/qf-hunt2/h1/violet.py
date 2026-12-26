"""The violet rims of a chosen picture as places, from sides.py's px.   python -B violet.py <subject>"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'scripts'))
import mat
from false import *

if __name__ == '__main__':
    mat.guard(1.6)
    s = sys.argv[1]
    A = np.load(OUT / f'sides-{s}-final.npy')
    q = A[(A[:, 3] == 4) & (np.hypot(A[:, 4], A[:, 5]) >= .7)]
    d = np.degrees(np.arctan2(q[:, 5], q[:, 4]))
    for name, w in (('right', abs(d) < 60), ('left', abs(d) > 120)):
        on, sc = np.zeros((9504, 6336), np.uint8), np.zeros((9504, 6336), 'f4')
        i, j = q[w, 1].astype(int), q[w, 0].astype(int)
        on[i, j], sc[i, j] = 1, q[w, 2]
        p = places(on, sc, least=3)
        print(s, 'violet px with their light to the', name, len(i), 'places of 3 px or more', len(p), flush=True)
        if name == 'right':
            np.save(OUT / f'whole-{s}-violet.npy', np.array(p))
            for z in p[:20]:
                print('%.0f  %d,%d  %d px, narrow %d' % z)
        del on, sc
