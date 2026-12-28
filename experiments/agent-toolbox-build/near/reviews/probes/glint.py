"""Point 1 and 4. The torn glint again: the call, the plain circle, a softer edge; where the step is; memory of the call. -> out/glint.npz, sheets"""
from base import *
import psutil, threading, time
X, Y, PLANE = 4137, 4517, 140
w = window(KEPT / SCARAB[0], at=(X, Y), size=400)
shot = np.array(w.planes[w.numbers.index(PLANE)])
me = psutil.Process()
class Peak:
    """The most private memory of this program and of what it started, every 20 ms."""
    def __enter__(s):
        s.own = s.child = 0; s.go = True
        def look():
            while s.go:
                s.own = max(s.own, me.memory_info().private); c = 0
                for q in me.children(recursive=True):
                    with contextlib.suppress(psutil.Error): c += q.memory_info().private
                s.child = max(s.child, c); time.sleep(.02)
        s.t = threading.Thread(target=look, daemon=True); s.t.start(); s.at = me.memory_info().private; return s
    def __exit__(s, *_): s.go = False; s.t.join()
    def __str__(s): return f'own {s.own/1e9:.2f} GB (began at {s.at/1e9:.2f}), what it started {s.child/1e9:.2f} GB'
with card('the torn glint'):
    with Peak() as p: today = fold(w, filled_by=w.build)
    print('whole fold:', p, flush=True)
    with Peak() as p: a = fold(w, inside=(X, Y, 40), filled_by=w.build)
    print('inside, r=40:', p, flush=True)
    a32 = fold(w, inside=(X, Y, 32), into=today, filled_by=w.build)
    sharp = fold(w, planes=a.near[0].planes, filled_by=w.build)
    with Peak() as p: big = fold(w, inside=[(X - 100, Y - 100, 90), (X + 90, Y + 90, 90), (X, Y, 40)], into=today, filled_by=w.build)
    print('three places, two of 90:', p, [n.planes for n in big.near], flush=True)
print(a, a.near, a32.near, 'warned', a.warnings, 'rule', a.rule)
np.savez(OUT / 'glint.npz', today=today.light, call=a.light, laid=a.laid, call32=a32.light, laid32=a32.laid, sharp=sharp.light, shot=shot, corner=w.where(0, 0))
