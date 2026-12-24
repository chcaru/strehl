"""The same look, not one letter changed, on four other animals. Left Develop today, right `opened`.
Then the zoom question: how far the look at a small size is from the full-size look shrunk.
    python make-others.py"""
from common import *
import looks

s = Session(EXE)
small = lambda a, w=1000: np.asarray(Image.fromarray(code8(a)).resize((w, round(a.shape[0] * w / a.shape[1])), Image.LANCZOS))
rows = []
for n in ('weevil', 'gold', 'scarab', 'dragonfly'):
    open_subject(s, n)
    v = [s.run(a, n, zoom=2) for a in (looks.today, looks.shown(looks.opened))]
    rows.append(row(*[small(x) for x in v]))
    print(n, s.last['word'], 'holes', [h for h in s.holes if h[0] == n], {k[2]: round(p, 2) for k, p in s.pins.items() if k[0] == n})
    save(small(v[1], 2000), f'{SCRATCH}/{n}.jpg', quality=93)
    s.ask(cmd='drop', name=n)
save(row(*rows, axis=0), 'pictures/others.jpg', quality=92)
s.close()
