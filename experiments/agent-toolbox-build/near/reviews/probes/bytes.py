"""Point 5: the chosen master (written by a -dirty program that is gone) against the light that clean main gives from a window filled by a clean program."""
from base import *
import hashlib
f = os.environ['NEAR_MASTER']; h = hashlib.sha256()
with open(f, 'rb') as g:
    while b := g.read(1 << 24): h.update(b)
print('master sha256', h.hexdigest()[:16]); S0 = stack(f); m = np.rot90(sys.modules['bench.photograph'].opened(S0.master), S0.turn)
W = window(KEPT / SCARAB[2]).wide; print('filled by', W.about.get('version', W.build[:12]), W.shape)
w = wide(SCARAB[2], 256); x0, y0 = w.where(0, 0)
for name, l in (('w.whole, the clean fill', w.whole), ('folded again by main', None)):
    if l is None:
        with card('bytes'): l = fold(w, filled_by=w.build)
    a = finish(w, light=l, filled_by=w.build); own = np.asarray(m[y0:y0 + w.shape[0], x0:x0 + w.shape[1]]); d = a.light != own
    e = np.zeros(w.shape, bool); e[640:-640, 640:-640] = True
    print(f'{name}: values that differ from the master {int(d.sum())} of {d.size}; 896 px from the cut {int(d[e].sum())} of {int(e.sum()) * 3}; most {float(np.abs(a.light - own).max()):.2e}', flush=True)
