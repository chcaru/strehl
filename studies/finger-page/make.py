"""A page that is answered with a finger, and what is done with the answer. The page holds two captures of one animal and nothing else:
no address is asked for, nothing is sent. The answer is a few lines of text; with `--answer file` they repaint the large picture."""
import base64
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402

G = kit.given(__file__, answer='', long=2000)
said = pathlib.Path(G.answer).read_text('utf-8') if G.answer else ''
P = kit.picture(G.master, G.turn, px=4800 if said else 2600)
A = kit.animal(P)
matte, mirror, told = kit.second(P, A, G.master, G.crossed, G.turn)
y0, y1, x0, x1 = kit.box(A)
inside = A[y0:y1, x0:x1] > .9
A = A[y0:y1, x0:x1, None]
plain = P.light[y0:y1, x0:x1] * A
matte = matte[y0:y1, x0:x1] * A
del mirror
plain, matte = (kit.toned(v, kit.exposure(v[inside], 96.5, 1.6)) for v in (plain, matte))
h, w = inside.shape
frame = [round(v * P.step) for v in (w, h, x0, y0)]                            # the frame, in pixels of the upright picture


def share(text):
    """The answer as a picture 460 wide: 0 as captured, 1 matte. The same dabs that the page draws."""
    k, m = 460 / frame[0], np.zeros((round(460 * frame[1] / frame[0]), 460), np.float32)
    lines = text.strip().splitlines()
    if not lines or not lines[0].startswith('finger-page 1'):
        kit.lacks('it needs the text that this page gives as its answer: the file does not begin with "finger-page 1"')
    number = r'-?\d+(?:\.\d+)?'
    for line in lines[1:]:
        if re.fullmatch(rf'whole {number}', line):
            m[:] = np.clip(float(line.split()[1]), 0, 1)
            continue
        if not re.fullmatch(rf'{number} {number}:( {number},{number})+', line):
            kit.lacks('it needs an answer that this page wrote: one of its lines is something else')
        head, points = line.split(':')
        g, r = map(float, head.split())
        r *= k
        if not 1 <= r <= 460:
            kit.lacks('it needs an answer that this page wrote: a brush in it is no brush of the page')
        for q in points.split():
            x, y = ((float(a) - b) * k for a, b in zip(q.split(','), frame[2:]))
            i, j = np.mgrid[max(int(y - r), 0):max(min(int(y + r) + 2, m.shape[0]), 0), max(int(x - r), 0):max(min(int(x + r) + 2, 460), 0)]
            t = np.hypot(j + .5 - x, i + .5 - y) / r
            a = np.interp(t, [0, .5, 1], [.5, .35, 0])
            m[i, j] = m[i, j] * (1 - a) + g * a
    return m


if said:
    m = cv2.resize(share(said), (w, h), interpolation=cv2.INTER_LINEAR)[..., None]
    files = [kit.save(G, 'answered.jpg', kit.u8(kit.decode(kit.encode(plain) * (1 - m) + kit.encode(matte) * m)))]
    kit.done(G, 'two captures mixed as a finger said', *files, matte_share=float(m.mean()), **told)
else:
    def packed(v):
        ok, data = cv2.imencode('.jpg', kit.fit(kit.u8(v), h=G.long)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])
        return base64.b64encode(data).decode()

    page = (pathlib.Path(__file__).parent / 'page.html').read_text('utf-8')
    for name, v in zip(('FW', 'FH', 'FX', 'FY', 'H', 'C'), [*map(str, frame), packed(plain), packed(matte)]):
        page = page.replace('@@' + name + (';' if name == 'FY' else "'" if name in 'HC' else ','), v + (';' if name == 'FY' else "'" if name in 'HC' else ','))
    kit.new(G, 'finger-page.html').write_text(page, 'utf-8', newline='\n')
    pair = kit.save(G, 'both-lights.jpg', kit.strip([kit.fit(kit.u8(v), h=1400) for v in (plain, matte)], 24))
    kit.done(G, 'two captures of one animal; the page mixes them', 'finger-page.html', pair, frame=frame, **told)
