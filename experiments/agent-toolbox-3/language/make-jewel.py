"""The jewel beetle: as Develop shows it, with Develop pushed as far as its sliders usefully go, and
through the look `opened`. One display transform (today's own finish) for all three.
    python make-jewel.py"""
from common import *
import looks

PUSHED = dict(exposure=3, highlights=-100, whites=-100)
CROPS = [(4200, 1700), (2300, 3000), (1200, 2300), (3300, 700)]
s = Session(EXE); open_subject(s, 'jewel')
arms = [looks.today, lambda w: looks.today(w, **PUSHED), looks.shown(looks.opened)]
v = [np.rot90(s.run(a, 'jewel', zoom=2)) for a in arms]
print(s.last['word'], s.last, s.pins)
small = lambda a, h=1500: np.asarray(Image.fromarray(code8(a)).resize((round(a.shape[1] * h / a.shape[0]), h), Image.LANCZOS))
save(row(*[small(a) for a in v]), 'pictures/jewel-whole.jpg', quality=93)
save(small(v[2], 2376), 'pictures/jewel-opened.jpg', quality=95)
rows = []
for x, y in CROPS:
    r = [x, y, x + 400, y + 400]
    rows.append(row(*[np.rot90(s.run(a, 'jewel', rect=r)) for a in arms]))
    print('crop', r, 'whole question', round(s.last['whole_ms'], 1), 'ms, places', s.last['places'])
save(row(*rows, axis=0), 'pictures/jewel-crops.png')
s.close()
