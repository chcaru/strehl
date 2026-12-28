"""Points 1 and 4: the one call at the glint with another radius or another middle; the drawing kept and alike at the glint, as line 1 counts it."""
from base import *
X, Y = 4137, 4517; w = window(KEPT / SCARAB[0], at=(X, Y), size=400); today = np.load(OUT / 'glint.npz')['today']; drawing(w, today, cell=20)
with card('radius'):
    for x, y, r in ((X, Y, 24), (X, Y, 28), (X, Y, 32), (X, Y, 36), (X, Y, 40), (X, Y, 48), (X, Y, 60), (X, Y, 90), (X + 10, Y, 40), (X - 10, Y, 40), (X, Y + 10, 40), (X, Y - 10, 40)):
        a = fold(w, inside=(x, y, r), into=today, filled_by=w.build); q = drawing(w, a, cell=20).at(X, Y, size=60, plane=140); n = a.near[0]
        print(f'{x - X:+d} {y - Y:+d} r={r}: planes {n.planes[0]} to {n.planes[-1]}, sure {n.sure}; kept {q["kept"]}, alike {q["alike"]}', flush=True)
