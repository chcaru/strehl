"""Two plates for a print whose shine is real: the matte light in ink, the mirror light in clear varnish."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402

G = kit.given(__file__)
P = kit.picture(G.master, G.turn, px=4800)
A = kit.animal(P, G.outline)
matte, mirror, told = kit.second(P, A, G.master, G.crossed, G.turn)
y0, y1, x0, x1 = kit.box(A)
A = A[y0:y1, x0:x1]
matte, mirror = (v[y0:y1, x0:x1] * A[..., None] for v in (matte, mirror))
ink = kit.toned(matte, kit.exposure(matte[A > .9], 96, 1.6))
gloss = kit.toned(mirror, kit.exposure(mirror[A > .9], 97, 1.6)).max(-1)
files = [kit.save(G, 'plate-ink.jpg', kit.u8(ink)), kit.save(G, 'plate-varnish.png', kit.u8(gloss))]
w = 1180
row = kit.strip([kit.fit(kit.u8(v), w=w) for v in (ink, np.dstack([gloss] * 3))], 40)
h = row.shape[0]
page = np.zeros((h + 130, row.shape[1], 3), np.uint8)
page[:h] = row
text = [(20, h + 50, 'plate one, in ink: the body, its shine held back', 34, kit.INK, 'ls'),
        (w + 60, h + 50, 'plate two, in clear varnish: the shine alone', 34, kit.INK, 'ls'),
        (20, h + 96, 'captured under crossed light', 26, kit.DIM, 'ls'),
        (w + 60, h + 96, 'plain light less crossed light: computed. white is most varnish', 26, kit.DIM, 'ls')]
files.append(kit.save(G, 'two-plates.jpg', kit.words(page, text)))
kit.done(G, 'plate one captured and toned, plate two computed from two captures; no print was made', *files,
         varnish_covers_percent_of_the_animal=float(100 * (gloss[A > .5] > .25).mean()), **told)
