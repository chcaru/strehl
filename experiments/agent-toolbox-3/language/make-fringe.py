"""The green fringe round the antennae: its cause and its mending, and whether the ground is black.
    python make-fringe.py"""
from common import *
import looks

def loose(w):
    """The first try: `seen` drawn to edges, with nothing said about light along the outline."""
    if w.down: return w.far(0, looks.seen)
    k, c = looks.edges(w, 0.006, 0.5, looks.seen, None)
    return ramp(k * stops(w.light) + c, 0.45, 0.9)
tight = looks.subject
def with_mask(m, look):
    def f(w):
        looks.subject = m
        try: return look(w)
        finally: looks.subject = tight
    return f

s = Session(EXE); open_subject(s, 'jewel')
s.run(looks.opened, 'jewel', zoom=3)         # the numbers it measures are written down once, for both arms
rows = []
for x, y in [(8130, 2000), (8130, 4050), (2600, 480)]:
    r = [x, y, x + 400, y + 400]
    a, b = [s.run(with_mask(m, looks.shown(looks.opened)), 'jewel', rect=r) for m in (loose, tight)]
    ma, mb = [np.repeat(s.run(m, 'jewel', rect=r), 3, 2) for m in (loose, tight)]
    rows.append(row(*[np.rot90(v) for v in (a, ma, b, mb)]))
save(row(*rows, axis=0), 'pictures/jewel-fringe.png')
v = tiles(s, looks.shown(looks.opened), 'jewel', [8200, 2700, 9500, 3500])
print('ground between the antennae, 1300 x 800 places at full size: greatest value', v.max(), 'places not exactly 0:', int((v.max(2) > 0).sum()))
v = s.run(looks.shown(looks.opened), 'jewel', zoom=1)
print('whole picture at half size: exactly black', f'{(v.max(2) == 0).mean():.1%}', 'of places')
r = [2600, 480, 3000, 880]
a, b = [s.run(l, 'jewel', rect=r) for l in (lambda w: w.light, looks.opened)]
ok = (b.max(2) > 1e-3) & (a.min(2) > 0)
print('violet margin: colour (red to green, blue to green) captured', np.round(np.median(a[ok][:, [0, 2]] / a[ok][:, 1:2], 0), 3), 'opened', np.round(np.median(b[ok][:, [0, 2]] / b[ok][:, 1:2], 0), 3))
s.close()
