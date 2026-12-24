"""The verbs no picture here uses hard: move, solve, and the honesty word.     python probe-verbs.py"""
from common import *
import looks
s = Session(EXE); open_subject(s, 'jewel')
R = [4200, 1700, 4600, 2100]
a = s.run(lambda w: w.light, 'jewel', rect=[4207, 1697, 4607, 2097])
b = s.run(lambda w: at(w.light, 7.0, -3.0, reach=8), 'jewel', rect=R)
print('move by 7, -3 places against reading there: greatest gap', np.abs(a - b).max(), 'word', s.last['word'])
b = s.run(lambda w: at(at(w.light, 0.5, 0.0, reach=1), -0.5, 0.0, reach=1), 'jewel', rect=R); a = s.run(lambda w: w.light, 'jewel', rect=R)
fine = lambda v: np.abs(np.diff(v[..., 1], axis=1)).mean()
print(f'read twice, half a place there and back: fine contrast kept {fine(b) / fine(a):.3f}; read once (the two moves added first): 1.000')
def hole(w):
    d = sqrt((w.x - 4400.0) * (w.x - 4400.0) + (w.y - 1900.0) * (w.y - 1900.0))
    m = ramp(d, 59.5, 60.5)
    l = stops(w.light)
    return [fill(l, m, 8), l, m]
v = s.run(hole, 'jewel', rect=R)
out = v[..., 2] > 0.99
print('solve: a disc 120 places wide filled; outside it the greatest change', f'{np.abs(v[..., 0] - v[..., 1])[out].max():.4f}', 'stops; inside, values between', v[..., 0][~out].min().round(2), 'and', v[..., 0][~out].max().round(2), 'round it', np.percentile(v[..., 1][out], [1, 99]).round(2))
words = {'light': lambda w: w.light, 'light softened': lambda w: mean(w.light, over=near(0.001)), 'one stop more': lambda w: w.light * 2.0,
         'opened': looks.opened, 'moved': lambda w: at(w.light, 1.5, 0.0, reach=2), 'a floor added': lambda w: w.light + 0.01,
         'a drawn glow added': lambda w: w.light + drawn(ramp(w.x, 4200.0, 4600.0) * 0.1), 'share of a mask': looks.subject}
for k, f in words.items(): s.run(f, 'jewel', rect=[4200, 1700, 4210, 1710]); print(f'  {k:20} {s.last["word"]}')
s.close()
