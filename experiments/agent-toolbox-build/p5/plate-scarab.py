"""The green scarab as a plate, 366 x 330 mm, from its chosen picture "A2".

    python experiments/agent-toolbox-build/p5/plate-scarab.py a-new-file.png [a-folder-of-faces]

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
         'Elytron': (4300, 3500), 'Suture': (3230, 5300), 'Fore tibia': (1920, 1790), 'Mid tarsus': (690, 3900),
         'Hind tibia': (1330, 5600), 'Apical spur': (2010, 6540), 'Hind tarsus': (2060, 7950), 'Claws': (3480, 8830),
         'Pygidium': (3310, 6530)}
DETAILS = [('Pits', (3800, 3650), 800), ('Eye', (2640, 1640), 800), ('Spur', (4420, 6780), 1100)]
SIDE = (300, 52)                                    # where the details stand, and how wide they are


def square(k, at, size):
    """Where a detail lies on the beetle: its square and its number, each with an edge of black so that they show on gold."""
    def draw(g):
        (x, y), r = at, size / 2
        four = [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)]
        g.line(four, .45, 'black', closed=True, strength=.7)
        g.line(four, .15, 'ink', closed=True)
        g.area([(x + r, y - r), (x + r + 110, y - r), (x + r + 110, y - r + 150), (x + r, y - r + 150)], 'black', .7)
        g.words(str(k), (x + r + 25, y - r + 125), size=8, face='narrow bold')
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
            c.pane(f'head {k}', f'{k}  {name.upper()}', box=(x, top - 5), size=9, face='narrow bold')
            c.pane(f'times {k}', f'{times:.1f} times the figure', box=(x + 19, top - 5), size=9, face='narrow', colour='dim')
        c.pane('title', 'Green scarab', box=(14, 16), size=27, face='italic')
        c.pane('species', 'Species, place, collector', box=(15, 30), size=9, face='narrow', source='open')
        c.pane('made', '182 planes, merged. Toned: its captured light, one curve. Drawn: 0.14 %, skin from near by over ten crumbs.',
               box=(x, 226, w), size=9, face='narrow', source='record: the development of the green scarab, version A2')
        c.sources(box=(x, 246, w))
        c.bar(on='beetle', box=(14, 306))
    return c


def garamond(folder):
    f = Path(folder)
    return {'serif': (f / 'ebgaramond-EBGaramond_wght.ttf', {'wght': 400}),
            'italic': (f / 'ebgaramond-EBGaramond-Italic_wght.ttf', {'wght': 400}),
            'narrow': f / 'barlowcondensed-BarlowCondensed-Regular.ttf',
            'narrow bold': f / 'barlowcondensed-BarlowCondensed-Medium.ttf'}


if __name__ == '__main__':
    S = stack('green-scarab', author='plate agent')
    c = plate(S, 'plate in garamond', garamond(sys.argv[2])) if len(sys.argv) > 2 else plate(S)
    c.write(sys.argv[1])
