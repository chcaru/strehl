"""The green scarab as a plate, 366 x 330 mm, and as a page of 70 x 172 mm for a telephone, from its chosen picture "A2".

    python experiments/agent-toolbox-build/p5/plate-scarab.py a-new-file.png [a-folder-of-faces] [telephone]

The ending says what is written: .png, .svg or .pdf. The folder, if one is named, holds EB Garamond and Barlow Condensed (both
under the SIL Open Font License); without it the page takes the PC's own faces.

BENCH_STORE names a folder whose stacks.json knows `green-scarab`: its master, and under `theirs` the chosen picture with its
corner in the master. Places were read off the picture by an agent; nobody has checked the names of the parts.
"""
from pathlib import Path
import sys

sys.path.insert(0, 'scripts')
from bench import compose, stack

NAMES = {'Head': (3330, 1420), 'Compound eye': (2620, 1590), 'Pronotum': (4030, 2080), 'Scutellum': (3190, 2590),
         'Elytron': (4300, 3500), 'Suture': (3230, 5300), 'Front leg': (1920, 1790), 'Middle leg': (690, 3900),
         'Hind leg': (1330, 5600), 'Hind tarsus': (2060, 7950), 'Claws': (3480, 8830), 'Pygidium': (3310, 6530)}
DETAILS = [('Wing case', (3800, 3650), 800), ('Eye', (2640, 1640), 800), ('Hind leg', (4420, 6780), 1100)]
LABEL = ('One picture, joined from 182 steps of focus so that the whole beetle is sharp. Tone and colour were '
         'set once for all of it. Ten specks of dirt were painted over with the skin beside them: 0.14 % of the beetle.')
RECORD = 'record: the notes on how this picture was developed, version A2'
SIZE = 'No scale has been measured for this animal, so the plate does not say how large it is.'
SIDE = (300, 52)                                    # where the details stand, and how wide they are


def square(k, at, size, larger=1):
    """Where a detail lies on the beetle: its square and its number, each with an edge of black so that they show on gold."""
    def draw(g):
        (x, y), r = at, size / 2
        four = [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)]
        g.line(four, .45, 'black', closed=True, strength=.7)
        g.line(four, .15, 'ink', closed=True)
        w, h = 110 * larger, 150 * larger
        g.area([(x + r, y - r), (x + r + w, y - r), (x + r + w, y - r + h), (x + r, y - r + h)], 'black', .7)
        g.words(str(k), (x + r + .23 * w, y - r + .83 * h), size=8, face='narrow bold')
    return draw


def plate(S, name='plate', faces=None):
    with compose(S, name, page=(366, 330), faces=faces) as c:
        c.pane('beetle', 'theirs', box=(44, 16, 212.4, 290))
        for name, at in NAMES.items():
            c.pane(name, name, on='beetle', at=at, source='seen', size=12)
        x, w = SIDE
        for k, (name, at, size) in enumerate(DETAILS, 1):
            top = 24 + (k - 1) * 66
            c.pane(f'detail {k}', 'theirs', at=at, size=size, box=(x, top, w, w))
            c.pane(f'square {k}', square(k, at, size), on='beetle')
            times = (w / size) / (212.4 / 6698)
            c.pane(f'head {k}', f'{k}  {name.upper()}', box=(x, top - 5), size=9, face='narrow bold', source='seen')
            c.pane(f'times {k}', f'{times:.1f} times the figure', box=(x + 24, top - 5), size=9, face='narrow', colour='dim')
        c.pane('title', 'Green scarab', box=(14, 16), size=27, face='italic')
        c.pane('species', 'Species, place, collector', box=(15, 30), size=9, face='narrow', source='open')
        c.pane('made', LABEL, box=(x, 226, w), size=9, face='narrow', source=RECORD)
        c.pane('no scale', SIZE, box=(x, 257, w), size=7, face='narrow', colour='dim')
        c.sources(box=(x, 265, w))
    return c


def telephone(S, name='the green scarab, small', faces=None):
    """The same animal where 70 mm are 400 pixels: seven names, each beside its part, and two details."""
    beside = {'Head': ((3500, 1330), (45, 13.5)), 'Eye': ((2620, 1590), (3, 21)), 'Shield': ((4030, 2080), (54.5, 25.5)),
              'Wing case': ((4700, 5000), (53.5, 71)), 'Middle leg': ((6010, 4400), (54, 57)), 'Hind leg': ((1370, 6100), (1.5, 79)),
              'Claws': ((3480, 8850), (47.5, 98))}
    with compose(S, name, page=(70, 172), faces=faces, dpi=450) as c:
        c.pane('beetle', 'theirs', box=(3, 10.5, 64, 87.4))
        c.pane('title', 'Green scarab', box=(3, 3), size=17, face='italic')
        c.pane('species', 'Species, place: not known yet', box=(39.5, 4.6), size=7, face='narrow', source='open')
        for word, (at, box) in beside.items():
            c.pane(word, word, on='beetle', at=at, box=box, source='seen', size=9.5)
        for k, (word, at, size) in enumerate(DETAILS[:2], 1):
            x = 3 + (k - 1) * 33
            c.pane(f'square {k}', square(k, at, size, 2.2), on='beetle')
            c.pane(f'head {k}', f'{k}  {word}', box=(x, 107), size=9, face='narrow bold', source='seen')
            c.pane(f'detail {k}', 'theirs', at=at, size=size, box=(x, 111.5, 31, 31))
        c.pane('made', LABEL, box=(3, 145, 64), size=7.5, face='narrow', source=RECORD)
        c.pane('no scale', SIZE, box=(3, 158, 64), size=6, face='narrow', colour='dim')
        c.sources(box=(3, 161.5, 64), size=6)
    return c


def garamond(folder):
    f = Path(folder)
    return {'serif': (f / 'ebgaramond-EBGaramond_wght.ttf', {'wght': 400}),
            'italic': (f / 'ebgaramond-EBGaramond-Italic_wght.ttf', {'wght': 400}),
            'narrow': f / 'barlowcondensed-BarlowCondensed-Regular.ttf',
            'narrow bold': f / 'barlowcondensed-BarlowCondensed-Medium.ttf'}


if __name__ == '__main__':
    S = stack('green-scarab', author='plate agent')
    if 'telephone' in sys.argv:
        c = telephone(S, faces=garamond(sys.argv[2]) if len(sys.argv) > 3 else None)
    else:
        c = plate(S, 'the green scarab', garamond(sys.argv[2])) if len(sys.argv) > 2 else plate(S)
    c.write(sys.argv[1])
